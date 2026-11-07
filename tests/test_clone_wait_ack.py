"""Exercise actual controller handler with real TCP state and a recording packet-output seam.

Load the two functions without importing Ryu/eventlet; packet serialization is covered by
the paired Mininet trial, while this test catches ACK starvation and payload escape.
"""
import ast
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from controller.rcd_controller import tcpstate as T


@pytest.fixture
def handler():
    source = Path(__file__).resolve().parents[1] / "controller/rcd_controller/app.py"
    tree = ast.parse(source.read_text())
    methods = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
               and n.name in {"handle_tcp", "seg_from_ryu"}]
    namespace = {**vars(T), "IDENTITY": T.Translator(), "build_frame": lambda src, dst, seg, *args: seg}
    module = ast.Module(body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0),
                              *methods], type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(source), "exec"), namespace)
    return namespace["handle_tcp"]


def drive(handler, enabled=True, payload=b"request101", flags=T.ACK | T.PSH, cutting=False, integrity=True):
    client = T.Endpoint("10.0.0.3", 33333, "00:00:00:00:00:03")
    server = T.Endpoint("10.0.0.1", 11111, "00:00:00:00:00:01")
    key = (client.ip, client.port, server.ip, server.port)
    flow = T.Flow(client=client, server=server, client_port=3, victim_port=1, backend_port=1,
                  c_syn=T.Seg(seq=100, ack=0, flags=T.SYN))
    flow.state, flow.c_nxt, flow.c_ack, flow.s_nxt = T.HANDOVER, 101, 500, 532
    sent = []
    controller = NS(flows={key: flow}, buffers={}, migrating={key}, handover_integrity=integrity,
                    handovers={key: object()} if cutting else {}, ids_port=4,
                    cfg={"clone": {"enabled": True, "blocking": True, "ack_during_clone": enabled}},
                    out=lambda ports, data: sent.append((ports, data)), rec=NS(event=lambda *args, **kwargs: None))
    tcp = NS(src_port=client.port, dst_port=server.port, seq=101, ack=532,
             bits=flags, window_size=4096, option=[])
    ip = NS(src=client.ip, dst=server.ip, ttl=64, identification=1)
    handler(controller, ip, tcp, payload, None, 3, False, b"original-frame")
    return flow, controller.buffers.get(key, []), sent


def test_split_ack_keeps_request_buffered(handler):
    flow, buffered, sent = drive(handler)
    assert len(sent) == 1, "ACK of old server bytes starved while clone boots"
    ports, ack = sent[0]
    assert ports == [1, 4] and ack.flags == T.ACK and ack.payload == b""
    assert ack.seq == 101 and ack.ack == 532
    assert buffered == [b"original-frame"]
    assert flow.c_nxt == 101 and flow.c_ack == 532 and not flow.pending


def test_pure_ack_does_not_enter_replay_buffer(handler):
    flow, buffered, sent = drive(handler, payload=b"", flags=T.ACK)
    assert len(sent) == 1 and not buffered and flow.c_ack == 532


def test_exp1_no_handover_integrity_forwards_instead_of_buffering(handler):
    flow, buffered, sent = drive(handler, cutting=True, integrity=False)
    assert buffered == [] and sent == [([1, 4], b"original-frame")]
    assert flow.c_nxt == 101 + len(b"request101")


@pytest.mark.parametrize("options", [{"enabled": False}, {"cutting": True}, {"flags": T.ACK | T.FIN},
                                    {"flags": T.ACK | T.RST}, {"flags": T.ACK | T.SYN}])
def test_baseline_and_active_cut_keep_existing_buffering(handler, options):
    flow, buffered, sent = drive(handler, **options)
    assert not sent and buffered == [b"original-frame"] and flow.c_ack == 500
