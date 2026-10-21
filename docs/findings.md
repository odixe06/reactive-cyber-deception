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
- Thời gian một lần chạy (2026-10-22): Exp1 ~70 s không bão hòa / ~117 s bão hòa; Exp4 ~49 s / ~100 s; Exp2 ~63 s → một lượt campaign (11 cấu hình, chưa TLS) ~15 phút.

## CRIU (Exp1 mã hóa)

- criu 3.16 (apt) lỗi vDSO trên kernel 6.18; **CRIU v4.3 build từ source** (trong `lab/Dockerfile`) `criu check` = "Looks good".
- Chuyển tiến trình giữa 2 netns cùng IP/MAC chạy được: chạy `criu dump` **trong netns victim** và `criu restore -d` **trong netns honey** (`nsenter --net=/proc/<pid>/ns/net`), cùng mount/PID ns → không phải dump namespace. Thử (2026-10-22): kết nối TCP đang mở đi tiếp 40/40 message, dump 44 ms, restore 41 ms, image 3.8 MB.
- netns tạo bằng `ip netns add` để lại bind mount `/run/netns/*` → dump lỗi "unreachable sharing"; Mininet dùng `unshare` nên không gặp.
- Không cho cả cây tiến trình chung một file stdout: bash ghi "Killed" vào file sau khi dump → restore từ chối ("File … has bad size"). Supervisor để stdout `/dev/null`, mỗi dịch vụ tự ghi log.
- Restore in "Iptables configuration failed" (network lock trong netns mới) nhưng vẫn rc=0 và kết nối không bị RST.

## Exp3

- SS ≈ 1 − tỉ lệ từ bị thay (r = 0.94). Biến thể metric chính: CC = `CC_bert_text_idx`, SS = `SS_doc` (+ `SS_corpus`). Evaluate BERT trên CPU ~25 phút / ~47k câu (v2 dài gấp ~5) → chạy trên Kaggle GPU.
- Prompt v1 với Qwen3/Mistral: chép lại template hoặc in danh sách giá trị thay vì điền (FC ~0.5) — chỉ ghi nhận, các model này không dùng.

## Kaggle (chi tiết: [llm-hosting.md](llm-hosting.md), skill `kaggle-llm-hosting`)

- Mount Kaggle Models đọc ~16 MB/s; HF + hf_xet ~220 MB/s → luôn tải từ HF. Model gated trên Kaggle không mount nếu account chưa đồng ý license.
- Kaggle **không lưu log/output của session bị hủy** → để run lỗi tự kết thúc; log có cấu trúc + heartbeat trong `probe.log`.
- `python -m venv` hỏng do sitecustomize của image → venv bằng `uv`, env bỏ `PYTHONPATH`. Worker vLLM cần `if __name__ == "__main__"` (spawn). vLLM chọn TRITON_ATTN trên sm_75; KV ~81k token.
- vLLM không chạy gpt-oss MXFP4 trên T4 (cần sm ≥ 8.0) → llama.cpp. Build llama.cpp từ source trên Kaggle ~27 phút (CMake thiếu `CUDA::cuda_driver` → `-DGGML_CUDA_NO_VMM=ON`); release b11796 có sẵn bản `ubuntu-cuda-12.8-x64`.
- llama.cpp gpt-oss-20b trên 1 T4, 8 slot: một bước decode 68–76 ms với 8 request, 57 ms với 2 → thông lượng gần tỉ lệ với số slot.
- Image pin `gcr.io/kaggle-private-byod/python@sha256:37c64f…` = torch 2.10 cu128, Python 3.12, driver 580, transformers 5.0.

## Khác

- pandas `df.flags` là thuộc tính → `df["flags"]`. File container tạo trong `/work` thuộc root → runner `chown` / xóa qua `docker exec rcd-lab`.
- **Không chạy việc khác trên máy trong lúc campaign đo** (kể cả build image, phân tích, container thử): lần chạy trùng thời gian bị xóa để chạy lại. Muốn làm việc nặng → `touch results/campaign.stop`, đợi campaign dừng.
- `pgrep -f <mẫu>` trong một vòng `bash -c` khớp chính dòng lệnh chứa mẫu → vòng chờ không bao giờ kết thúc; chờ theo PID.
