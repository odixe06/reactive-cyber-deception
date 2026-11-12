"""TCP flow tracking and stealth handover logic (paper §3.2, Algorithm 1), free of Ryu imports.

Sequence spaces
---------------
The client's sequence space is never translated: every backend connection the controller opens
(on behalf of the client) uses an ISN aligned with the client's bytes. Only the server side is
translated, between the *client-facing* space (what the client saw from the victim) and the
current backend's space:

    client-facing seq  = backend seq   + dseq
    client-facing TSval = backend TSval + dts
    client-facing window = backend window << ws_backend >> ws_client_view
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

MOD = 1 << 32
# trial 2026-10-30 (P4c): advance the client-facing TSval by the wall time the flow waited (Linux TS
# clock = 1 kHz), so the TS clock does not stand still across the handover pause; off = paper behaviour
TS_WALLCLOCK = False
PRESERVE_METADATA = True  # Exp1 transport ablation; defaults retain existing behavior
FIN, SYN, RST, PSH, ACK = 0x01, 0x02, 0x04, 0x08, 0x10


def add(a: int, b: int) -> int:
    return (a + b) % MOD


def sub(a: int, b: int) -> int:
    return (a - b) % MOD


def after(a: int, b: int) -> bool:
    """a is strictly after b in sequence-number arithmetic."""
    return 0 < (a - b) % MOD < (1 << 31)


@dataclass
class Seg:
    """The TCP fields the logic reads or rewrites."""
    seq: int
    ack: int
    flags: int
    window: int = 65535
    payload: bytes = b""
    tsval: int | None = None
    tsecr: int | None = None
    sack: list[tuple[int, int]] = field(default_factory=list)
    mss: int | None = None
    wscale: int | None = None
    sack_perm: bool = False

    @property
    def seg_len(self) -> int:
        return len(self.payload) + bool(self.flags & SYN) + bool(self.flags & FIN)


@dataclass(frozen=True)
class Endpoint:
    ip: str
    port: int
    mac: str


@dataclass
class Translator:
    dseq: int = 0
    dts: int = 0
    ws_backend: int = 0
    ws_client_view: int = 0

    def to_backend(self, s: Seg) -> Seg:
        """Client -> backend: the ack, the echoed timestamp and SACK edges refer to server bytes."""
        if not PRESERVE_METADATA and self != Translator():
            return Seg(seq=s.seq, ack=sub(s.ack, self.dseq), flags=s.flags, window=s.window, payload=s.payload)
        return Seg(seq=s.seq, ack=sub(s.ack, self.dseq), flags=s.flags, window=s.window, payload=s.payload,
                   tsval=s.tsval, tsecr=None if s.tsecr is None else sub(s.tsecr, self.dts),
                   sack=[(sub(a, self.dseq), sub(b, self.dseq)) for a, b in s.sack],
                   mss=s.mss, wscale=s.wscale, sack_perm=s.sack_perm)

    def to_client(self, s: Seg) -> Seg:
        """Backend -> client: seq and TSval move into the client-facing space, window is rescaled."""
        if not PRESERVE_METADATA and self != Translator():
            return Seg(seq=add(s.seq, self.dseq), ack=s.ack, flags=s.flags, window=s.window, payload=s.payload)
        win = min(0xFFFF, (s.window << self.ws_backend) >> self.ws_client_view)
        return Seg(seq=add(s.seq, self.dseq), ack=s.ack, flags=s.flags, window=win, payload=s.payload,
                   tsval=None if s.tsval is None else add(s.tsval, self.dts), tsecr=s.tsecr,
                   sack=list(s.sack), mss=s.mss, wscale=s.wscale, sack_perm=s.sack_perm)


ESTABLISHING, ESTABLISHED, HANDOVER, CLOSED = "ESTABLISHING", "ESTABLISHED", "HANDOVER", "CLOSED"


@dataclass
class Flow:
    client: Endpoint
    server: Endpoint
    client_port: int                 # switch port of the client
    victim_port: int                 # switch port of the real asset
    c_syn: Seg                       # client's SYN, replayed (options) to new backends
    backend_port: int = 0            # switch port of the current backend (victim until redirected)
    state: str = ESTABLISHING
    c_nxt: int = 0                   # next client byte (client space)
    c_ack: int = 0                   # last ack from client (client-facing server space)
    c_tsval: int | None = None
    s_nxt: int = 0                   # next server byte (client-facing space)
    s_ws: int = 0                    # window scale the client was told by the first server
    s_tsval: int | None = None       # last server TSval (client-facing)
    s_tsval_t: float = 0.0           # wall time it was seen
    b_ack: int = 0                   # last ack from the backend = its rcv_nxt (client space)
    pending: bytearray = field(default_factory=bytearray)   # client bytes not yet answered
    pending_seq: int = 0
    xlate: Translator = field(default_factory=Translator)
    c2s_data_pkts: int = 0
    redirected: bool = False
    migrations: int = 0
    last_payload: bytes = b""       # retained for explicit replay-latest ablation only
    last_payload_seq: int = 0
    last_request_ack: int = 0

    # -- tracking -------------------------------------------------------------------------
    def on_client(self, s: Seg) -> None:
        if s.flags & SYN:
            self.c_nxt = add(s.seq, 1)
            return
        if s.payload:
            self.last_payload, self.last_payload_seq, self.last_request_ack = bytes(s.payload), s.seq, s.ack
            self.c2s_data_pkts += 1
            end = add(s.seq, len(s.payload))
            if after(end, self.c_nxt):
                # keep only bytes beyond c_nxt (a retransmission may overlap old data)
                skip = sub(self.c_nxt, s.seq) if after(self.c_nxt, s.seq) else 0
                new = s.payload[skip:]
                if not self.pending:
                    self.pending_seq = sub(end, len(new))
                self.pending += new
                self.c_nxt = end
        if s.flags & FIN:
            self.c_nxt = add(self.c_nxt, 1) if not s.payload else add(add(s.seq, len(s.payload)), 1)
        if s.flags & ACK:
            self.c_ack = s.ack
        if s.tsval is not None:
            self.c_tsval = s.tsval

    def on_server(self, s: Seg) -> None:
        """s is already in the client-facing space."""
        if s.flags & SYN:
            self.s_nxt = add(s.seq, 1)
            self.s_ws = s.wscale or 0
            self.state = ESTABLISHED
        end = add(s.seq, len(s.payload) + bool(s.flags & FIN))
        if after(end, self.s_nxt):
            self.s_nxt = end
        if s.payload:
            self.pending.clear()     # the outstanding request has been answered
        if s.tsval is not None:
            self.s_tsval, self.s_tsval_t = s.tsval, time.time()

    def on_backend_ack(self, s: Seg) -> None:
        if s.flags & ACK:
            self.b_ack = s.ack

    @property
    def quiescent(self) -> bool:
        """Client has acknowledged every server byte: no server data can be lost in the cut."""
        return self.c_ack == self.s_nxt


def client_syn(f: Flow, seq: int) -> Seg:
    """A SYN on behalf of the client, with the options of its original SYN."""
    c = f.c_syn
    if not PRESERVE_METADATA:
        return Seg(seq=seq, ack=0, flags=SYN, window=c.window)
    return Seg(seq=seq, ack=0, flags=SYN, window=c.window, tsval=f.c_tsval, tsecr=0 if c.tsval is not None else None,
               mss=c.mss, wscale=c.wscale, sack_perm=c.sack_perm)


@dataclass
class Handover:
    """Move `flow` to a new backend at switch port `port` (same IP/MAC as the victim)."""
    flow: Flow
    port: int
    syn_seq: int = 0
    old_port: int = 0
    old_b_ack: int = 0
    replay: bytes = b""
    cut_c_nxt: int = 0
    server_base: int = 0

    def start(self, replay_latest: bool = False) -> Seg:
        """Snapshot the cut point. From now on the old backend's packets must be dropped, so
        the unanswered request is answered by the new backend only."""
        f = self.flow
        f.state = HANDOVER
        base = f.pending_seq if f.pending else f.c_nxt
        self.replay = bytes(f.pending)
        self.server_base = f.s_nxt
        if replay_latest and f.last_payload:
            base, self.replay = f.last_payload_seq, f.last_payload
            # Replayed reply belongs at the ACK in that request, as in the source
            # demo. Already-delivered bytes must not become a new application reply.
            self.server_base = f.last_request_ack
        self.cut_c_nxt = f.c_nxt
        self.syn_seq = sub(base, 1)
        self.old_port, self.old_b_ack = f.backend_port, f.b_ack
        return client_syn(f, self.syn_seq)

    def on_synack(self, s: Seg, mss: int = 1400, synack_t: float | None = None) -> tuple[list[Seg], list[Seg]]:
        """Return ([segments to the new backend], [RSTs for the old backend]).

        The old backend's rcv_nxt lies between its last observed ack and the last client byte
        forwarded to it; Linux (RFC 5961) resets only on an exact match, so both are sent."""
        f = self.flow
        h_nxt = add(s.seq, 1)
        dts = 0 if s.tsval is None or f.s_tsval is None else sub(add(f.s_tsval, 1), s.tsval)
        if TS_WALLCLOCK and s.tsval is not None and f.s_tsval_t:  # victim TS clock at the SYN/ACK's arrival
            dts = (dts + round(((synack_t or time.time()) - f.s_tsval_t) * 1000)) % MOD
        f.xlate = Translator(dseq=sub(self.server_base, h_nxt), dts=dts, ws_backend=s.wscale or 0, ws_client_view=f.s_ws)
        base = add(self.syn_seq, 1)
        ts = dict(tsval=f.c_tsval, tsecr=s.tsval) if s.tsval is not None else {}
        out = [Seg(seq=base, ack=h_nxt, flags=ACK, window=f.c_syn.window, **ts)]
        data = self.replay
        for i in range(0, len(data), mss):
            out.append(Seg(seq=add(base, i), ack=h_nxt, flags=PSH | ACK, window=f.c_syn.window,
                           payload=data[i:i + mss], **ts))
        rst = [Seg(seq=q, ack=0, flags=RST, window=0) for q in dict.fromkeys([self.cut_c_nxt, self.old_b_ack]) if q]
        f.backend_port = self.port
        f.b_ack = add(base, len(data))
        f.state = ESTABLISHED
        f.redirected = self.port != f.victim_port
        f.migrations += 1
        return out, rst


@dataclass
class PreHandshake:
    """Connection to the new backend opened when the alert arrives, as the authors' code does, so
    the cut itself needs no handshake (the SYN/SYN-ACK round trip is off the client's path).
    Usable only if the client sent no new byte between the alert and the cut: the cut's replay
    base must still equal syn_seq + 1."""
    flow: Flow
    port: int
    syn_seq: int = 0
    synack: Seg | None = None
    synack_t: float = 0.0

    def syn(self) -> Seg:
        self.syn_seq = sub(self.flow.c_nxt, 1)
        return client_syn(self.flow, self.syn_seq)

    def on_synack(self, s: Seg) -> Seg:
        """Store the backend's SYN/ACK and return the ACK that completes the handshake; the
        backend then idles until the cut."""
        self.synack, self.synack_t = s, time.time()
        ts = dict(tsval=self.flow.c_tsval, tsecr=s.tsval) if s.tsval is not None else {}
        return Seg(seq=add(self.syn_seq, 1), ack=add(s.seq, 1), flags=ACK, window=self.flow.c_syn.window, **ts)

    def usable(self, h: Handover) -> bool:
        return self.synack is not None and self.port == h.port and h.syn_seq == self.syn_seq
