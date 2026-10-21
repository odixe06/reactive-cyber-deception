# Dossier bài báo

**Beltrán-López, Gil Pérez, Vasilomanolakis, Nespoli — "Reactive cyber deception: Stealth-based adaptive redirection to on-demand honeypots with AI-driven data generation"**, Computer Networks 281 (2026) 112203. DOI 10.1016/j.comnet.2026.112203. PDF: `1-s2.0-S138912862600215X-main.pdf` (repo root). Code tác giả [12]: <https://github.com/pedrobeltranl/Reacting-through-Deception-TCP-Stealth-Redirection-to-on-demand-Honeypots> (phân tích: [upstream-code-analysis.md](upstream-code-analysis.md)).

Tài liệu này chỉ ghi điều bài báo **nói**. Lựa chọn của bản rebuild cho chỗ bài bỏ ngỏ nằm ở [../deviations.md](../deviations.md).

## 1. Kiến trúc (Fig. 1, §3.1)

- **Control plane**
  - **IDS** (Snort): *Detector* (soi gói) → *Analyzer* (phân loại sự cố theo trụ CIA: confidentiality / integrity / availability) → *Post collector* (lưu PCAP của flow độc, qua log Snort hoặc mirror từ controller). Giả định detection đúng; trọng tâm là reaction.
  - **IRS** (Ryu): *Decision* (chọn cơ chế deception), *Deceptive clone generator* (System clone + Fake data bằng LLM), *Redirection* (luật TCP stealth).
- **Data plane**: OVS; mọi gói đi theo flow do controller cài. Mirror traffic tới IDS. Benign traffic không bị ảnh hưởng.
- IDS chạy trên traffic mirror → thụ động, attacker không thấy. Control plane cách ly với data plane.
- **Database**: lưu asset quan trọng để tạo bản sao giống hệt (Fig. 3).

## 2. Stealth redirection (§3.2, Fig. 2, Algorithm 1)

Năm bước:
1. Attacker ↔ Victim bắt tay 3 bước bình thường.
2. Trao đổi message qua OVS; message thường hoặc nghi vấn.
3. IDS báo controller → controller **đóng kết nối phía Victim** (attacker không thấy, kết nối vẫn mở). Honey Server được tạo real-time + nạp dữ liệu LLM.
4. Controller lập kết nối tới Honey Server với seq đúng; luật OpenFlow "tính và áp **sequence number offset**" để honeypot trả đúng SEQ/ACK attacker mong đợi, tránh RST. Nếu mối đe dọa là C hoặc I → clone được bơm honeydata.
5. Honey Server trả lời message cuối của attacker với seq từ bước 4 → attacker tiếp tục bình thường.

Algorithm 1 (rút gọn):
```
ConnectionTable ← {}
PacketArrival(pkt):
  key ← (srcIP, srcPort, dstIP, dstPort)
  state ← getCreate(key, {handshake=false, redirected=false})
  if ¬handshake and pkt.isSynAck: handshake←true; forward(original); return
  if ¬redirected and IDS.detect(pkt):
      vm ← cloneVictim(pkt.dstIP)
      if threatType(pkt) ∈ {C, I}: injectHoneyfiles(vm)
      offsets ← snapshotOffsets(pkt)
      installFlow(key, dstIP=vm.IP, dstMAC=vm.MAC, tcpOffsets=offsets, outPort=vm.port)
      redirected ← true; return
  if redirected: forward(vm) else forward(original)
```
- Flow ưu tiên cao match 5-tuple, rewrite MAC/IP đích tới decoy; chiều về được rewrite để giữ ảo giác.
- Honey có **cùng IP và MAC** với Victim (Fig. 3: 10.0.0.1, 00:00:00:00:00:01).
- Availability (DoS, flood): không cần honeydata, chỉ quan sát traffic.
- Controller có thể **đảo ngược** (restore) kết nối về server thật nếu IDS báo lại / false positive, không cần handshake mới.

## 3. Copy on-demand (§3.3)

- KPI#1: resource consumption. KPI#2: time to operational readiness.
- 4 phương án clone: (a) information gathering & configuration, (b) **victim machine image** (kho image cập nhật), (c) suspended machine, (d) copy disk. Bài chọn **(b) Victim machine image**; giảm lưu trữ bằng dedup/nén/copy-on-write snapshot.
- Honeydata "Reference-Based Generation": LLM nhận **mẫu đã sanitize** của file gốc làm template cấu trúc; giữ y format/syntax, bịa giá trị thay thế cho trường nhạy cảm. Sinh tăng dần trong suốt vòng đời decoy: bộ dữ liệu ban đầu lúc khởi tạo + script nhẹ cập nhật/mở rộng theo yêu cầu của attacker.

## 4. Thực nghiệm (§4)

Máy: i7-6700 3.4 GHz, 16 GB RAM. Use case: attacker ngoài tấn công dịch vụ SSH công ty (brute-force + khai thác). Thành phần (Fig. 3): Traffic Analyzer (IDS, Snort + sklearn), SDN Controller Ryu (10.0.1.1), OVS s1 (s1-eth1 Victim, s1-eth2 Honey, s1-eth4 IDS, s1-eth5 controller, s1-ethx Attacker), Database, Attacker 10.0.0.XXX, Victim/Honey 10.0.0.1 MAC :01.

Snort rule (Listing 1):
```
alert tcp any any -> X.X.X.X any (msg:"MIGRATE"; flags: PA; threshold: type threshold, track by_dst, count 100, seconds 60; sid:1000001;)
```
→ redirect khi gặp **gói thứ 100** client→server.

### Exp 1 — Stealth TCP redirection (Mininet), bước 1,2,4 (không tạo Honey)
Đo IP/MAC, kích thước gói, mất gói, hop thêm, latency.

**§4.2.2 Không mã hóa.** Hai môi trường × ba ca:
- *Không bão hòa*: controller chỉ phục vụ attacker.
- *Bão hòa*: thêm nhiều kết nối ICMP song song qua controller.
- Ca: **1 Attacker** (attack ở gói 100); **2 Attackers** (cả hai ở gói 100, đồng thời); **1 Attacker – 2 Attacks** (gói 100 và 200).
- Metric theo số gói: latency (ms, phía attacker), RAM (MB, tại controller), CPU (%, tại controller).

| Kết quả bài (Fig. 4) | Latency | RAM | CPU |
|---|---|---|---|
| Không bão hòa | 154–157 ms, lệch ≤3 ms quanh gói 100/200 | 660–760 MB | 11.6–12.6 % |
| Bão hòa | 200–500 ms, spike quanh attack | 2200–3000 MB | 69–75 % |

**§4.2.3 Mã hóa / adaptive-window.** Cùng topo; 3 flow độc lập: SSH bọc TLS qua **stunnel**, HTTP/2 qua **nginx**, MQTT feed từ broker nhẹ. Gói thứ 100 → rule MIGRATE → Ryu ghi lại flow. Metric phía attacker: RTT, throughput, retransmission; **KS 2 mẫu mỗi 500 inter-packet interval** → p-value.

Table 2 (mục tiêu tái lập):

| Protocol | RTT pre | RTT post | ΔRTT | Th pre (Mbit/s) | Th post | ΔTh % | Retrans % | p-value |
|---|---|---|---|---|---|---|---|---|
| SSH/TLS | 155.4 | 156.8 | +1.4 | 9.92 | 9.80 | −1.2 | 0.12 | 0.11 |
| HTTP/2 | 154.9 | 156.5 | +1.6 | 51.3 | 50.4 | −1.8 | 0.08 | 0.14 |
| MQTT | 156.1 | 157.0 | +0.9 | 1.21 | 1.19 | −1.7 | 0.05 | 0.18 |

Ngưỡng chấp nhận bài tự đặt: ΔRTT ≤ 3 ms; ΔTh ≤ 2 %; retrans < 0.2 %; mọi p-value > 0.10 (> 0.05). Không RST, không renegotiation, không lệch window.

### Exp 2 — Redirection + copy on-demand (KVM), không LLM
Topo Fig. 3, có bước 3. Honey tạo real-time khi Snort alert (Listing 1). Fig. 5: đường đỏ = latency attacker với Victim/Honey; xanh = latency trong lúc dựng honeypot. Redirect ở gói 100 không dao động latency; spike chỉ trong lúc tạo honeypot, nhưng redirect xảy ra **sau** khi instance sẵn sàng → attacker không thấy. Không thêm hop, không mất gói, không tăng kích thước.

### Exp 3 — Honeydata
- Corpus: **1000 tài liệu tổng hợp kiểu doanh nghiệp**; template và trường nhạy cảm (tên nhân viên, ID, dự án, địa chỉ) mô phỏng theo dataset [38] (Mendeley `tzrjx692jy`, *Synthetic Dataset for PII Detection and Anonymization in Financial Documents*).
- Model: Llama3 8B, GPT-3.5 Turbo (0613), Gemini 1.5 Pro.
- Metric:
  - **FC** (1): `FC = 1 − (|S_o−S_f| + |P_o−P_f| + |L_o−L_f|) / (S_o + P_o + L_o)`; S = số section, P = tổng dấu câu, L = độ dài dòng trung bình (ký tự hoặc từ).
  - **CC** (2): `CC = (1/n) Σ_i cos(E_o^i, E_f^i)`; n = số câu phân tích, E = embedding câu thứ i của bản gốc / bản giả (dựa trên BERT [43]).
  - **SS** (3): `SS = 1 − JSD(P_o, P_f)`; P = phân phối tần suất từ. (Bài gọi lẫn "divergence" và "distance".)

| Kết quả bài (Fig. 6) | FC | CC | SS |
|---|---|---|---|
| Llama3 8B | 0.905 | 0.891 | 0.933 |
| GPT-3.5 | 0.881 | 0.859 | 0.897 |
| Gemini 1.5 Pro | 0.897 | 0.881 | 0.921 |

Mọi model > 0.85.

### Exp 4 — Physical (Raspberry Pi 4, 4 GB)
2 RPi cùng LAN: 1 chạy SDN controller, 1 giả client + attacker (Fig. 7). Cùng flow + rule, attack ở gói 100. Bão hòa đạt ở tải thấp hơn Exp 1. Fig. 8:

| | Latency | RAM | CPU |
|---|---|---|---|
| Bình thường | ~150 ms ổn định | ~1300 MB | ~20 % |
| Bão hòa | >500 ms, dao động mạnh | >2800 MB | >90 %, đỉnh 100 % |

## 5. Hạn chế bài tự nêu (§5)
Phụ thuộc IDS (false negative); UDP/QUIC chưa hỗ trợ; fine-tune LLM theo domain; nghẽn khi nhiều flow mã hóa (đề xuất ONOS/ODL phân tán); vấn đề đạo đức của honeydata; chi phí VM/LLM trên IoT → đề xuất Docker/LXC + offload LLM.

## 6. Chỗ bài không nói rõ (cần quyết định khi rebuild)
1. OpenFlow/OVS **không có** action set_field cho `tcp_seq`/`tcp_ack` → "OpenFlow rule áp seq offset" không làm được thuần data-plane. Code tác giả làm trong controller (packet-in/packet-out).
2. Cách đo RAM/CPU (process Ryu hay toàn máy/VM?). 660 MB lớn hơn RSS điển hình của ryu-manager → nhiều khả năng là bộ nhớ toàn hệ thống.
3. Cường độ tải bão hòa (số flow ICMP, tốc độ).
4. Băng thông link (Th ≈ 9.9 / 51 / 1.2 Mbit/s gợi ý có giới hạn link hoặc tốc độ ứng dụng).
5. KS so sánh cái gì với cái gì (cửa sổ 500 IPI trước vs sau redirect?).
6. Định nghĩa "section", "sentence", cách căn câu i↔i khi số câu khác nhau, model embedding, JSD base/khoảng cách hay phân kỳ, tokenization.
7. Prompt, temperature, độ dài output của LLM; nội dung "sanitized sample".
8. Ảnh VM, cấu hình KVM (code tác giả: 2048 MiB, 1 vCPU, qcow2, `sleep 15` sau `createXML`).
9. Ứng dụng tầng trên sau redirect giữa luồng (SSH/TLS, HTTP/2, MQTT) giữ trạng thái thế nào — bài chỉ chứng minh ở tầng TCP.
