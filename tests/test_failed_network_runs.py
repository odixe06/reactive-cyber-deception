"""Connection failure/early EOF must remain visible as incomplete network runs."""
import json

import pytest

from rcd.netexp.analyze_exp1 import load_run, summarize


@pytest.mark.parametrize('probe,completed', [
    ('0,10,,CONNECT_FAILED timed out\n', 0),
    ('1,10,151,Hello server1\n2,11,,TIMEOUT\n', 1),
    ('1,10,151,Hello server1\n2,11,2,\n', 1),
])
def test_failed_probe_does_not_crash_or_hide_unfinished_messages(tmp_path, probe, completed):
    (tmp_path/'controller').mkdir()
    (tmp_path/'controller/samples.csv').write_text(
        't,proc_rss_mb,proc_cpu_pct,cg_mem_mb,cg_cpu_pct,packet_in\n10,50,1,45,1,0\n')
    (tmp_path/'controller/events.csv').write_text('t,event,flow,detail\n')
    (tmp_path/'meta.json').write_text(json.dumps({'count':120}))
    (tmp_path/'rtt_a1.csv').write_text('i,t_send,rtt_ms,reply\n'+probe)
    (tmp_path/'victim.csv').write_text('')
    (tmp_path/'honey.csv').write_text('')
    result=summarize({('one','sat',1):load_run(tmp_path)}).iloc[0]
    assert result['n_msgs']==completed
    assert result['lost']==120-completed
    assert not result['no_loss']
    assert not result['redirected_as_paper']
