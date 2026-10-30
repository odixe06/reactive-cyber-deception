# Pipeline mới 2026-10-30: lý do, tiêu chí đánh giá và trạng thái

Quyết định phạm vi: [decisions](../decisions.md) dòng 2026-10-30. Kế hoạch gốc P1–P3 và references
R1–R7: [pipeline-safety-references](pipeline-safety-references-20261027.md). Trạng thái chạy chỉ ở
[handover](../operation/handover.md). Mọi module nằm sau flag, mặc định tắt; official không đổi.

## 1. Tiêu chí đánh giá: vì sao cần thêm và thêm gì

Metric của bài (Table 2, KPI#1/#2, FC/CC/SS) chỉ đo **giống thật/hiệu năng**. Các pipeline mới
thêm quyết định chấp nhận/từ chối, nên cần thêm metric **an toàn/khả dụng/chi phí**. Đồng thời vẫn
giữ metric bài để phát hiện hồi quy.

| Khâu | Metric bài (giữ, so hồi quy) | Metric thêm | Vì sao thêm (bằng chứng) |
|---|---|---|---|
| Exp1 TLS | ΔRTT, ΔTh, retrans, mọi KS p>.10, noRST | KS-placebo, KS-local, effect-D, frontend sensitivity ([định nghĩa](ks-root-cause-20261030.md#hệ-quả-cho-đánh-giá-pipeline-mới)) | control-vs-control trượt 30%; tiêu chí mọi cửa sổ có P(đạt)≈0 ở H2/SSH dưới null |
| Exp2 clone | KPI#2 readiness, RSS, alert100/cut101, noRST | spawn/op, peak active+reserved, orphan, 409/503 có cấu trúc, benign completion, \|cut−101\|, RTTmax | harness A tạo 32 QEMU cùng tên/31 orphan; async trial cut 122–128 |
| Exp2/3 deploy | — | escape rate fixture, false reject, doc/asset acceptance, attestation hash trong guest | A lọt 13/13 fixture; faithful Llama 100% asset fail-closed |
| Isolation | — | unauthorized connect/bytes tới canary, readiness hợp lệ, overhead | A: clone tới API manager và SSH victim qua mgmt0 |
| Exp3 chất lượng | FC/CC/SS | detectability AUC (classifier thật-vs-giả), type/entity/uniqueness | Faker-style ngang LLM trên FC/CC/SS nên bộ metric đã bão hòa |

Quy tắc chung: ngưỡng invariant (orphan=0, escape=0, unauthorized=0) là quy định module; ngưỡng
overhead khóa trước mỗi cohort; N≥3 lặp/cặp, đảo thứ tự; báo mọi lần fail.

## 2. P1–P3: bổ sung "rút ra từ thử nghiệm nào"

| Đề xuất | Bằng chứng nguồn gốc (trước 30/10) | Bằng chứng mới 30/10 | Trạng thái |
|---|---|---|---|
| P1 admission/reservation/idempotency | Exp2 boot ~3.9 s blocking (official ACK) tạo cửa sổ race; Exp1 ca two/seq có nhiều alert; controller timeout 120 s; source nhả lock trước boot | [Harness](../../results/trial/pipeline/p1_clone_admission_20261030/README.md): A khuếch đại 32 req → 32 QEMU cùng tên, 31 orphan; C 1 spawn, peak≤2, 409, 0 orphan | Harness xong; KVM pilot + full Exp2 chờ Docker |
| P2 artifact gate | Exp3 faithful placeholder (Llama 504–530, Qwen 845–862), trùng NAME; repair chỉ offline; guest fail-open 2 s | [Fixture + offline](../../results/trial/pipeline/p2_artifact_gate_20261030/README.md): A lọt 13/13, B 0/13; hybrid 100% qua, faithful Llama 0% asset deploy được | Xong phần offline; pilot attestation chờ Docker |
| P3 mgmt/egress isolation | Source: manager 0.0.0.0:8081, mgmt0 chung victim+clone; Exp2 decoy có SSH thật | [Harness netns](../../results/trial/pipeline/p3_mgmt_isolation_20261030/README.md): A 8/8 unauthorized, B 0/8, readiness 3/3 | Harness xong; probe VM thật chờ Docker |

## 3. Pipeline mới đề xuất thêm

### P4 — Exp2: async handover + restore snapshot (nhánh kiến trúc riêng)

**Rút ra từ:** blocking official có RTTmax ~3.93 s, tức attacker thấy khoảng dừng. Async trial
2026-10-26 có RTTmax ~159 ms nhưng cut ở gói 122–128, trễ vì victim phục vụ tiếp trong lúc boot.
Quiet console/direct kernel chỉ giảm readiness 24–34%, sàn coldboot vẫn ~2.9 s. Tức là coldboot
đặt giới hạn dưới cho \|cut−101\| khi chạy async. Restore một VM đã boot sẵn (phương án (c)
"suspended machine" bài có cân nhắc) nhắm readiness <1 s: latency phẳng như Fig. 5 mà cut vẫn gần 101.

**Thiết kế:** snapshot golden sau khi dịch vụ sẵn sàng (QEMU `migrate` ra file hoặc internal
snapshot); clone = overlay CoW + `-incoming`; honeydata hot-plug sau restore (bắt buộc đi qua P2
gate và attestation). Đồng bộ đồng hồ guest ngay sau restore.

**Tiêu chí:** readiness, \|cut−101\|, RTTmax/p99 trong lúc clone, noRST/retrans, RSS/disk,
offset đồng hồ guest sau restore, attestation honeydata, và bảng secret dùng chung giữa các clone
(machine-id, entropy seed, SSH host key). Đối chứng: blocking_ack official và async coldboot cùng phiên.
**Rủi ro:** tái dùng state giữa clone; không còn là coldboot nên phải báo riêng, không trộn KPI#2.

**Pilot 30/10 ([README](../../results/trial/pipeline/p4_restore_20261030/README.md)):** readiness 0.22–0.25 s
so với 3.3–4.3 s coldboot, RSS tương đương; nhưng đồng hồ guest lùi bằng tuổi snapshot (−11 tới −30 s).
Snapshot lấy sau `stop` thì clone kẹt paused (lỗi v1). Cần chỉnh đồng hồ trước khi chạy Exp2 full.
**Sau khi thêm rtcsync + gating đồng hồ:** Exp2 full async+restore N=3: cut 106–111, RTTmax 158–160 ms,
readiness 0.81–1.62 s, 0 loss/RST/retrans; async coldboot không kịp chuyển (cut 125), blocking_ack RTTmax
3.3–4.3 s. Tradeoff: 5–10 gói sau alert do victim phục vụ, state dùng chung, chưa ghép honeydata.

### P4c — định danh riêng cho clone restore (đợt 2, 30/10)

**Rút ra từ:** P4 pilot — mọi clone restore dùng chung mgmt MAC/IP của snapshot (chỉ 1 clone/lần) và chung state
RNG. **Thiết kế:** ISO `RCDID` hot-plug ngay khi resume; guest `rcd-idwatch` đổi MAC/IP mgmt, nạp seed và ép reseed
CRNG (`RNDRESEEDCRNG`); flag `RCD_RESTORE_IDENTITY`. **Kết quả ([README](../../results/trial/pipeline/p4_identity_20261030/README.md)):**
3 clone restore đồng thời × 3 lặp đạt 9/9, readiness 1.29–1.63 s, IP/MAC riêng, cô lập 0/18. Phát hiện: 16 byte
urandom đầu sau resume chỉ có 3 giá trị trên 9 clone (CRNG tái phát); sau reseed 9/9 khác. Còn lộ: `boot_id` chung,
`permaddr` của NIC mgmt. TCP timestamp: tốc độ 1 kHz giữ, không lộ uptime, nhưng TSval đứng yên trong khoảng dừng
(blocking −3.3…−4.6 s so với thời gian thực, async+restore −0.05…−0.11 s) → `ts_wallclock` ở controller sửa còn
−2.8…−5.3 ms (blocking) và −1.0…+1.2 ms (async+restore, bản v2 lấy thời điểm nhận SYN/ACK). Exp2 thêm N=8: async+restore
readiness 1.04±0.33 s, cut 104–111, RTTmax ~159 ms; blocking_ack 4.13±0.34 s, cut 101, RTTmax ~4.16 s.

### P4d — honeydata pool (đợt 2, 30/10)

**Rút ra từ:** Exp2 + Gemini qua restore ([README](../../results/trial/pipeline/p4_honeydata_exp2_20261030/README.md)):
readiness 3.46–3.90 s, LLM chiếm 2.4–2.6 s, cut 124–125; coldboot + LLM không chuyển được trong phiên. Honeydata chỉ
phụ thuộc asset nên sinh trước alert được. **Thiết kế:** `RCD_HONEYDATA_POOL`, mỗi clone C/I lấy một bộ (dùng một lần),
gate vẫn approve lúc dựng ISO. **Kết quả:** readiness 1.53–1.89 s, cut 112–114, RTTmax ~155 ms, hd_leak 0.

### P1 end-to-end — controller gửi op_id (đợt 2, 30/10)

[README](../../results/trial/pipeline/p1_opid_exp2_20261030/README.md): op_id không hồi quy (cut 101, readiness ~4.23 s).
Timeout ép 1 s × 2: manager gốc trả 500 (retry tái dùng tên clone20, xóa overlay dưới QEMU đang chạy), flow ở lại
victim thật 3/3; manager full gắn retry vào lần boot đang chạy, 1 QEMU, cut 101 3/3.

### E2-combo — Exp2 giữ coldboot: tổ hợp đã có, còn mở chi phí RAM

Kiểm lại 30/10: `quiet` là tham số cmdline nên chỉ áp được qua direct kernel; ô bootloader+quiet
cần sửa grub trong image. Tổ hợp ACK + mask/repack + direct + quiet **đã đo đủ 3 cặp full** ở
[quiet_console_resumed](../../results/trial/exp2/quiet_console_resumed_20261027/README.md):
readiness −24.75%, QEMU RSS +10.55%. Không chạy lại factorial trùng. Phần còn mở là nguyên nhân
RSS tăng (smaps/guest memory theo đường boot) trước khi chọn; đó là đo chẩn đoán, không phải pipeline mới.
**Đã đo 30/10 ([README](../../results/trial/pipeline/rss_diag_20261030/README.md)):** RAM guest như nhau; phần tăng
~27 MiB là bản sao kernel QEMU giữ (13.5 MiB anon) + initrd mmap (13.9 MiB, page cache dùng chung); `quiet` không ảnh
hưởng RSS. Chi phí cố định theo kích thước kernel/initrd.
Hồi quy chức năng của P1–P3 trên Exp2 chạy ở cohort `exp2_guarded_20261030`.

### P5 — Exp3: bộ kỹ thuật honeydata kết hợp + metric detectability

**Rút ra từ:** hybrid fields/sentence-style là phương án duy nhất có FC/CC cao và 0 placeholder
trên mọi model. Canonical entity registry sửa PHONE collision. P2 cho thấy chỉ hybrid deploy được
an toàn. Faker-style control ngang LLM trên FC/CC/SS. Combo = hybrid + canonical entity + P2 gate.
**Bằng chứng mới 30/10 ([trial](../../results/trial/exp3/detectability_20261030/README.md)):**
classifier thật-vs-giả tách được mọi nguồn (AUC≈1), đặc trưng là *định dạng giá trị*. Format
fidelity: hybrid official vẫn có 39–41% giá trị khuôn mẫu, SĐT khác nhau 16–30%; canonical còn
13–19% và 52–73%; Faker 1.4% và 96%. Vì vậy combo thêm bước **sinh giá trị theo chữ ký định dạng**:
mỗi trường lấy chữ ký (mã quốc gia, nhóm chữ số, tiền tố `EMP-`/`DOC-`, kiểu domain) từ giá trị gốc
cùng loại, sinh giá trị mới khớp chữ ký và loại danh sách khuôn mẫu (555/1234/…). LLM giữ phần văn
bản và tính nhất quán giữa các trường. Đánh giá: FC/CC/SS (hồi quy), gate acceptance, format
fidelity (JSD/khuôn mẫu/độ khác nhau) và entity consistency; so với canonical và Faker-style cùng
renderer. Làm offline trên output có sẵn; Kaggle chỉ khi cần prompt mới.

**Đã chạy 30/10 ([README](../../results/trial/exp3/format_repair_20261030/README.md)):** khuôn mẫu
13–19% → 0.9–1.4%, SĐT khác nhau 52–73% → 86–91%, FC/SS tăng nhẹ, CC subset Llama .910 → .917,
gate 100%. Đổi lại, ~50% giá trị trường do chương trình sinh. Chưa có CC đầy đủ (cần GPU).

### P6 — Exp1 TLS: nền đo ổn định timing + stealth monitor (đề xuất)

**Rút ra từ:** [phân tích KS](ks-root-cause-20261030.md): nền không dừng nằm trên đường
frontend→Attacker; frontend dừng và là nơi duy nhất thấy dấu vết redirect (23% so với ~9%).
(Phương án đổi C-state/governor host đã bị user loại 2026-10-30.) **Đổi pipeline:** module giám sát trên mirror IDS tính KS-placebo/effect-D giữa cửa sổ trước
alert và sau handover ở phía frontend. Nếu vượt ngưỡng hiệu chỉnh placebo thì kích hoạt restore
(bài có nêu khả năng đảo kết nối). Tiêu chí: power với positive control (tiêm thêm jitter netem sau
handover), false alarm trên control, độ trễ phát hiện. **Đánh giá offline 30/10
([README](../../results/trial/exp1_tls/stealth_monitor_20261030/README.md)):** false alarm 1/12, phát hiện
jitter 5 µs 11–12/12, redirect thật bị cờ 0/6 (Attacker) và 2/6 (frontend). Chưa nối online/rollback.
