"""Probe must preserve socket behavior and handle completion before publish returns."""
import csv

from rcd.netexp.mqtt_timing import PublishTrace


def test_probe_preserves_partial_send_and_does_not_write_until_saved(tmp_path):
    class Client:
        def _sock_send(self, data):
            assert data == b'\x30abcdef'
            return 3
    c=Client()
    trace=PublishTrace(c)
    trace.record('publish_start',index=0)
    assert c._sock_send(b'\x30abcdef')==3
    c.on_publish(c,None,17)  # QoS0 can complete synchronously inside publish().
    trace.record('publish_return',index=0,mid=17,rc=0)
    assert list(tmp_path.iterdir())==[]
    path=tmp_path/'timing.csv'
    trace.save(path)
    rows=list(csv.DictReader(path.open()))
    assert [r['event'] for r in rows]==['publish_start','socket_write','publish_done','publish_return']
    assert rows[1]['size']=='7' and rows[1]['sent']=='3' and rows[1]['packet_type']=='3'
    assert rows[2]['mid']==rows[3]['mid']=='17'
