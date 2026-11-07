# Phân tích code tác giả [12]

Nguồn: `github.com/pedrobeltranl/Reacting-through-Deception-TCP-Stealth-Redirection-to-on-demand-Honeypots` (clone 2026-10-21, ~1600 dòng). Không copy vào repo; chỉ dùng làm tham chiếu hành vi. Hai thư mục gần như giống nhau: `mininet-experiment/` và `kvm-experiment/` (mỗi cái có `tcp_redirection.py`, `tcp_util.py`, `topology.py|topo.py`, `client.py`, `server.py`, `local.rules`).

Kiểm lại GitHub API **2026-10-26**: `main`, `pushed_at=2024-02-08T15:04:21Z`;
tree chỉ README và hai bộ TCP migration, vẫn không có TLS/HTTP2/MQTT/KS/honeydata
benchmark. [Repo nguồn](https://github.com/pedrobeltranl/Reacting-through-Deception-TCP-Stealth-Redirection-to-on-demand-Honeypots).

## Có gì

Kiểm trực tiếp lại **2026-11-05**, HEAD vẫn là
`e4e3eb16061c59fd780274b41919caefa17def61`. Tree gồm README và hai bộ TCP
migration; `mini.py` chỉ đọc pickle rồi dọn Mininet. Không có harness tái lập
đầy đủ 3 ca × 2 môi trường của Exp1: topology chỉ một attacker `h3`, không có
bộ phát tải ICMP hay script cho hai attacker. Controller Mininet có nhánh
redirect/đảo chiều khi nhận alert tiếp, nhưng không có runner đóng gói ca
100/200 như bài. Đây là kiểm nguồn, chưa phải kết quả chạy baseline nguyên bản.
| File | Vai trò |
|---|---|
| `tcp_redirection.py` | Ryu app (OF 1.3) + `ryu.lib.snortlib` (alert qua Unix socket `/tmp/snort_alert`) |
| `tcp_util.py` | `TcpEndpoint`, `TcpConn` (dataclass seq/ack/len), dựng gói bằng **scapy** |
| `topology.py` | Mininet: s1 (OVS, failmode standalone), h1 victim 10.0.0.1/MAC :01, h2 honey **cùng** 10.0.0.1/:01, h3 attacker 10.0.0.3/:03 với `TCIntf delay=150ms` phía switch, c0 = Snort (c0-eth0 promisc, s1-eth4) + Ryu (c0-eth1 10.0.1.1 ↔ s1-eth5 10.0.1.10) |
| `client.py` / `server.py` | Client gửi `sent=N Hello, server1 test`, server trả `Hello, <ip>! This is server1`, cả hai `sleep(2)`; port 11111, client bind 33333 |
| `local.rules` | `alert tcp any any -> 10.0.0.1 any (msg:"MIGRATE";flags:PA;threshold:type threshold,track by_src,count 5,seconds 120;sid:1000001;)` — **count 5 by_src**, khác Listing 1 (count 100 by_dst) |

## Cơ chế thực tế
1. Chỉ cài **table-miss → CONTROLLER**. Không cài flow nào khác → **mọi gói** (TCP, ICMP, ARP) đều packet-in. Forward bằng packet-out (L2 learning tối giản, port hardcode).
2. Mỗi gói TCP client→server được packet-out tới victim **và** tới port Snort (port 4) — đây là "mirror".
3. Snort alert `MIGRATE` → `tcp_migrate_start`: controller tự gửi **SYN giả danh client** tới honey (port 2) với `seq = client_seq hiện tại`.
4. SYN/ACK của honey → controller gửi ACK, gửi **RST giả danh client tới victim** (đóng victim), rồi **phát lại gói dữ liệu cuối** của client tới honey.
5. Sau đó mọi gói của flow vẫn qua controller; controller **dựng lại gói mới bằng scapy** (`data_paket`, `build_tcp`) với seq/ack theo state đã lưu → TCP options (timestamps, SACK, wscale) bị bỏ; ACK của mỗi chiều được controller tự sinh.
6. Mininet version: alert thứ 2 → **migrate ngược** về victim (restore) bằng handshake mới.
7. KVM version: `create_machine()` gọi `libvirt.createXML` (2048 MiB, 1 vCPU, qcow2, mạng libvirt `network`), `sleep(15)` rồi mới redirect. Có hack `if self.paquetes==23 or 65 or 91: sleep 10s` (giả lập trễ). Hàm `self.esperar()` không tồn tại (lỗi).

## Hệ quả cho rebuild
- "OpenFlow seq offset" trong bài = **dịch seq/ack trong controller**, không phải flow rule. Bản rebuild giữ cách này làm baseline trung thành (`mode: reactive`).
- Latency ~155 ms của bài = 150 ms netem + xử lý controller.
- RAM/CPU bão hòa tăng vì ICMP cũng packet-in vào controller (không có flow cài sẵn).
- Code chỉ chạy đúng 1 kết nối, port/MAC hardcode; không có code LLM, honeydata, metric FC/CC/SS, đo latency/RAM/CPU, KS, hay stunnel/nginx/MQTT.
- Việc bỏ TCP options khi dựng gói lại có thể gây PAWS drop nếu timestamps được bật; bản rebuild giữ options và dịch TSval/SACK (xem [../deviations.md](../deviations.md)).

## Kiểm lại nguồn cho audit KS — 2026-10-27

Tree SHA `e4e3eb16061c59fd780274b41919caefa17def61`,
[receipt](../../results/trial/exp1_tls/ks_sampling_20261027/author_tree.json):
không có benchmark KS/TLS để xác định hai mẫu,500IPI hoặc p-library của bài.
Không suy tham số tác giả từ default SciPy; [audit](../analysis/ks-sampling-audit-20261027.md).
