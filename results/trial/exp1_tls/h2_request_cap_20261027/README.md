# Nginx1.18 H2 request cap — control-only mechanism check

Thiết kế khóa trước chạy: H2calibration53.64 phát hiệnRST cả9/9redirect/controls
ở~42s, không xuất hiện trong primary20s; control52 khôngthấyRST. Nginx1.18.0
runtime, configchỉkeepalive_requests100000. Officialdocs: phiên bản này dùng
http2_max_requests riêng, mặc định1000; chỉ từ1.19.7 mới thay bởikeepalive_requests.
[Primaryreference](https://nginx.org/en/docs/http/ngx_http_v2_module.html#http2_max_requests).

Giả thuyết: vượtrequest budget do throughput tăng gây đóng phiên, không doCRIU.
4control-only45s: cap1000vs100000×2rep, đảo thứtựrep2. Cùngsource53.64/FQ/GSO1,
1conn16streams/response256KiB/netem150ms/relay/IDS, react=false, khôngmigration.
Chỉ thêmdirectivehttp2_max_requests theoenvprocess, mặcđịnhcũgiữnguyên. Đây là
cấu hìnhứngdụng ngoài paper, không thêm/đổi pipeline. Không gọi control-only
làfullstealth hoặc dùng nó thay18run đãđo. Không điều chỉnhrate/metric theo p.

Khóametrics: runtimeconfig/nginxversion, requestcompleted/started/success/error,
clientexit,RST/FIN/cport/SYN/duration vàtimeRST, source/arrivalPCAPcapturecounts.
Chọncáchgiảithíchsaudữliệu: nếuhighcap vẫnRST hoặcrequestcountkhôngphùhợp thì
không xácnhậnrequestcaplànguyênnhân. Giữmọifail/clock/resource/sourcehash.

## Trạng thái

Đã hoàn tất4control. ClockOK/0jump, hostCPU9.04%; clientexit0 cả4, cấu hình
nginx thực có đúng directive từng nhánh. Giữ trial, không chọn official.

## Kết quả từng lượt

| Cap | Rep | Request done/succeeded | Started | RST quan sát | Thời lượng flow s |
|---|---|---|---|---|---|
| 1000 | 1 | 995 | 1011 | 0 | 42.104996 |
| 1000 | 2 | 993 | 1009 | 339 | 42.427508 |
| 100000 | 1 | 1007 | 1023 | 0 | 42.838667 |
| 100000 | 2 | 1008 | 1024 | 0 | 42.841073 |

Mọi failed/errored/timeout từ client bằng0; started−done là phần chưa hoàn tất
ở cuối test, không tự diễn giải0failed thành không mất/không bỏ request. Flow ở đây
là connection dài nhất analyzer chọn; SYN/cport của nó không chứng minh không
có bất kỳ connection phụ nào trong toànPCAP.

## Kết luận / bài học

Tăng cap cho phép hoàn thành>1000request và kéo dài flow tới~42.84s, không thấy
RST ở2/2control; cap1000 hoàn thành993–995, RST1/2. Kết quả hỗ trợ requestbudget
góp vào đóng phiên sớm ở tốc độ mới; không chứng minh cap thấp luôn phátRST hoặc
cap cao an toàn trong mọi tải. Chưa có parserTLS/GOAWAY để khẳngđịnh từng RST.

Dùng directive phù hợp version cài thật; keepalive_requests100000 không thay
http2_max_requests trongNginx1.18. Benchmark tăngrate có thể chạm giới hạn số
request dù thời lượng không đổi. Kiểm requestbudget/connectionlifetime trước
quy lỗi cho CRIU. Thay cấu hìnhserver là kỹ thuật ngoài bài, giữdefault cũ và
env theo process. Chưa fullmatchedredirect cohort vớicapcao; không dùng4control
này để công nhận stealth/KS hoặc promote cấu hình53.64.

[rounds](rounds.csv), [comparison](comparison.json), [rawmanifest](raw_manifest.json);
source/config/log từngrun ở nhánh1000/100000. StrictnoRST18cohort cũ không sửa.
