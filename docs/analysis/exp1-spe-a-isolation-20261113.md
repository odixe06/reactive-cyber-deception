# A — phân tuyến theo IP nguồn, 2026-11-13

User chốt IP nguồn lab cố định; nhắc giữ hoàn toàn profile baseline/Exp1.
[Quyết định](../decisions.md), [protocol](../../experiments/exp1_spe/a_isolation_protocol.json).
Không phải account identity hoặc chống giả mạo IP. B1/120 giữ nguyên.

## Ca kiểm và ownership

Pilot đầu dùng SSH-in-TLS để kiểm phiên xác thực/nonce/counter. Bốn role có
IP/port cố định: attacker10.0.0.3 ports43001/43003; legit10.0.0.5
ports43002/43004 cho old/new. TLS client OpenSSL với source port cố định,
cùng command ở mọi nhánh; khác workload baseline và suite SSH đọc file cũ.
Không so trực tiếp throughput với B1/120 hoặc nhập pilot vào N.

Tách hai supervisor tree/private service IP trước alert, cùng allocation cũ.
F+A chỉ migrate attacker; legit tree còn ở victim. F-noA migrate cả hai và
đổi toàn private path: positive control phải phát hiện legit sang honey.
Cùng topology/tree count/client/load ở A/noA và own controls; báo overhead.
D tắt: real/honey hash giống nhau không được dùng làm endpoint proof.

Old clients phải có receipt thành công trước khi phát tiếp traffic gây alert.
New clients chờ cut thật; own control dùng offset cut đo từ redirect tương ứng,
không dùng sleep cố định suy ra cut. Không có cut → new clients thiếu, fail.
Response ghi namespace inode hiện hành và PID, nonce/requestID/counter/size;
đối chiếu snapshot namespace/process tree, relay4tuples và backendPCAP.
Giữ pending/EOF/duplicate/wrong endpoint/state failures trong toàn ledger.

## Điều kiện đo

Giữ common/lockedCompose, images, WARNING30, IDS100/60s, cap3,6GHz,
CPU/RAM/IRQ/rootpartition/host/backgroundbudget/AC/Performance và guards.
Không tăng ngân sách để thêm legit traffic, không MSS/MTU/queue tuning.
Readback thật trước/sau mỗi lượt và campaign; source/hash/kernel/boot freeze.
Không coi endpoint checks là performance pass; giữ budget cũ theo role và
20s/window cố định; thiếu scale → N/A/fail. KS chỉ mô tả.

Preflight4: A/noA × redirect/control × N1; review raw rồi pilot8/N2 mới.
Redirect trước own control để có offset gate, ghi order confound; không gọi
N1/N2 là official hoặc bằng chứng H2/MQTT. P sau A, full sau chọn module và
khóa full/ablation protocol. Không retry tới pass hoặc đổi gate theo kết quả.

## Trạng thái triển khai

Preflight4 workflow succeeded19:43:32; 2048attempts=terminal và endpoint/state
từngrole đúng, noA divertedlegit nhạy. Globalrelaygate FAIL vì error104 trong
mọi log; performance A có legitold/new failures. **Chưa qua gate để chọn A
vào full; chưa mở pilot8.** Không bỏ gate hoặc coi error là harmless khi thiếu
identity/direction/phase. [Report/audit](../../results/trial/exp1_spe/a_isolation_preflight_kernel43_3600_20261113/AUDITED_REPORT.md),
[findings](../findings.md), [bước tiếp/khóa phiên](../operation/handover.md).
Sau reboot actual preflight đã PASS và campaign dùng guards cũ; receipt không
thay policy check của launch sau. Source đo/raw freeze, auditor chỉ sửa JSON
tuple/list normalization để replay, không sửa verdict trong snapshot.
