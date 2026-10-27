# Bàn giao sau kiểm chứng KS — 2026-10-27T18:58:37+07:00

Đã hoàn tất các kiểm tra theo yêu cầu tiếp trial giữ pipeline. Không còn worker
mạng/analyzer/VM/capture của phiên; Docker daemon vẫn bật, container đo đã dừng.
Không có Kagglejob mới hoặc thao tác Mobihet. Chưa cần user làm tay.

## Phạm vi / kết quả đã kiểm

Chỉ delta cấu hình/thực thi/phép đo; relay/privateCRIU là thay đổi kế thừa ngoài
paper đã ghi riêng. P1/P2/P3 chưa triển khai/test, vẫn chỉ đề xuất/kế hoạch.

- [MQTT byte-offset](../../results/trial/exp1_tls/mqtt_byte_offsets_20261027/README.md):
  45/45run cũ đủcoverage20s, ghép seq/byte ranges kể controlwrites, giữ split/
  coalesce. Không là45run mới; không thay primary rawpacketIPI bằng completionIPI.
- [H2 calibration/freshKS](../../results/trial/exp1_tls/h2_loadcalibration_20261027/README.md):
  18run hoàn tất/clockOK/0jump/hostCPU8.39%. TCPpayload49.73→51.30Mbit/s nhưng
  indexedKS0/6; repeatcontrol0/6. Nearestpre/post500 quanh event6/6redirect đạt,
  fixedpre-allpost/adjacent0/6. Cần phân biệt samples/horizon/testcounts, chưa
  xác nhận được cách tác giả tính.40872DkhớpECDF≤1.11e-16; exact/asymp0flip,
  30numericalfallback ghiactual_method. ACF thực lag1 âm, blockperm chưa cứuKS.
- [Nginxrequestcap](../../results/trial/exp1_tls/h2_request_cap_20261027/README.md):
  sauRST cả9/9flowcalib ở~42s, kiểm4control-only/cap1000vs100000/đảoorder,
  clockOK/0jump/hostCPU9.04%. Capcao hoàn thành1007–1008request/RST0/2;
  capthấp993–995/RST1/2. Hỗ trợrequestbudget góp đóng phiên sớm, chưa fullhandover.
- 109testsPASS3.23s: [log](../../results/logs/operation/resume_unchanged_20261027_1757/tests_final.log).
  Tổng22networkrun mới;45MQTT chỉauditlại, không cộng thành67replicate mới.

[Báo cáo trả lời nghi vấn](../analysis/ks-fresh-confirmation-20261027.md) là đầu mối
D/p/N/taps/sampling/ACF/permutation và các giới hạn. Findings, lessons, deviations,
runbook/results-trial/fidelity đã cập nhật. **Không chọn official mới hoặc đổi primary.**

## Notion / artifact

Đã thêm3trial vào nhóm giữ pipeline; hiện66giữ+20thaypipeline+3proposal,
cùngroot/2groups=92page. **92/92readback đạt**, fileblocks/title/childcounts đúng;
rootcount vàlinkMQTTordinal→byteoffset đã cập nhật. [Publication](notion-publication-20261027/README.md)
chứa ID/URL/bundleSHA vàverification. ZIPgọn có full40.872windowCSV, source/config/
results/logs/rawindex; không upload rawPCAP/VM. References/PDF trước giữnguyên.

Initial89verification được giữ riêng; privacy3ZIP mới khôngkhớpsecret đãbiết.
Không tạo page mới khiresume: đọcmanifest rồi fetch/update theo ID.

## Git / source / raw

Git đầu phiêncbd32c2; source549221f/requestcap4c147f0/evidencefdc7f45 đã push\nprivate, xác minh remote khớp. Commit docs tiếp theo xem gitlog;\n[receipt kiểm tra](session-checks-20261027-1757.json) giữ kết quả và mốc source.
CONTEXT/AGENTS/CLAUDE,skills,.env/credentials vẫn localignored; khôngforceadd.
RawPCAP mới localignored, **chưaReleasebackup mới**; giữmọipartial/log/snapshot.
H2snapshot lúc đo được kiểmSHA: analyzer sauđó chỉ thêmwarninglogging, bảnpreregistered
riêng. Nginxoption được thêm sau18run trong trialkhác, không sửa sourcefreeze cũ.
Không rerun frozenroot chỉ vì currentcode đãđổi; runner từ chối existing/partial.

## Nếu tiếp thử nghiệm

1. Đọc báo cáoKS, lessons và source/runtime metadata trước. KiểmDocker/process
   thật; không tự mở queue cũ hoặc chạy lại cohort đã xong.
2. Nếu kiểm tiếp configcapcao, cần fullmatchedredirect/control mới với samecap/rate,
   ít nhất3rep, giữnoRST/session/throughput/KS vàmọifail;4control không thayfull.
3. Sampledefinition của tác giả vẫnthiếu. Giữprimary regression; báo song song
   pre/post/placebo/D/N theo thiết kế, không chọn p gầnTable2 hoặc mộtwindowđẹp.
   Blockpermutation vẫn cần giả định, ACF không chứng minh nullmodel.
4. Campaign100 chưa tự mở. Không triển khai P1/P2/P3 ngoài yêu cầu hiện tại.
   Không Pi thật; các hạn chế phần cứng/model/corpus lịch sử giữnguyên.
