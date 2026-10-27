# Sự cố vận hành

Theo yêu cầu user 2026-10-26: suspend, tắt máy và lỗi kết nối bên ngoài được
ghi riêng tại đây, không phân loại thành thất bại kỹ thuật của phương pháp.
Raw/log giữ nguyên; lô mất điều kiện đo không được dùng để kết luận hiệu quả.
Bug phần mềm xử lý sự cố vẫn ghi tại [bài học kỹ thuật](../lessons-learned.md).

## 2026-10-26 — gián đoạn host trong lô direct Linux boot

- Host suspend 14:05:52–15:15:37 UTC+7, journal xác nhận. Realtime−monotonic
  bước 4181.069 s; control r2 RTTmax 4,184,746 ms. Sau lô còn suspend
  15:45–15:53. Đây là gián đoạn vận hành, không phải lỗi NTP hay thuật toán.
- Ảnh hưởng: không dùng **toàn bộ cohort full ba cặp** cho kết luận paired hoặc
  promotion. Không chọn riêng treatment không bị gián đoạn. Boot-only năm cặp
  có điều kiện hợp lệ vẫn báo riêng.
- Bằng chứng: [conditions.json](../../results/trial/exp2/direct_kernel_20261026/full_session/conditions.json),
  [journal](../../results/trial/exp2/direct_kernel_20261026/suspend_evidence.log).
- Khắc phục vận hành: chạy lại cohort mới, khóa sleep bằng `systemd-inhibit`
  trong thời gian đo, kiểm preflight và monitor suốt lô. Không đổi clocksource/NTP.

## 2026-10-26 — lỗi DNS/kết nối khi theo dõi Kaggle

- Watcher gặp lỗi DNS khi host hoạt động lại. Cloud vẫn hoàn thành cả sáu job;
  sau kết nối phục hồi, kiểm status và pull thủ công đều exit0, import đủ ID.
- Lỗi mạng là vận hành. Bug watcher coi trạng thái chưa rõ là terminal và bỏ job
  dù pull thất bại là lỗi phần mềm riêng: đã sửa và có regression test.
- Bằng chứng: `watch.log`, `pull_status.json`, `coverage_audit.json` trong
  [Qwen full](../../results/trial/exp3/qwen3_full_20261026/README.md) và
  [constrained pilot](../../results/trial/exp3/constrained_json_20261026/README.md).

## 2026-10-27 01:52 UTC+7 — Docker bridge metadata stale

Dockerdaemon hoạt động nhưng networkrcd-ctrl trỏ bridge br-c7167f2ed7ed không còn trênhost;
compose không tạo endpoint được. Không có traffic/measurement bắt đầu. Networkkhông có
endpoint, tất cảcontainerproject ởCreated; rmcontainer/networkproject rồi compose tạo lại.
Loggiữ results/logs/operation/docker_bridge_20261027/. Đây là sự cố vận hành, không là
nguyênnhân kỹ thuật TLS. Không tác động network/containerdựán khác hoặc đổiNTP.

## 2026-10-27 — thiếu raw control local, đã khôi phục

Audit KS phát hiện17/18 PCAP control VM không còn local; metadata và controller
event vẫn đủ, khớp backup. Không phải lỗi chuyển phiên hoặc công thức KS.
Khôi phục chọn lọc từ private Release backup-2026-10-24, xác minh chunk/file SHA;
18/18 control PCAP khớp backup, không ghi đè file có sẵn. Chỉ tải7chunk cần thiết.
[Eligibility](../../results/trial/exp1_tls/ks_sampling_20261027/backup_eligibility.json),
[receipt](../../results/trial/exp1_tls/ks_sampling_20261027/restore_report.json).


## 2026-10-27 phiên08:28 — quyền sở hữu preflight

Mini broker/feeder chạy bằngroot trongcontainer đã tạo parent sessionfolder rootowned;
wrapperhost không mởcommand.log/conditions.json. Chưa chạy traffic thực nghiệm.
Chown đúngprojectfolder vềuid/gid1000 qua rcd-lab rồi launch lại thànhcông.
Log: results/logs/operation/pipeline_resume_20261027/preflight_owner_failure.log.
Đây là quyềnfile vận hành, không phải thất bại kỹ thuật singleloop hoặc KS.

## 2026-10-27T11:03:06+07:00 — user yêu cầu dừng ngay

Dừng queue/worker và Docker RCD giữa phase, giữ partial. Không coi là lỗi kỹ thuật.
[Receipt](../../results/logs/operation/pipeline_resume_20261027/immediate_stop.json);
trạng thái/việc còn lại tại [handover](handover.md).

## 2026-10-27 13:40 — kết nối Kaggle mặc định bị timeout

wwwHTTPS200, api mặc địnhconnecttimeout; curlIPv4apiHTTP404 nhanh và SDKquota/
introspection với AF_INET hoàn tất<1s. Chưa quy nguyên nhân sâu choISP/IPv6.
Fallback chỉtheoprocessKaggle, khôngsửaDNS/IPv6toànmáy hoặcpackage. Khônglỗi
thuậttoán/CLI, khôngđưa vào technicalfailures. [Quota bounded probe](../../results/logs/operation/session_resume_20261027_1329/kaggle_quota_ipv4.json).
