# Phát hiện đã kiểm chứng

Những điều đã đo hoặc thử ra, để không phải khám phá lại. Mỗi mục: hiện tượng → nguyên nhân / cách xử lý. Lựa chọn kỹ thuật kèm lý do nằm ở [deviations.md](deviations.md); chi tiết tự host LLM ở [llm-hosting.md](llm-hosting.md).

## Mạng / controller

- OpenFlow/OVS không set được `tcp_seq/ack` → dịch trong controller (code tác giả cũng vậy).
- Cắt handover ở thời điểm **quiescent**, hướng sự kiện từ packet-in; gói client kích hoạt cắt được replay sang honey; trong lúc cắt bỏ mọi gói backend. **Bắt tay honey phải làm lúc alert** (SYN-ACK về ~2 ms), nếu không +~4 ms trên gói 101. Lượt 1 chính thức (2026-10-22, không bão hòa): ΔRTT tại attack 1.1–2.8 ms, mọi tiêu chí của bài đạt.
- RST cho victim phải trúng `rcv_nxt` (RFC 5961) → gửi cả `c_nxt` lẫn `b_ack`; challenge ACK → RST theo ack của nó.
- Snort DAQ `pcap` trễ alert ~0.8 s → `--daq afpacket`. Rule `by_src` (Listing 1 ghi `by_dst`, không tạo được ca 2 Attackers). Rule bắn mỗi 100 gói (100, 200…); ca one/two bỏ qua alert lặp.
- `ryu.lib.snortlib` giải mã Alertpkt sai → phân loại CIA theo message rule.
- Mininet: tối đa ~40 host phụ (PTY 4095 ký tự). Bão hòa: vòng kín `ping -f -l 25` × 30 host (RPi 10); `hping3` open-loop làm OVS mất controller.
- Bài tự mâu thuẫn: Fig. 4 RAM/CPU không bão hòa ~1000–1500 MB / 15–25 % vs chữ 660–760 MB / 11.6–12.6 %.
- Thời gian một lần chạy (2026-10-22): Exp1 ~70 s không bão hòa / ~117 s bão hòa; Exp4 ~49 s / ~100 s; Exp2 ~63 s; Exp1 mã hóa ~90 s/giao thức → một lượt campaign có TLS (14 cấu hình; lượt ≤ 10 thêm 3 `_hscut`) ~19–22 phút: 03:05–07:14 chạy được 13 lượt.
- 13 lượt đầu (2026-10-22), không bão hòa: ΔRTT tại attack ≤ 3 ms ở 86 % (one, seq) / 68 % (two, theo client) / 85 % (Exp4); lần trượt phần lớn 3–9 ms, rep 13 one/two ~1.5 s (cả hai cùng lượt → nghi sự cố máy lúc đó; xem `rtt_a*.csv` trước khi báo cáo). Trung bình bị outlier kéo → báo kèm trung vị.

- **Đồng hồ WSL nhảy giờ (2026-10-23):** trong lúc chạy thực nghiệm, `time.time()` nhảy **+1.7 → 4 s mỗi ~35 s** (đồng hồ chạy chậm ~8 % với clocksource `tsc`, Hyper-V time sync kéo bù theo bước). `time.monotonic()` không nhảy; máy và controller **không** đứng thật. pcap, controller, `latency_client` đều dùng giờ hệ thống → `rtt_max` ~1.8 s ở Exp1, lần trượt ~1.5 s (rep 13), "khoảng câm" 3 s trong pcap, throughput cửa sổ lệch ±15 %. Quét `controller/samples.csv`: **mọi lần chạy từ 2026-10-22 02:xx tới 2026-10-23 01:xx đều có bước nhảy**; lần đầu sau reboot 2026-10-23 10:xx thì không. Sửa: clocksource `hyperv_clocksource_tsc_page` (`docker exec rcd-lab sh -c 'echo hyperv_clocksource_tsc_page > /sys/devices/system/clocksource/clocksource0/current_clocksource'`, user cho phép; mất khi reboot). Kiểm: `python scripts/clock_probe.py 120` trong lúc chạy một lần thí nghiệm.

## CRIU (Exp1 mã hóa)

- criu 3.16 (apt) lỗi vDSO trên kernel 6.18; **CRIU v4.3 build từ source** (trong `lab/Dockerfile`) `criu check` = "Looks good".
- Chuyển tiến trình giữa 2 netns cùng IP/MAC chạy được: chạy `criu dump` **trong netns victim** và `criu restore -d` **trong netns honey** (`nsenter --net=/proc/<pid>/ns/net`), cùng mount/PID ns → không phải dump namespace. Thử (2026-10-22): kết nối TCP đang mở đi tiếp 40/40 message, dump 44 ms, restore 41 ms, image 3.8 MB.
- netns tạo bằng `ip netns add` để lại bind mount `/run/netns/*` → dump lỗi "unreachable sharing"; Mininet dùng `unshare` nên không gặp.
- Không cho cả cây tiến trình chung một file stdout: bash ghi "Killed" vào file sau khi dump → restore từ chối ("File … has bad size"). Supervisor để stdout `/dev/null`, mỗi dịch vụ tự ghi log.
- Restore in "Iptables configuration failed" (network lock trong netns mới) nhưng vẫn rc=0 và kết nối không bị RST.
- 13 lượt (2026-10-22): phiên tiếp tục, không RST ở 100 % lần chạy cả 3 giao thức. Đo trong cùng lần chạy: ssh alert ~2.4 s sau khi bắt đầu (pre còn slow-start, th 1.5 vs 8.3 Mbit/s); h2 sau CRIU RTT +3.5 ms trung bình (smoke +19 ms), th −12 %, KS p ≈ 0.
- **Thử đối chứng (2026-10-23, `results/trial/exp1_tls/ctrl_pre_clockfix/`, 5 lần/giao thức, alert chỉ ghi, không redirect; `rcd.netexp.compare_exp1_tls_control`):**
  - So trước/sau **trong cùng lần chạy** trượt cả khi không redirect: ssh ΔTh +210 %, h2 ΔRTT −32 ms / ΔTh +31 %, mqtt ΔRTT +32 ms → cách đo này không dùng được (cửa sổ trước gồm bắt tay + slow-start).
  - So lần redirect với lần đối chứng cùng cửa sổ: CRIU vẫn để lại dấu vết: ΔRTT ssh −11.5 / h2 +2.7 / mqtt −17 ms, h2 ΔTh −17 % (2 lần đối chứng lệch nhau 0.5 %), KS p trung vị ≈ 0 (đối chứng–đối chứng 0.08–0.35).
  - Nguyên nhân: socket CRIU khôi phục **ACK từng gói** (mqtt 1.01 gói dữ liệu/ACK sau chuyển, đối chứng 1.6–1.7, trước chuyển 1.9–2.0): TCP_REPAIR không mang trạng thái delayed-ACK của kernel → RTT attacker đo giảm, KS phân biệt được. h2 −17 % chưa rõ (dữ liệu/RTT không đổi).
  - KS giữa 2 lần chạy độc lập trượt cả khi không redirect (p min trên 28–44 cửa sổ) → tiêu chí "mọi p > 0.10" cần định nghĩa lại cách gộp p.
- **Live migration VM thay CRIU (thử, 2026-10-23, `lab/exp1_tls_vm.py`, image `lab/vm/build_tls_golden.sh`):** dịch vụ trong VM Debian 12 (1 vCPU, 1 GiB) trên port victim, QEMU đích `-incoming` trên port honey, cùng MAC/đĩa; controller không đổi. Smoke mqtt: migrate 0.248 s (downtime 14 ms, 251 MB), phiên tiếp tục, không RST, tỉ lệ dữ liệu/ACK giữ nguyên (1.90 → 1.88).

- Exp2 KPI#2 nhạy với tải nền trên host (2026-10-23): lượt có phân tích/vẽ chạy song song (CPU host TB 9–77 %) cho KPI#2 11.8–17.2 s; lượt sạch (CPU 3–5 %) 7.2–9.7 s. Các lần đo khác của lượt 6 cũng có CPU host 40–81 %. → Khi campaign chạy **không chạy gì nặng song song** (kể cả phân tích, script đọc file lớn); lượt bị tải chuyển vào `results/trial/*/host_load/`. `rtt_max` = KPI#2 là đúng thiết kế: ở chế độ blocking, gói của attacker chờ VM boot.

## Exp3

- SS ≈ 1 − tỉ lệ từ bị thay (r = 0.94). Biến thể metric chính: CC = `CC_bert_text_idx`, SS = `SS_doc` (+ `SS_corpus`). Evaluate BERT trên CPU ~25 phút / ~47k câu (v2 dài gấp ~5) → chạy trên Kaggle GPU: 2 run × 2 file trong 6.5 phút (`kaggle/eval_notebook.py`).
- Llama-3-8B v2: 530 / 504 trên 1000 tài liệu còn sót placeholder (`residue`), FC 0.823 (bài 0.905). Không phải bị cắt (mọi tài liệu `finish=stop`): model **chép nguyên một phần template** (`[[NAME_4]]`, `[[EMAIL_1]]`…; trung bình 5.6, tối đa 65 placeholder/tài liệu, nhiều nhất NAME/EMAIL/EMPLOYEE_ID). FC nhóm sót 0.783, nhóm đủ 0.868. gpt-oss chỉ sót ở 6 % tài liệu.
  - Nguyên nhân (2026-10-23, run 1): trong tài liệu sót, model điền vài placeholder đầu (thường tên công ty ở dòng đầu, các giá trị trong thân) rồi **chép nguyên khối header/footer** của template; trung vị 65 % placeholder của tài liệu bị bỏ (Q1 6 %, Q3 94 %). Tỉ lệ bỏ theo loại: EMPLOYEE_ID 287/289, PROJECT 495/530, DOC_ID 382/530, các loại khác ~50 %, COMPANY 155/530. 245/530 tài liệu chỉ sót ở 7 dòng đầu. Là hành vi của model 8B với prompt dài (~3.2k token), không phải lỗi pipeline → giữ nguyên, báo cáo kèm cột "còn placeholder".
  - Lỗi phụ của `clean_output` (`rcd/honeydata/prompts.py`): khi model mở đầu bằng "Here is …:" rồi `<document>`, câu dẫn bị bỏ nhưng thẻ `<document>` còn lại (bỏ thẻ chạy trước bỏ câu dẫn). Llama-3: 338 / 350 trên 1000 output (run 1 / 2) còn dòng `<document>` đầu; gpt-oss: 0. Ảnh hưởng FC/CC nhỏ (thừa 1 dòng). Không sửa (user 2026-10-23: đầu vào và hậu xử lý giống nhau cho mọi model; đây là lỗi của model).
- Prompt v1 với Qwen3/Mistral: chép lại template hoặc in danh sách giá trị thay vì điền (FC ~0.5) — chỉ ghi nhận, các model này không dùng.

## Kaggle (chi tiết: [llm-hosting.md](llm-hosting.md), skill `kaggle-llm-hosting`)

- Mount Kaggle Models đọc ~16 MB/s; HF + hf_xet ~220 MB/s → luôn tải từ HF. Model gated trên Kaggle không mount nếu account chưa đồng ý license.
- Kaggle **không lưu log/output của session bị hủy** → để run lỗi tự kết thúc; log có cấu trúc + heartbeat trong `probe.log`.
- `python -m venv` hỏng do sitecustomize của image → venv bằng `uv`, env bỏ `PYTHONPATH`. Worker vLLM cần `if __name__ == "__main__"` (spawn). vLLM chọn TRITON_ATTN trên sm_75; KV ~81k token.
- vLLM không chạy gpt-oss MXFP4 trên T4 (cần sm ≥ 8.0) → llama.cpp. Build llama.cpp từ source trên Kaggle ~27 phút (CMake thiếu `CUDA::cuda_driver` → `-DGGML_CUDA_NO_VMM=ON`); release b11796 có sẵn bản `ubuntu-cuda-12.8-x64`.
- llama.cpp gpt-oss-20b trên 1 T4, 8 slot: một bước decode 68–76 ms với 8 request, 57 ms với 2 → thông lượng gần tỉ lệ với số slot.
- Image pin `gcr.io/kaggle-private-byod/python@sha256:37c64f…` = torch 2.10 cu128, Python 3.12, driver 580, transformers 5.0.
- Kaggle tự giải nén file `.tar.gz` trong dataset (thấy các file con trong `datasets files`) → notebook tìm cả file nén lẫn thư mục đã giải nén.
- Không có cách dừng session từ ngoài → mọi notebook có cell `GUARD` (hết ngân sách giờ / 20 phút không tiến triển → kill tiến trình con, kết thúc kernel, giữ output). Thử local 2026-10-22: dừng đúng cả 2 điều kiện, tiến trình con bị kill.

## Khác

- pandas `df.flags` là thuộc tính → `df["flags"]`. File container tạo trong `/work` thuộc root → runner `chown` / xóa qua `docker exec rcd-lab`.
- **Không chạy việc khác trên máy trong lúc campaign đo** (kể cả build image, phân tích, container thử): lần chạy trùng thời gian bị xóa để chạy lại. Muốn làm việc nặng → `touch results/campaign.stop`, đợi campaign dừng.
- `pgrep -f <mẫu>` trong một vòng `bash -c` khớp chính dòng lệnh chứa mẫu → vòng chờ không bao giờ kết thúc; chờ theo PID.
