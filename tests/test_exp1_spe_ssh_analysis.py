import socket

import dpkt
import pandas as pd

from experiments.exp1_spe.ssh_content_analysis import connections, window_stats


def test_download_metric_counts_server_bytes_even_when_upload_is_larger():
    df = pd.DataFrame({'t': [1., 1.1, 1.2], 'c2s': [True, False, False], 'len': [9000, 1000, 1000],
                       'seq': [10, 100, 1100], 'tsval': [1, 2, 3], 'tsecr': [0, 1, 1]})
    stats = window_stats(df, 1., 1.)
    assert stats['th_mbps'] == .016
    assert stats['legacy_retrans_pct'] == 0


def test_public_connection_check_sees_reconnect_instead_of_selecting_longest(tmp_path):
    pcap = tmp_path / 'a1.pcap'
    with pcap.open('wb') as fh:
        writer = dpkt.pcap.Writer(fh)
        for index, port in enumerate((40001, 40001, 40002)):
            tcp = dpkt.tcp.TCP(sport=port, dport=4433, seq=port, flags=dpkt.tcp.TH_SYN)
            ip = dpkt.ip.IP(src=socket.inet_aton('10.0.0.3'), dst=socket.inet_aton('10.0.0.1'),
                            p=dpkt.ip.IP_PROTO_TCP, data=tcp)
            writer.writepkt(bytes(dpkt.ethernet.Ethernet(type=dpkt.ethernet.ETH_TYPE_IP, data=ip)), index + 1)
    result = connections(pcap)
    assert result['unique_connection_count'] == result['distinct_client_syns'] == 2
