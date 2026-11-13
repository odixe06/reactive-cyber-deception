import csv
import json

from experiments.exp1_spe.content import application_report


def make_run(tmp_path, attempts, rows, cut=5):
    (tmp_path / 'content_hashes.json').write_text(json.dumps({'real': 'R', 'honey': 'H'}))
    (tmp_path / 'controller').mkdir()
    (tmp_path / 'controller/events.csv').write_text('t,event,flow,detail\n' + (f'{cut},handover_done,,{{}}\n' if cut else ''))
    with (tmp_path / 'content.requests.csv').open('w') as fh:
        writer = csv.writer(fh)
        writer.writerow(['t_request', 'stream'])
        writer.writerows(attempts)
    with (tmp_path / 'content.csv').open('w') as fh:
        writer = csv.writer(fh)
        writer.writerow(['t_request', 't_done', 'stream', 'status', 'size', 'sha256'])
        writer.writerows(rows)
    return tmp_path


def test_missing_duplicate_and_wrong_ids_do_not_disappear(tmp_path):
    run = make_run(tmp_path, [(1, 1), (2, 3), (6, 5)], [
        (1, 3, 1, '200', 262144, 'R'), (1, 4, 1, '200', 262144, 'R'),
        (6, 7, 7, '200', 262144, 'H')])
    report = application_report(run)
    assert report['missing_terminal'] == 2
    assert report['unexpected_terminal'] == 2
    assert report['duplicate_terminal'] == 1
    assert report['phases']['after']['honey'] == 1


def test_inflight_mixed_is_separate_from_postcut_leak_and_failure(tmp_path):
    run = make_run(tmp_path, [(1, 1), (4, 3), (6, 5), (7, 7)], [
        (1, 3, 1, '200', 262144, 'R'), (4, 6, 3, '200', 262144, 'mixed'),
        (6, 8, 5, '200', 262144, 'R'), (7, 9, 7, 'closed', 30, 'partial')])
    report = application_report(run)
    assert report['missing_terminal'] == report['unexpected_terminal'] == 0
    assert report['phases']['inflight']['other'] == 1
    assert report['phases']['after']['real'] == 1
    assert report['phases']['after']['failed'] == report['failed'] == 1


def test_no_cut_is_explicit_instead_of_postcut_success(tmp_path):
    report = application_report(make_run(tmp_path, [(1, 1)], [(1, 3, 1, '200', 262144, 'R')], cut=None))
    assert report['handover_done'] is None
    assert report['phases']['uncut']['real'] == 1
    assert sum(report['phases']['after'].values()) == 0


def test_ssh_nonce_and_counter_checked_independently_of_success_label(tmp_path):
    (tmp_path / 'controller').mkdir()
    (tmp_path / 'controller/events.csv').write_text('t,event,flow,detail\n5,handover_done,,{}\n')
    (tmp_path / 'content_hashes.json').write_text(json.dumps({'real': 'R', 'honey': 'H', 'success_status': 'ok'}))
    (tmp_path / 'content.requests.csv').write_text('t_request,stream,nonce\n6,1,expected\n')
    (tmp_path / 'content.csv').write_text('t_request,t_done,stream,status,size,sha256,nonce,server_counter\n6,7,1,ok,262144,H,wrong,2\n')
    report = application_report(tmp_path)
    assert report['failed'] == 0 and report['phases']['after']['honey'] == 1
    assert report['nonce_mismatches'] == report['server_counter_mismatches'] == 1
