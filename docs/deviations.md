# Lựa chọn của bản rebuild và chỗ lệch so với bài

Mỗi dòng: chỗ bài bỏ ngỏ hoặc không làm được → lựa chọn → lý do. Cập nhật khi quyết định thay đổi.

## Mạng / redirection

| # | Bài | Rebuild | Lý do |
|---|---|---|---|
| N1 | "OpenFlow rule áp seq offset" | Dịch seq/ack/TSval/SACK/window **trong controller** (packet-in/out) | OF1.3/OVS không có set_field cho tcp_seq/ack; code tác giả cũng làm vậy |
| N2 | Code tác giả dựng lại gói bằng scapy, bỏ TCP options | Giữ options, dịch TSval/TSecr và SACK, rescale window | Tránh PAWS drop / lệch window (bài khẳng định "no window-size mismatches") |
| N3 | Code tác giả luôn phát lại gói data cuối | Phát lại **byte request chưa được trả lời**; handover chỉ khi client đã ACK hết data của server (quiescent, timeout 2 s) | Tránh honey trả lời trùng hoặc client chờ data mà honey không có |
| N4 | Listing 1: `track by_dst, count 100` | `track by_src, count 100, seconds 60` | Ca "2 Attackers, cả hai ở gói 100" cần đếm theo nguồn; code tác giả cũng dùng by_src |
| N5 | KVM qua libvirt `createXML` | QEMU-KVM gọi trực tiếp (`-enable-kvm`), overlay qcow2 từ image vàng | libvirtd trong container trên WSL2/cgroup v2 kém ổn định; vẫn là KVM |
| N6 | RAM/CPU "tại SDN Controller" (không rõ phạm vi) | Ghi cả process `ryu-manager` (RSS, CPU%) và cgroup container controller | Bài không nói; 660 MB gợi ý đo toàn máy/VM |
| N7 | Raspberry Pi 4 thật | Giới hạn cgroup (CPU quota, RAM 4 GB) cho controller/lab | Không có thiết bị; user chọn 2026-10-21 |
| N8 | Mininet trực tiếp trên host | Mininet + OVS trong container `lab` privileged | User yêu cầu dựng mọi module bằng Docker |
| N9 | "Nhiều kết nối ICMP song song" làm bão hòa (không nêu cường độ) | 30 host `ping -f -l 25` (vòng kín) → RTT attacker ~300 ms, CPU Ryu ~100 % 1 core | Hiệu chỉnh 2026-10-21: `ping -i` (≤40 host) chỉ +9 ms; tải mở `hping3` ở/qua ngưỡng (~8–10k packet-in/s) cho kết quả hai trạng thái hoặc làm OVS mất kết nối controller. Vòng kín giữ hàng đợi cố định → nằm trong dải 200–500 ms của bài |
| N10 | Analyzer phân loại CIA (không nói cách) | Theo **message** của rule (`MIGRATE`→C, tiền tố `RCD-C/I/A`) | `ryu.lib.snortlib` giải mã struct Alertpkt sai endian/padding → `sig_id` không dùng được |
| N11 | Snort trên traffic mirror | Snort `--daq afpacket` | DAQ pcap (TPACKET_V3) gom gói theo block → alert trễ ~0.8 s (gói 105 thay vì 100) |
| N12 | Case "1 Attacker – 2 Attacks": attack ở gói 100 và 200 | Alert thứ 2 → **restore** về victim (`exp1_seq.yaml`); case one/two: bỏ qua alert lặp (`exp1.yaml`) | Code Mininet của tác giả đảo chiều ở alert thứ 2; §4.2.1 "controller can revert the connection if the IDS reissues an alert" |
| N13 | §4.2.3 thông lượng ~9.9 / 51 / 1.2 Mbit/s (không nói cách đạt) | Giới hạn link attacker bằng `tbf` 10 / 52 / 10 Mbit/s; MQTT feed 150 msg/s × 1000 B; SSH: upload qua stunnel; HTTP/2: `h2load` tải lặp trên 1 kết nối | Workload phải có gói PSH/ACK client→server để rule "gói thứ 100" kích hoạt |
| N14 | "pre/post" và KS "mỗi 500 inter-packet interval" không nói lấy mẫu nào | **pre = lần đối chứng** (alert chỉ ghi, không redirect), post = lần redirect, cùng cửa sổ [r, r+20 s] tính từ gói đầu của flow; RTT = trung vị TS-echo; KS: cửa sổ 500 IPI thứ i của hai lần | So trước/sau trong một lần chạy trượt cả khi không redirect (ssh +210 % Th vì cửa sổ trước còn slow-start; h2/mqtt ±32 ms) và trung bình RTT bị ACK trễ kéo ±30 ms (2026-10-23, findings) |
| N15 | Số gói mỗi lần chạy không nêu trong chữ | Theo trục x của hình: Exp1 250 (Fig. 4), Exp2 125 (Fig. 5), Exp4 120 (Fig. 8) | Hình là nguồn duy nhất của bài cho thông số này |
| N16 | Bước 3–4 §3.2 không nói lúc nào bắt tay với honey | Bắt tay với honey **ngay lúc alert** (`PreHandshake`), dùng lại lúc cắt; `RCD_HANDSHAKE_AT_ALERT=0` = bắt tay lúc cắt để so | Code tác giả gửi SYN lúc alert; bắt tay lúc cắt cộng ~4 ms vào gói 101 (lệch tiêu chí ≤ 3 ms) |
| N17 | Phiên ứng dụng mã hóa tiếp tục trên honey (§4.2.3) nhưng không mô tả cơ chế | **Live migration VM** (QEMU/KVM): dịch vụ trong VM Debian 12 (1 vCPU, 1 GiB) trên cổng victim; QEMU đích `-incoming` trên cổng honey, cùng MAC/đĩa; controller giữ gói client trong lúc migrate (~0.25 s) rồi trỏ flow sang honey, không dịch seq | Honey là instance khác thì không có khóa phiên. CRIU (dùng 2026-10-21/22) khôi phục socket nhưng không mang trạng thái TCP động (ACK từng gói, h2 −27 % throughput); VM mang nguyên kernel khách (user chốt 2026-10-23) |
| N18 | Số lần chạy không nêu | 100 lần / cấu hình, chạy xen kẽ (`rcd.netexp.campaign`), báo trung bình ± SD và tỉ lệ đạt | User 2026-10-21/22 |

## Honeydata (Exp3)

| # | Bài | Rebuild | Lý do |
|---|---|---|---|
| H1 | Llama3 8B, GPT-3.5 Turbo 0613, Gemini 1.5 Pro | Llama-3-8B-Instruct (`NousResearch/Meta-Llama-3-8B-Instruct`, file trùng bản Meta) tự host Kaggle vLLM fp16; `openai/gpt-oss-20b` tự host Kaggle llama.cpp (GGUF MXFP4 gốc, `reasoning_effort=low`); `gemini-3.5-flash-lite` qua API | GPT-3.5 0613 và Gemini 1.5 Pro đã ngừng; không có key OpenAI; dòng Gemini Pro free trả 429; chỉ dùng model của bài (user 2026-10-21) |
| H2 | 1000 tài liệu kiểu doanh nghiệp, mô phỏng theo [38] | Thân = văn bản Mendeley [38] (sửa mojibake); header/footer doanh nghiệp (tên nhân viên, ID, dự án, địa chỉ) sinh bằng Faker; seed cố định | Bài không công bố corpus |
| H3 | "Section" | Khối không rỗng ngăn bởi dòng trống | Định nghĩa khách quan, tái lập được |
| H4 | P = dấu câu | Số ký tự thuộc `string.punctuation` | — |
| H5 | L = độ dài dòng trung bình | Ký tự / dòng không rỗng | Bài cho phép ký tự hoặc từ |
| H6 | CC: câu i ↔ câu i, embedding BERT [43] | **Chính:** `bert-base-uncased` mean pooling, tách câu trên toàn văn (bỏ xuống dòng), căn i↔i, n = min(n_o, n_f) (`CC_bert_text_idx`). Báo thêm 7 biến thể: {BERT, MiniLM} × {tách theo dòng, toàn văn} × {i↔i, câu khớp nhất} | Bài không nêu model/cách tách/căn. Ma trận 2026-10-21: biến thể chính cho Faker 0.878, Gemini 0.856 (bài 0.86–0.89); MiniLM theo dòng chỉ 0.36–0.60 vì LLM đổi bố cục dòng làm trượt căn câu |
| H7 | SS = 1 − JSD(P_o, P_f) | **Chính:** JSD divergence cơ số 2 trên tần suất từ (lowercase `\w+`) **từng tài liệu** (`SS_doc`, đúng chữ "the original and false document"); báo thêm mức **corpus** (`SS_corpus`) và biến thể distance | Tài liệu ngắn, nhiều PII → `SS_doc` ≈ 0.61–0.64 kể cả Faker; `SS_corpus` Faker 0.90 (gần bài 0.90–0.93) nhưng LLM chỉ 0.68 — LLM lặp giá trị giả khuôn mẫu (John Smith, 4111…, 555-…) |
| H8 | Input LLM = "sanitized sample" | PII thay bằng placeholder có kiểu `[[NAME_1]]`, cùng giá trị → cùng placeholder | Theo §3.3; không gửi PII thật ra API |
| H9 | Prompt / tham số sinh không công bố | temperature 0.7, top_p 0.95, prompt trong `rcd/honeydata/prompts.py` | — |
| H11 | Corpus 1000 tài liệu doanh nghiệp theo [38] | **v2**: v1 + đoạn văn 10-K thật từ EDGAR-CORPUS (không PII) tới khi PII ≈ 8.5 % số từ; v1 giữ làm tham chiếu | v1 có 43 % số từ là PII → SS tối đa ~0.64 kể cả Faker; SS 0.90–0.93 của bài ngụ ý 7–10 % (user chốt 2026-10-21) |
| H10 | — | Thêm metric phụ (không có trong bài): tỉ lệ rò PII gốc, tỉ lệ placeholder sót | Bộ ba FC/CC/SS cho điểm tối đa khi chép nguyên bản gốc; cần kiểm tra honeydata có thật sự thay dữ liệu nhạy cảm |
