# Phát hiện đã kiểm chứng

Những điều đã đo hoặc thử ra, để không phải khám phá lại. Mỗi mục: hiện tượng → nguyên nhân / cách xử lý. Lựa chọn kỹ thuật kèm lý do nằm ở [deviations.md](deviations.md); chi tiết tự host LLM ở [llm-hosting.md](llm-hosting.md).

Bài học thực hành, thất bại cần tránh và mức chắc chắn của nguyên nhân:
[lessons-learned.md](lessons-learned.md).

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

- **Tái xuất hiện dù clocksource đúng (2026-10-24):** sau reboot, đã đổi `tsc` → `hyperv_clocksource_tsc_page`, nhưng probe kèm 1 lượt Exp4 không bão hòa vẫn thấy bước nhảy +1.001 / +1.189 s. Probe riêng 80 s monotonic khi lab nghỉ thấy +1.138 / +1.123 / +1.177 s; realtime trôi qua 83.483 s, raw 82.661 s. `systemd-timesyncd` active, poll 32 s, NTP offset khoảng +1.1 s. Không đủ kiểm tên clocksource; phải kiểm cả probe không có bước nhảy trước khi nhận số chính thức. Dữ liệu: `results/trial/exp1_tls/clock_diag_20261024/idle_probe.jsonl`; can thiệp kiểm nguồn lỗi bên dưới.
- **Can thiệp NTP A–B–A (2026-10-24):** NTP bật → 3 bước nhảy/80 s; dừng 90 s theo phép của user → 0 bước; bật lại → 2 bước +1.087 / +1.120 s trong 80 s. NTP đã được bật lại đúng yêu cầu. Đây là bằng chứng việc chạy timesyncd góp phần gây bước nhảy trong trạng thái máy này; không quy toàn bộ lỗi đồng hồ cho clocksource hay CPU. So syscall trực tiếp với vDSO lệch tối đa <0.2 ms, cùng thấy bước nhảy. `CLOCK_MONOTONIC_RAW` khớp clock Hyper-V PTP trong probe ~30 s; monotonic sau khi bật lại NTP chậm ~2.76 % so raw. Dừng NTP 120 s tiếp theo không nhảy nhưng tốc độ còn lệch −0.424 % → **chưa đủ nhận kết quả chính thức**. Số gốc/tổng hợp: `results/trial/exp1_tls/clock_diag_20261024/{ntp_off_probe,ntp_restored_probe,hyperv_ptp_probe,ntp_off_120s_unsettled}.jsonl`, `summary.json`.
- **Nguồn vận hành NTP/WSL:** [Ubuntu WSL time sync](https://ubuntu.com/wsl/docs/stable/explanation/time-sync/) nêu NTP guest có thể xung đột đồng bộ Hyper-V và khuyến nghị tắt timesyncd trên Ubuntu 24.04 khi dùng đồng bộ Hyper-V. Máy hiện chỉ có distro Ubuntu chạy, `hv_utils.timesync_implicit=1`. Đây là cơ sở kiểm thêm thời gian ổn định, không thay chứng cứ đo tại máy. User cho phép dừng NTP trong phiên đo rồi tự bật lại; service tạm dùng `ExecStopPost=systemctl start systemd-timesyncd` để khôi phục cả khi job lỗi, không đổi auto-start.
- **Ổn định sau dừng NTP (2026-10-24):** dừng NTP, đợi 60 s, rồi probe 120 s: 0 bước nhảy, sai lệch monotonic/raw toàn probe −0.0095 ppm; mọi cửa sổ 10 s lệch <0.4 ppm. Dữ liệu: `results/logs/measurement_20261024/clock_clock.jsonl`. Điều này ủng hộ cần khoảng ổn định sau dừng NTP; chưa xác định thời gian tối thiểu. Helper dùng cùng bước chờ trước mỗi phiên, gate vận hành: không bước nhảy >50 ms, lệch với raw <0.1 % cả toàn probe và từng cửa sổ 10 s. Đây là gate chất lượng đồng hồ, không thay tiêu chí của bài; tiếp tục probe suốt từng phép đo.
- **Probe tải nền 2026-10-24:** `results/trial/exp4/background_probe_20261024/comparison.csv` so cùng cấu hình Exp4 `one_nosat` (120 gói, quota 3000/10000 µs, RAM 4 GiB, không pin CPU). Lượt mới: CPU toàn bộ mẫu 2.49 %, ΔRTT 1.731 ms, handover 0.881 ms, không mất gói/RST; bốn lượt cũ CPU thấp: ΔRTT 0.609–1.471 ms; r2 CPU 22.09 %: ΔRTT 4.748 ms, handover 3.342 ms. **Chỉ chẩn đoán** vì probe đồng hồ trượt; cũng chưa tái tạo tải CPU 21–35 %, nên chưa kết luận task nền không ảnh hưởng hay cô lập CPU đủ.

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

## TLS native — các nguyên nhân đã tách

- Chuyển backend qua CRIU sau frontend TCP cố định giữ phiên; PCAP private kiểm
  dịch vụ chuyển thực sự. H2 cần multiplex và shaping đúng chiều để tiến gần
  throughput Table 2; OVS public forwarding giảm đường đi qua controller.
- FQ pacing và CPU affinity không cải thiện bộ tiêu chí, đã giữ mọi lượt lỗi.
  KS strict vẫn trượt cả control–control; chưa thể quy mọi lệch cho migration.
  Kết quả và giới hạn tại [tổng hợp TLS](../results/trial/exp1_tls/comparison_20261026/README.md),
  nguyên nhân đã biết/chưa biết và cách tránh lặp tại [bài học](lessons-learned.md).

## Exp2 — boot guest

- Trên host native 2026-10-25, `systemd-analyze blame` chỉ ra dịch vụ honeydata của
  rebuild chờ ổ ISO không tồn tại, trong khi Exp2 không dùng LLM. Golden riêng mask
  dịch vụ này giữ cold boot/CoW/readiness và qua 3 cặp full Exp2; đã chọn chính thức.
  Số đo và provenance ở [results.md](results.md#exp2--phương-án-chính-từ-2026-10-25),
  chi tiết boot ở [trial](../results/trial/exp2/boot_profile_20261025/README.md).
  Dùng `blame` cạnh `critical-chain`, không cộng thời gian các unit chạy song song
  ([systemd-analyze](https://www.freedesktop.org/software/systemd/man/258/systemd-analyze.html)).

## Exp3

- JSON-field renderer tăng FC nhưng dấu chấm của tên/viết tắt giả làm lệch căn
  câu, khiến CC index giảm dù CC best-match cao. Quy tắc định dạng theo phong
  cách trường gốc tăng CC pilot; full giữ fixed-rule và thêm Faker-style control,
  faithful chấm cùng runtime, 900 ID ngoài pilot. Đây là xử lý ngoài bài;
  [trial](results-trial.md), [bài học](lessons-learned.md#exp3--honeydata).

- **Trial hậu xử lý 2026-10-25:** bỏ wrapper không kéo CC lên, FC Llama còn giảm;
  điền placeholder theo mapping bằng Faker giải quyết residue gpt-oss nhưng CC gần
  như không đổi. Không chọn làm chính. Số đo đủ 2 × 1000/model và giới hạn ở
  [wrappers](../results/trial/exp3/wrappers_20261025/README.md),
  [residue](../results/trial/exp3/residue_20261025/README.md). Placeholder tự thêm
  ngoài mapping được giữ để báo lỗi, không âm thầm bỏ tài liệu khó.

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
- **Không chạy việc khác trên máy trong lúc campaign đo** (kể cả build image, phân tích, container thử): lần chạy trùng thời gian chuyển trial kèm lý do trước khi chạy lại trong thư mục mới. Muốn làm việc nặng → `touch results/campaign.stop`, đợi campaign dừng.
- `pgrep -f <mẫu>` trong một vòng `bash -c` khớp chính dòng lệnh chứa mẫu → vòng chờ không bao giờ kết thúc; chờ theo PID.

## Phiên 2026-10-26: đối chứng mới và giới hạn

- [ICMP offload](../results/trial/exp4/icmp_offload_20261026/README.md): OVS+IDS
  khôi phục TCP/alert/cut3/3 dưới cùng nominalICMPschedule, control3/3connectfail.
  RTT151.711ms, Δ1.188ms; hostCPU63.92% nên chưa kết luận giảm toàn platform.
- [Directboot](../results/trial/exp2/direct_kernel_20261026/README.md): boot-only
  N5 giảm20.83%; full chưa có cohort paired hợp lệ để chọn. Hồ sơ loại lô ở [vận hành](operation/incidents.md).
- [ConstrainedJSON](../results/trial/exp3/constrained_json_20261026/README.md):
  đãchấmmacro: LlamaCCgiảm, Qwentăngnhỏ nhưng model-fieldsgiảm; khôngchọn.
- [Fieldaudit](../results/trial/exp3/field_validity_audit_20261026/README.md):
  PHONE Llama unique4.6–5.95%, gpt14.85–16.30%, Faker100%; metricmacro không đủ realism.
- Hai lỗi tooling tái hiện/sửa/regression: analyzerconnectfailed/earlyEOF/loss,
  watcher bỏunknownstatus/pullfailed. Full72tests pass trước đóng phiên.

## Phiên tiếp tục: ACK starvation được xác nhận

Blocking cũ giữ ACK cùng request trong lúc clone boot; victim retransmit response
đã tới client. Repro handler với TCPstate thật phát hiện ACK không được forward;
control full ba lượt cùng có4serverpayloadretrans trước cut. Chỉ tách/forward ACK
thật, giữ payload chờ clone → ba treatment không retrans, giữ chức năng mạng.
Đây là cải tiến ngoài paper, không làm coldboot/blockingpause biến mất.
[Trial/PCAP audit](../results/trial/exp2/ack_during_clone_20261026/README.md),
[cohort chọn](../results/official/exp2/ack_during_clone/README.md).

ReactiveICMP học flow động hoạt động, giảm CPUcontroller nhưng lab/hostcost tăng;
không phải SnortCPU chi phối theo scopes đo được. Cần profile perprocesslab để
phân biệt nguồnICMP và kernel/OVS; chưa xác nhận busywait hay thành phần nào.
[Phạm vi và counter](../results/trial/exp4/reactive_icmp_cache_20261026/README.md).
Qwenhybrid đã chấm đủ/chọn riêng; Faker vẫn ngang/hơn, PHONElặp và SSgiảm so
faithful là giới hạn công khai, không kết luận LLM tốt hơn renderer/Faker.

## Profile ICMP — 2026-10-26 sau22:45

Cache+ping làm CPUlab tăng chủ yếu ở processping, không phải OVS: PID~515% trong
lab527%mộtcore. Canthiệp hping3/cùngIP84B giảm lab~15.66%, rate~1968vs2000echo/s,
TCP120reply/redirect101/0retrans cả3lượt. Timing/jitter và IDSCPU khác nên chưa
chọn official; nguồn/giới hạn ở [trial](../results/trial/exp4/icmp_process_profile_20261026/README.md).

## TLS pacing scout — 2026-10-26 sau22:45

BBRnamespace front/a1 với backendCUBIC chuyểnCRIU thànhcông; không táihiện bindfail
trong1lượt, chưa chứngminh nguyênnhân lỗicũ. CUBIC49.734Mbps/delta0%, BBR47.490/
delta−.020729%, cảhaiKSfail và repeatcontrol cũngfail. Dmedianrepeat lớn hơn
primary; chưa đủ quy riêng migration. [Raw/giớihạn](../results/trial/exp1_tls/public_bbr_20261026/README.md).

## Pi4 hardware mapping — 2026-10-27

Nguồnchínhthức cóPi4CortexA72bốncore/4GB,1.5và1.8GHztùybo/firmware;
paperkhôngnêurevision/xung. KhôngsuyCPUquotaInteltừGHz.
[Thông số/nguồn](paper/pi4-hardware-profile.md).

Reference7zip1500/1800đãthửkhácactualworkers4/1, mappingbịbácbỏ dùmedianmean
khớpmốc. 4runquota0.46/0.50đủ120reply/cut101/noRST/retrans nhưng không thể dùng
kếtluậnPiGHzgầnpaperhơn. Raw vàguard ở [trial](../results/trial/exp4/pi4_indirect_calibration_20261026/README.md).

## TLS packet pacing 2026-10-27

GSO1frontendcùngFQxóaburstIPI<=10usởsource/attacker trong3run, nhưngprimaryKS
vẫn96/171fail/controls90/171; giữtrial. TBFoneframe giảmarrivalburstnhưng thêm
queuedelay, TBFđơnΔRTT+46.398ms/KS171/171fail, kết hợp+3.416ms/85fail.
Khôngsuy causeGSOđơnđộc cho mọiKS; CPUTimeorderconfoundghiđầyđủ. [Artefact vàbài học](../results/trial/exp1_tls/single_segment_return_20261027/README.md).

## MQTT và KS sampling — 2026-10-27

NODELAY xác nhận tác động packetization/echo-wait, không giải quyết KS trên3rep;
[raw, cơ chế và giới hạn](../results/trial/exp1_tls/mqtt_nodelay_20261027/README.md).
Audit66lượt hiện có không thấy lỗi D; mẫu tham chiếu/cỡ mẫu/số cửa sổ ảnh hưởng p.
Timestamp đảo thứ tự gộp chiều không ảnh hưởng primary bulk trong cohort này.
[Trả lời năm câu hỏi và bằng chứng](analysis/ks-sampling-audit-20261027.md).


## MQTT scheduling — phiên tiếp2026-10-27

[Thread/singleloopcohort](../results/trial/exp1_tls/mqtt_single_loop_20261027/README.md)
đủ18run: singleloop giảmpublish→socketwrite nhưngKSchưaổnđịnh. Polltrước publish
đẩy networkprocessing lêndeadline; timerslackfeederactual50000ns. Đây làcăn cứ
thử poll-after/low-slack ởcohortmới, chưa chứngminh toàn bộnguyênnhânKS.

## Audit quality và scheduler refinement — 2026-10-27

MQTTpoll-after/timerslack giảm trễ lịch gửi nhưng primaryKS không ổn định;
[full27run/từng D,p](../results/trial/exp1_tls/mqtt_poll_after_slack_20261027/README.md).
Entityregistry v1 tăngPHONEdiversity nhưng surfacekeys bỏ sót collisiondigits;
[full2×1000×3model và paired900ID](../results/trial/exp3/entity_repair_20261027/README.md).
Không chọn official chỉ từ macro hoặc timerlateness đã cải thiện.

CanonicalPHONEregistry đã kiểm đủ6000docs: PHONE2000/2000, EMAIL2245/2245entity,
0normalizedcollision/0inconsistency từngrun. Đây làsửa uniqueness ngoài paper,
chưa kết luận macro khi chưa chấm. [Kỹ thuật và evidence](../results/trial/exp3/entity_normalized_repair_20261027/README.md).

H2native-ns audit đã đủ9run/3rep,354/2052windowverdict đổi khi floor-us cùngrecords,
nhưng cảhai vẫn0/3primaryKS. Độ phân giải ảnh hưởngp, chưa giải quyếtgate;
[raw/D,p/diễn giải](../results/trial/exp1_tls/timestamp_ns_20261027/README.md).

## Chốt phiên — 2026-10-27

Exp4loadcurve30/30functional,liveSnortDAQknown/dropped0; deadline đạt rate sát hơn
hping nhưng CPU không giảm đồng đều. [Kết quả đầy đủ](../results/trial/exp4/loadcurve_deadline_20261027/README.md).
MQTTordinalaudit0/45eligible do TCPsplit/coalesce, chưa có attributionjitter;
[witness và giới hạn](../results/trial/exp1_tls/mqtt_interval_decomposition_20261027/README.md).
CanonicalPHONE đã chấm/import/paired đủ; uniqueness tăng, macro chỉ tăng rất nhỏ
soentityv1, [source](../results/trial/exp3/entity_normalized_repair_20261027/README.md).
Ba module an toàn mới chỉ là [đề xuất/kế hoạch](analysis/pipeline-safety-references-20261027.md).

## MQTT byte-offset sau ordinal failure — 2026-10-27

[Audit45lượt](../results/trial/exp1_tls/mqtt_byte_offsets_20261027/README.md) ghép TCP
byte ranges kể controlwrites, giữ split/coalesce và gate coverage:45/45 đủ20s.
Có khác biệt KS ngay ở publish-call và repeat-controls; chưa thể quy mọi lỗi cho
migration/path. PUBLISH-completion diagnostic khác raw IPI, không đổi official.

## Fresh KS / Nginx request lifetime — 2026-10-27 tối

[Bằng chứng40872test](analysis/ks-fresh-confirmation-20261027.md): D khớp ECDF,
exact/asymp0verdictflip,30fallback được ghi thật. Nearestpre/post đạt6/6 nhưng
indexed/fixedpre-allpost0/6; hai control cũng0/6. Sampling và số cửa sổ ảnh hưởng
kết luận; chưa đủ biết cách tác giả tính. ACF thực lag1 âm, không dùng mô phỏng
AR1dương làm nguyên nhân mặc định.

Hiệu chuẩnTCPpayload khớp51.30Mbit/s nhưng chạm giới hạnrequest củaNginx1.18:
[4control kiểmdirective](../results/trial/exp1_tls/h2_request_cap_20261027/README.md)
hỗ trợrequestcap góp đóngphiên sớm. Chưa fullhandover vớicapcao, strictRSTgates giữ.

## KS và pipeline guards — 2026-10-30

- KS primary thất bại do ba lớp: đa kiểm định (P(đạt)=0.9045^K, khớp MQTT 4/6, SSH/H2 0/6),
  nền không dừng tăng theo khoảng cách (Attacker 7.2%→24%, khác run 30%; frontend ≈9–12%), và KS
  trên IPI đã pace đo jitter µs (D~Δtỉ lệ ở mode ρ=.81, ~tốc độ ρ=.09). Redirect thấy ở frontend,
  bị che ở Attacker. [Phân tích](analysis/ks-root-cause-20261030.md).
- Clone manager gốc: request đồng thời → nhiều QEMU cùng tên/orphan; lỗi sau spawn để lại QEMU.
  Sink ISO gốc ghi mọi tên theo basename, không kiểm PII/placeholder. Guest clone tới được API
  manager và SSH victim qua mgmt0. Đã tái hiện ở harness, chưa trên VM thật.
  [P1](../results/trial/pipeline/p1_clone_admission_20261030/README.md),
  [P2](../results/trial/pipeline/p2_artifact_gate_20261030/README.md),
  [P3](../results/trial/pipeline/p3_mgmt_isolation_20261030/README.md).
- Exp3: classifier ký tự tách bản gốc khỏi mọi generator (AUC≈1) qua định dạng giá trị. Hybrid
  official có 39–41% giá trị khuôn mẫu (gốc 1.6%); canonical 13–19%. FC/CC/SS không thấy điều này.
  [Trial](../results/trial/exp3/detectability_20261030/README.md).
- KVM: clone manager gốc kẹt sau một boot lỗi (port OVS mồ côi làm request kế tiếp 500); QEMU chết vẫn
  chờ 180 s. Không gate thì PII gốc vào `/srv/corp` guest; clone đọc được API manager và SSH victim qua
  mgmt0. Guard P1–P3 giữ chức năng Exp2 3/3, overhead ~+0.02 s. Exp2 không LLM: clone mang file thật
  (hd_leak=1.0). [Pilot](../results/trial/pipeline/kvm_pilot_20261030/README.md),
  [hồi quy](../results/trial/pipeline/exp2_guarded_20261030/README.md).
- P4 restore: readiness ~0.25 s so với ~4 s coldboot, nhưng đồng hồ guest lùi bằng tuổi snapshot; state
  lấy sau `stop` khiến clone kẹt paused. [Trial](../results/trial/pipeline/p4_restore_20261030/README.md).
- P5: sinh giá trị theo chữ ký định dạng đưa khuôn mẫu 13–19% → ~1%, FC/SS/CC-subset tăng nhẹ, nhưng
  ~50% giá trị trường do chương trình sinh. [Trial](../results/trial/exp3/format_repair_20261030/README.md).
- Tiêu chí KS song song trên H2: KS-placebo 4/6 (Attacker) / 5/6 (frontend), KS-local 6/6 / 5/6, primary
  0/6. Monitor cùng flow phát hiện jitter thêm 5 µs nhưng không cờ redirect thật ở Attacker (0/6).
- P4 + honeydata: snapshot đã wipe + hot-plug ISO approve + attest cho clone C/I sẵn sàng 0.7–1.35 s so với
  4.5 s coldboot. P5 trên GPU đủ 2×1000: CC primary +0.002, FC +0.004, SS +0.008 so canonical.

## Pipeline đợt 2 — 2026-10-30 (chi tiết: README từng trial)

- Direct kernel boot +~27 MiB RSS QEMU/clone = bản sao kernel trong QEMU (13.5 MiB anon) + initrd mmap (13.9 MiB, page cache chung); RAM guest như BIOS; `quiet` không đổi RSS → [rss_diag](../results/trial/pipeline/rss_diag_20261030/README.md).
- Manager gốc + client retry (timeout) → retry lấy lại tên clone đang boot, xóa overlay dưới QEMU đang chạy, 500; flow ở lại victim. op_id + admission full: retry gắn vào boot đang chạy, 1 QEMU → [p1_opid](../results/trial/pipeline/p1_opid_exp2_20261030/README.md).
- Clone restore từ cùng snapshot tái phát cùng chuỗi CRNG (16 byte urandom đầu: 3 giá trị/9 clone) tới lần reseed; seed + `RNDRESEEDCRNG` khi resume sửa được (9/9 khác). `boot_id` vẫn chung → [p4_identity](../results/trial/pipeline/p4_identity_20261030/README.md).
- Controller dịch TSval (`dts`) nên không lộ uptime clone, nhưng TS clock đứng yên trong lúc chờ clone: TSval hụt so với thời gian thực đúng bằng khoảng dừng (blocking −3.3…−4.6 s; async+restore −0.05…−0.11 s). Sửa `ts_wallclock` (cộng thời gian từ gói victim cuối tới lúc nhận SYN/ACK của clone): −2.8…−5.3 ms (blocking), −1.0…+1.2 ms (async+restore); dùng `now` thay thời điểm SYN/ACK thì tính trùng khi có bắt tay lúc alert (+85…+108 ms).
- Exp2 async + LLM live: LLM (Gemini ~2.5 s) chiếm ~70% readiness restore; coldboot + LLM không kịp trong 25 gói còn lại sau alert (teardown giết clone đang boot). Pool honeydata sinh trước → readiness 1.5–1.9 s, cut 112–114 → [p4_honeydata](../results/trial/pipeline/p4_honeydata_exp2_20261030/README.md).
- P6b online: ngưỡng placebo hiệu chỉnh ở cohort khác → false alarm 2/3 phiên mới; redirect thật và netem 50 µs phía backend không tách khỏi nhiễu ở frontend (FQ pacing hấp thụ); jitter cộng tại điểm đo 3/3; rollback CRIU 0.15–0.18 s an toàn → [p6b_online](../results/trial/exp1_tls/p6b_online_20261030/README.md).
