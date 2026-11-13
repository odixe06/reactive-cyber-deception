# Bàn giao — 2026-11-13T19:53:17+07:00

## Phiên đã khóa theo yêu cầu user

Không mở pilot/full mới. A preflight4 đã kết thúc; chỉ hoàn tất audit offline
và tài liệu trước đóng phiên. Không có job đo đang chạy; controller/IDS/lab
đã kiểm stopped/noOOM. Không tự resume từ notification cũ.

Task gốc: Full Exp1 mã hóa sau B1, pilot F→D→A→P rồi chọn module bằng chứng.
User đã chốt A theo **IP nguồn lab cố định**, kiểm cả old/new attacker/legit;
nhắc giữ cấu hình hoàn toàn như baseline/Exp1. [Quyết định](../decisions.md),
[suite A/protocol](../analysis/exp1-spe-a-isolation-20261113.md),
[rà full/module](../analysis/exp1-spe-full-review-20261113.md).
B1/120 giữ nguyên; suite ứng dụng riêng, không nhập trial vào N official.

## A preflight4 — workflow xong, gate chưa đạt

Job `rcd-exp1-spe-a-isolation-preflight4-20261113` succeeded19:43:32/exit0/marker.
State `/home/odixe/.codex/long-jobs/jobs/rcd-exp1-spe-a-isolation-preflight4-20261113/state.json`.
[Raw/report/audit](../../results/trial/exp1_spe/a_isolation_preflight_kernel43_3600_20261113/AUDITED_REPORT.md),
[log](../../results/trial/exp1_spe/a_isolation_preflight_kernel43_3600_20261113/pipeline.log).

4freshtrial/N1, A/noA×redirect/control, SSH-in-TLS bốnrole. 2048attempts=
terminal, missing/duplicate/corrupt/state/endpoint mismatch0 theo replay;
publicRST0/oneSYN mỗi role. A old/new attacker→honey, old/new legit→victim;
noA chuyển legit sang honey (old159/new41 postcut receipts). Từng role check
đạt nhưng global `relay_no_errors` FAIL ở cả4lượt: mỗi relay log có4connection
và4ConnectionResetError104. Chưa quy lỗi cho socket/direction/phase vì errorrow
không có identity; không mặc định harmless hoặc bỏ gate sau kết quả.

Performance A: attackerold/new qua budgets; legitold ΔRTT+4,3819ms vượt3;
legitnew ΔRTT−25,4260ms/ΔTh−16,8175%, trượt absoluteRTT/throughput. noA cũng
có failures; giữ đủ, không tune/window/budget/retry tới pass. A chưa chọn full.
N1/source-IP/SSHfixture không chứng minh accountidentity/H2/MQTT/fullbusinessstate.

Audit đầu vướng tuple/list ở JSONwireidentity; sửa **auditor** normalize JSON,
replay storedapplications4/4 khớp. Không sửa raw/source đo hoặc verdictfrozen.
Audit cuối1497checks/276artifactSHA/150sourceSHA/16roleledgers/2networkpairsPASS.
Chi tiết checksum/guard/numeric audit ở report; auditPASS chỉ xác nhận
bằng chứng/estimator, không biến functional/candidate failures thành PASS.

## Việc tiếp — thứ tự và completion criteria

1. Khi user yêu cầu tiếp, đọc report A/reviewaudit, decisions và suite A. Không
   mở pilot8 chỉ vì job succeeded; hiện preflight còn functional/performancefail.
2. Feedback loop offline trên frozen relaylog + PCAP + rolecompletion: xác nhận
   lỗi104 nằm socket nào, chiều nào, trước/sau completion/close. Có3 giả thuyết
   cần kiểm: clientTLS close; backendTLS close; relay half-close handling. Raw
   errorrow thiếuidentity có thể không đủ attribution; ghi giới hạn, không suy.
   Nếu cần sửa/instrument relay, giữ snapshot cũ; test peer thật tái hiện rồi
   protocol/root mới theo thay đổi prospective, không overwrite/retrytoPASS.
3. Performance: replay giữ fixed20s theo role/owncontrol; kiểm packetallocation,
   shared-link old/newfairness, TS-echo mixture và app completiontail. A/noA đều
   failures nên chưa quy riêng A; không đổi estimator/window/budget hồi tố.
4. Chỉ sau review quyết định thiết kế/gate hiện hành: fresh pilot A8/N2 bằng
   protocol đã khóa hoặc protocol mới nêu rõ thay đổi. Đủ positivecontrol noA,
   endpoint/backendproof, oldreceipt-before-alert/newSYN-after-cut, nonces/
   counters/PID/ledger, fullresourceguards. Không import preflight thành pilot.
5. P sau A: chưa implement CRIUpre-dump. Khóa cùng appgap/phase/overhead scope;
   không đồng nhất agentwall/dump+restore/completiongap với downtime thuần,
   không dùng P4VMExp2 làm bằng chứng PExp1.
6. Chọn module theo bằng chứng, khóa full/ablation N/cases/owncontrols rồi mới
   launch. F+O primary/H2 và D-H2 là ứng viên; D-SSH chưa qua absoluteRTT;
   MQTTwitness là metric, không deliverygain/honey substitution riêng F.
   Full so B1 khác campaign, không pairedcausalCI; ablation cần freshfullreference.

## Môi trường / validation / việc tay

Boot `b4af6dce-717d-4114-aefa-f69ec9af6a14`, kernel7.0.0-43-generic.
Đầu phiên Dockerinactive/cap4,5GHz/không còn runtime locks; user chạy setup5lệnh.
[Preparation](exp1-spe-a-20261113/preparation/receipt.json),
[launch readback/imagesPASS](exp1-spe-a-20261113/launch_preflight/receipt.json).
A giữ CPU2–7cap3,6GHz/rootexclusive/controllerCPU2-2GiB/lab4–7-6GiB/
IDS4–7-1GiB/parent9GiB-swap0/IRQ/backgroundbudget/AC-Performance/images/
WARNING30/rule100-60s. Không đổi governor/C-state/NTP/daemon hoặc job khác.
Host orchestration8–15; job qua systemd-inhibit. Không tăng resources cho A.

Full390testsPASS/6,09s sau yêu cầu GitHubsync; targetA12PASS trước đo;
gitdiffcheckPASS, rawreplayPASS sau helpernormalize. Frozen source đo giữ
nguyên; không rebuild images. [Session-close policyPASS](exp1-spe-a-20261113/session_close/receipt.json).

**Không còn việc tay ngay.** Sau reboot chạy setup5lệnh tại [runbook](../runbook.md),
kiểm actualpolicy/CPU-RAM-IRQ/partition/budget/images trước traffic mới. Không
restore snapshot boot cũ; không dùng Docker vượt quyềnroot. Policy cần sudo
thì báo user, không nới guard. User đã yêu cầu push GitHub sau khóa phiên;
source`c9a7d9301`/evidence`3cc6b532b`/docs`7021b8636` đã push, payloadHEAD=remote main verified.
[GitHub checkpoint/receipt](github-sync-20261113-evening/README.md) ghi scope;
chỉ archive và hai nestedMemGuardcheckout còn untracked có chủ đích, credentials/
ignoredraw không thêmGit. Checkpoint cuối chỉ version receipt/docs, không source đo/raw.

## Các stage trước — không chạy lại

Plaintext baseline280/full280/ablation840 và B1 mã hóa120 đã audit;
[kết quả](../results.md)/[registry](../../results/classification.json) là nguồn N.
F+O24 screening6/6; D-H2gate2/2; SSH12 functional6/6 nhưng Dcandidate0/2;
MQTT8 nhận đủ69600message/candidate4/4, B1/F đều đủ. Chi tiết ở
[findings](../findings.md), [suite chung](../analysis/exp1-spe-application-suite-20261113.md).
Tất cả pilottrial/N1–2, không official; Exp2–4 cũ không tự resume.
