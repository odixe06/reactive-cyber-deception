# Kiến trúc bản rebuild

Ánh xạ Fig. 1 / Fig. 3 của bài sang Docker. Mọi thành phần mạng chạy trong container; thư viện phía host nằm trong conda env `rcd`.

```
                ┌──────────── docker network "ctrl" (control plane) ────────────┐
                │                                                               │
 ┌──────────────┴───┐  OpenFlow 6653  ┌───────────────────┐  HTTP  ┌───────────┴────┐
 │ lab (privileged) │◄──────────────►│ controller (Ryu)  │──────►│ honeydata      │
 │ OVS s1 + Mininet │                │ IRS: Decision,    │        │ (FastAPI, LLM: │
 │ hosts / KVM VMs  │◄───────────────│ Redirection,      │        │ Gemini, Groq,  │
 │ clone-manager    │  HTTP 8081     │ Clone generator   │        │ Kaggle vLLM)   │
 └──┬───────────────┘  (clone)       └────────┬──────────┘        └────────────────┘
    │ netns chung                              │ /tmp/snort_alert (volume chung, unix dgram)
 ┌──┴───────────────┐                          │
 │ ids (Snort 2.9)  │──────────────────────────┘
 │ Detector+Analyzer│  + tcpdump = Post collector (PCAP)
 └──────────────────┘
```

| Thành phần bài | Bản rebuild | Thư mục |
|---|---|---|
| OVS switch s1 | `openvswitch` kernel datapath trong container `lab` | `lab/` |
| Mininet hosts (Exp1) | Mininet trong `lab`: attacker(s) 10.0.0.x (netem 150 ms), victim h1 + honey h2 cùng 10.0.0.1 / `00:00:00:00:00:01`, host bão hòa ICMP | `lab/topology.py` |
| KVM victim / Honey Server (Exp2) | QEMU-KVM trong `lab` (`/dev/kvm`), image vàng qcow2 + overlay copy-on-write, tap gắn vào s1 | `lab/clone_manager/` |
| Traffic Analyzer (IDS) | Snort 2.9 container `ids`, dùng chung netns với `lab`, nghe port mirror `ids0` (s1 port 4), alert qua Unix socket | `ids/` |
| SDN Controller (IRS) | Ryu 4.34 (Python 3.9) container `controller` | `controller/` |
| Fake data (LLM) | Service `honeydata` + thư viện `rcd.honeydata` | `rcd/honeydata/` |
| Database | Volume `assets`: image vàng, manifest asset, SQLite (alert, phiên, KPI) | `lab/images/`, `controller/` |
| Đo đạc | Client đo RTT, sampler CPU/RAM (cgroup + process), phân tích PCAP (RTT, throughput, retrans, KS) | `rcd/netexp/` |

## Luồng xử lý (Algorithm 1)

1. Table-miss → controller (chế độ `reactive`, trung thành code tác giả): mọi gói packet-in; controller forward bằng packet-out và gửi bản sao gói TCP tới port IDS (mirror).
2. Controller theo dõi từng flow TCP (4-tuple): ISN, `c_nxt` (byte tiếp theo của client), `s_nxt` (byte tiếp theo của server), ack mới nhất, TSval, window scale, byte request chưa được trả lời.
3. Snort alert → Analyzer phân loại CIA theo `sid` → Decision: clone (+ honeydata nếu C/I), redirect.
4. Clone chạy bất đồng bộ; victim vẫn phục vụ attacker cho tới khi clone **sẵn sàng** (KPI#2), rồi mới handover.
5. Handover (giả danh client):
   - SYN tới honey với `seq = c_base − 1`, trong đó `c_base = c_nxt − len(request chưa trả lời)`, copy options SYN gốc của client.
   - Nhận SYN/ACK → tính `Δseq = s_nxt − (h_isn + 1)`, `Δts`, window scale → ACK + phát lại request chưa trả lời.
   - RST giả danh client tới victim.
   - Xả buffer.
6. Sau handover, mỗi gói của flow được dịch trong controller:
   - client→honey: `ack −= Δseq`, `TSecr −= Δts`, SACK −= Δseq.
   - honey→client: `seq += Δseq`, `TSval += Δts`, window rescale.
   - Không đổi IP/MAC (honey có cùng địa chỉ).
7. Alert lặp lại / false positive → `migrate(flow, victim)` cùng thủ tục (restore).

ARP: controller làm proxy ARP để honey không lộ ARP và hai cổng chung MAC không làm rối L2 learning.

## Chế độ

| Mode | Mô tả | Dùng cho |
|---|---|---|
| `reactive` (mặc định) | Mọi gói qua controller, như code tác giả | Tái lập Exp1/2/4 |
| `proactive` (cải tiến, làm sau) | Flow OVS cho traffic benign/ICMP; chỉ flow được giám sát mới đi qua controller | Đề xuất cải tiến |

Pure logic của handover/dịch seq nằm trong `controller/rcd_controller/tcpstate.py` (không import Ryu) → test được trong env `rcd`.
