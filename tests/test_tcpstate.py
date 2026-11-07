"""Handover logic against a toy model of TCP endpoints (no network).

The client keeps one byte stream with the 'server'; after the handover the server is a honey
backend with a different ISN, window scale and timestamp clock. The client must see a single
continuous connection: contiguous seq numbers, its acks valid for the honey, monotonic TSval.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "controller"))

from rcd_controller.tcpstate import (ACK, ESTABLISHED, HANDOVER, PSH, RST, SYN, Endpoint,  # noqa: E402
                                     Flow, Handover, PreHandshake, Seg, add, sub)

C = Endpoint("10.0.0.3", 33333, "00:00:00:00:00:03")
S = Endpoint("10.0.0.1", 11111, "00:00:00:00:00:01")


def established_flow():
    syn = Seg(seq=1000, ack=0, flags=SYN, window=64240, tsval=500, tsecr=0, mss=1460, wscale=7, sack_perm=True)
    f = Flow(client=C, server=S, client_port=3, victim_port=1, backend_port=1, c_syn=syn)
    f.on_client(syn)
    synack = Seg(seq=7000, ack=1001, flags=SYN | ACK, window=65160, tsval=90000, tsecr=500, mss=1460, wscale=7)
    f.on_server(synack)
    f.on_client(Seg(seq=1001, ack=7001, flags=ACK, tsval=501, tsecr=90000))
    return f


def exchange(f, n, req=b"sent=%d hello", resp=b"hello back %d"):
    """n request/response rounds through the identity translator (before any redirect)."""
    cseq, sseq = f.c_nxt, f.s_nxt
    for i in range(n):
        q = req % i
        f.on_client(Seg(seq=cseq, ack=sseq, flags=PSH | ACK, payload=q, tsval=600 + i, tsecr=90000 + i))
        f.on_backend_ack(Seg(seq=sseq, ack=add(cseq, len(q)), flags=ACK))
        cseq = add(cseq, len(q))
        r = resp % i
        f.on_server(Seg(seq=sseq, ack=cseq, flags=PSH | ACK, payload=r, tsval=90001 + i, tsecr=600 + i))
        sseq = add(sseq, len(r))
        f.on_client(Seg(seq=cseq, ack=sseq, flags=ACK, tsval=601 + i, tsecr=90001 + i))
    return cseq, sseq


def test_tracking_and_quiescence():
    f = established_flow()
    cseq, sseq = exchange(f, 5)
    assert f.state == ESTABLISHED and f.c_nxt == cseq and f.s_nxt == sseq
    assert f.quiescent and not f.pending and f.c2s_data_pkts == 5


def test_transport_ablation_keeps_sequence_translation(monkeypatch):
    import rcd_controller.tcpstate as ts
    f = established_flow()
    cseq, sseq = exchange(f, 3)
    monkeypatch.setattr(ts, "PRESERVE_METADATA", False)
    h = Handover(f, port=2)
    syn = h.start()
    assert syn.tsval is None and syn.wscale is None and not syn.sack_perm
    h.on_synack(Seg(seq=9000, ack=cseq, flags=SYN | ACK, window=1000))
    incoming = Seg(seq=9001, ack=cseq, flags=PSH | ACK, window=1000, payload=b"reply")
    translated = f.xlate.to_client(incoming)
    assert translated.seq == sseq and translated.ack == cseq and translated.payload == b"reply"
    assert translated.window == 1000 and translated.tsval is None
    outgoing = f.xlate.to_backend(Seg(seq=cseq, ack=sseq, flags=ACK, tsval=99, tsecr=100, sack=[(sseq, sseq+3)]))
    assert outgoing.ack == 9001 and outgoing.tsval is None and outgoing.sack == []


def test_handover_ablation_replays_already_answered_request():
    import copy
    f = established_flow()
    exchange(f, 3)
    assert not f.pending
    ablated = copy.deepcopy(f)
    full = Handover(f, port=2)
    full.start()
    without_integrity = Handover(ablated, port=2)
    syn = without_integrity.start(replay_latest=True)
    assert full.replay == b""
    assert without_integrity.replay == b"sent=2 hello"
    assert add(syn.seq, 1) == ablated.last_payload_seq
    without_integrity.on_synack(Seg(seq=9000, ack=add(syn.seq, 1), flags=SYN | ACK, wscale=7))
    replayed_reply = ablated.xlate.to_client(Seg(seq=9001, ack=ablated.c_nxt, flags=PSH | ACK, payload=b"hello back 2"))
    assert replayed_reply.seq == ablated.last_request_ack
    assert add(replayed_reply.seq, len(replayed_reply.payload)) == ablated.s_nxt


def test_handover_without_pending_request():
    f = established_flow()
    cseq, sseq = exchange(f, 3)
    h = Handover(f, port=2)
    syn = h.start()
    assert f.state == HANDOVER
    assert syn.flags == SYN and syn.seq == sub(cseq, 1) and syn.wscale == 7 and syn.mss == 1460
    honey = Seg(seq=4_000_000_000, ack=cseq, flags=SYN | ACK, tsval=12, tsecr=syn.tsval, wscale=5)
    segs, rsts = h.on_synack(honey)
    assert len(segs) == 1 and segs[0].flags == ACK and segs[0].seq == cseq and segs[0].ack == 4_000_000_001
    assert [r.seq for r in rsts] == [cseq] and rsts[0].flags == RST
    assert f.backend_port == 2 and f.redirected and f.state == ESTABLISHED

    # next request from the client, acking server bytes in the client-facing space
    q = b"after"
    to_honey = f.xlate.to_backend(Seg(seq=cseq, ack=sseq, flags=PSH | ACK, payload=q, tsval=700, tsecr=f.s_tsval, sack=[(sseq, add(sseq, 5))]))
    assert to_honey.seq == cseq                       # client space untouched
    assert to_honey.ack == 4_000_000_001              # = honey's next byte
    assert to_honey.tsecr == 11                       # victim's last TSval maps just below the honey clock
    assert to_honey.sack == [(4_000_000_001, 4_000_000_006)]

    # honey's reply lands exactly where the victim's stream stopped
    reply = Seg(seq=4_000_000_001, ack=add(cseq, len(q)), flags=PSH | ACK, payload=b"honey says hi", tsval=13, window=1000)
    to_client = f.xlate.to_client(reply)
    assert to_client.seq == sseq
    assert to_client.tsval > f.s_tsval                 # monotonic for PAWS
    assert to_client.window == (1000 << 5) >> 7        # rescaled to the victim's wscale


def test_handover_replays_unanswered_request():
    f = established_flow()
    cseq, sseq = exchange(f, 2)
    q = b"cat /etc/shadow"
    f.on_client(Seg(seq=cseq, ack=sseq, flags=PSH | ACK, payload=q, tsval=800, tsecr=f.s_tsval))
    assert bytes(f.pending) == q and f.pending_seq == cseq
    h = Handover(f, port=2)
    syn = h.start()
    assert syn.seq == sub(cseq, 1)                      # honey will expect the unanswered request
    segs, _ = h.on_synack(Seg(seq=55, ack=cseq, flags=SYN | ACK, tsval=1, wscale=7))
    assert [s.payload for s in segs] == [b"", q]
    assert segs[1].seq == cseq and f.b_ack == add(cseq, len(q))


def test_retransmission_does_not_duplicate_pending():
    f = established_flow()
    cseq, sseq = exchange(f, 1)
    q = b"abcdef"
    f.on_client(Seg(seq=cseq, ack=sseq, flags=PSH | ACK, payload=q))
    f.on_client(Seg(seq=cseq, ack=sseq, flags=PSH | ACK, payload=q))           # full retransmission
    f.on_client(Seg(seq=add(cseq, 3), ack=sseq, flags=PSH | ACK, payload=b"defgh"))  # overlap + 2 new
    assert bytes(f.pending) == b"abcdefgh" and f.c_nxt == add(cseq, 8)


def test_restore_back_to_victim_composes_offsets():
    f = established_flow()
    cseq, sseq = exchange(f, 2)
    h = Handover(f, port=2)
    h.start()
    h.on_synack(Seg(seq=100, ack=cseq, flags=SYN | ACK, tsval=5, wscale=7))
    # one round with the honey: client-facing view keeps advancing
    q, r = b"q", b"rr"
    f.on_client(Seg(seq=cseq, ack=sseq, flags=PSH | ACK, payload=q, tsval=900))
    back = f.xlate.to_client(Seg(seq=101, ack=add(cseq, 1), flags=PSH | ACK, payload=r, tsval=6))
    f.on_server(back)
    assert back.seq == sseq
    cseq, sseq = add(cseq, 1), add(sseq, 2)
    f.on_client(Seg(seq=cseq, ack=sseq, flags=ACK, tsval=901))
    assert f.quiescent
    # false positive: move back to the victim (new connection on its listening socket)
    h2 = Handover(f, port=1)
    syn = h2.start()
    assert syn.seq == sub(cseq, 1)
    h2.on_synack(Seg(seq=777, ack=cseq, flags=SYN | ACK, tsval=50, wscale=7))
    assert not f.redirected and f.backend_port == 1 and f.migrations == 2
    assert f.xlate.to_client(Seg(seq=778, ack=cseq, flags=ACK)).seq == sseq


def test_wraparound():
    f = established_flow()
    f.s_nxt = (1 << 32) - 3
    f.c_ack = f.s_nxt
    h = Handover(f, port=2)
    h.start()
    h.on_synack(Seg(seq=10, ack=f.c_nxt, flags=SYN | ACK))
    assert f.xlate.to_client(Seg(seq=11, ack=0, flags=ACK)).seq == (1 << 32) - 3
    assert f.xlate.to_client(Seg(seq=15, ack=0, flags=ACK)).seq == 1


def test_request_answered_by_old_backend_during_handover_is_still_replayed():
    """Smoke-test regression: the victim answered the pending request after the SYN went out."""
    f = established_flow()
    cseq, sseq = exchange(f, 2)
    q = b"sent=106 Hello, server1 test"
    f.on_client(Seg(seq=cseq, ack=sseq, flags=PSH | ACK, payload=q))
    h = Handover(f, port=2)
    h.start()
    f.on_server(Seg(seq=sseq, ack=add(cseq, len(q)), flags=PSH | ACK, payload=b"late victim reply"))  # must not happen in app, but logic must not lose bytes
    segs, _ = h.on_synack(Seg(seq=9, ack=cseq, flags=SYN | ACK, wscale=7))
    assert b"".join(s.payload for s in segs) == q and segs[1].seq == cseq


def test_prehandshake_at_alert_is_reused_at_the_cut():
    f = established_flow()
    cseq, sseq = exchange(f, 3)                      # alert after the victim answered request 3
    pre = PreHandshake(f, port=2)
    syn = pre.syn()
    assert syn.flags == SYN and syn.seq == sub(cseq, 1) and syn.wscale == 7
    synack = Seg(seq=5000, ack=cseq, flags=SYN | ACK, tsval=12, tsecr=syn.tsval, wscale=5)
    ack = pre.on_synack(synack)
    assert ack.flags == ACK and ack.seq == cseq and ack.ack == 5001 and ack.tsecr == 12
    q = b"next request"                              # the client's next request triggers the cut
    f.on_client(Seg(seq=cseq, ack=sseq, flags=PSH | ACK, payload=q, tsval=700, tsecr=f.s_tsval))
    h = Handover(f, port=2)
    h.start()
    assert pre.usable(h)
    segs, rsts = h.on_synack(pre.synack)
    assert segs[1].payload == q and segs[1].seq == cseq and segs[1].ack == 5001
    assert [r.seq for r in rsts] == [add(cseq, len(q)), cseq]   # victim's rcv_nxt is one of them
    reply = f.xlate.to_client(Seg(seq=5001, ack=add(cseq, len(q)), flags=PSH | ACK, payload=b"r", tsval=40))
    assert reply.seq == sseq and reply.tsval > f.s_tsval


def test_prehandshake_is_not_reused_when_the_client_moved_on():
    f = established_flow()
    cseq, _ = exchange(f, 3)
    pre = PreHandshake(f, port=2)
    pre.syn()
    pre.on_synack(Seg(seq=5000, ack=cseq, flags=SYN | ACK, tsval=12))
    exchange(f, 1)                                   # one more answered request before the cut
    h = Handover(f, port=2)
    h.start()
    assert not pre.usable(h)
    assert not PreHandshake(f, port=3).usable(h)     # never used: no SYN/ACK, other port


def test_ts_wallclock_advances_tsval_by_the_pause(monkeypatch):
    import rcd_controller.tcpstate as ts
    f = established_flow()
    cseq, _ = exchange(f, 3)
    last = f.s_tsval
    honey = Seg(seq=4_000_000_000, ack=cseq, flags=SYN | ACK, tsval=12, tsecr=0, wscale=7)
    monkeypatch.setattr(ts, "TS_WALLCLOCK", False)
    h = Handover(f, port=2)
    h.start()
    h.on_synack(honey)
    assert f.xlate.to_client(Seg(seq=4_000_000_001, ack=cseq, flags=ACK, tsval=12)).tsval == add(last, 1)
    f = established_flow()
    cseq, _ = exchange(f, 3)
    f.s_tsval_t -= 4.2                                  # clone took 4.2 s
    monkeypatch.setattr(ts, "TS_WALLCLOCK", True)
    h = Handover(f, port=2)
    h.start()
    h.on_synack(honey)
    assert f.xlate.to_client(Seg(seq=4_000_000_001, ack=cseq, flags=ACK, tsval=12)).tsval - add(f.s_tsval, 1) in range(4200, 4210)


def test_ts_wallclock_uses_prehandshake_synack_time(monkeypatch):
    import rcd_controller.tcpstate as ts
    monkeypatch.setattr(ts, "TS_WALLCLOCK", True)
    f = established_flow()
    cseq, _ = exchange(f, 3)
    p = PreHandshake(f, port=2)
    p.syn()
    p.on_synack(Seg(seq=4_000_000_000, ack=cseq, flags=SYN | ACK, tsval=12, tsecr=0, wscale=7))
    p.synack_t = f.s_tsval_t - 0.050                    # SYN/ACK 50 ms before the victim's last segment
    h = Handover(f, port=2)
    h.start()
    h.on_synack(p.synack, synack_t=p.synack_t)
    # backend TSval 12 maps to the victim's clock 50 ms before its last segment: no double count of the pause
    assert (f.xlate.to_client(Seg(seq=4_000_000_001, ack=cseq, flags=ACK, tsval=12)).tsval - add(f.s_tsval, 1)) % (1 << 32) == (1 << 32) - 50
