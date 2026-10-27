# MQTT byte-offset attribution — thiết kế trước audit

Nhóm giữ pipeline: chỉ phân tích raw 45 lượt của 5 arm trước; không sinh traffic,
không sửa producer, relay, CRIU, IDS hoặc primary KS. Ordinal audit cũ 0/45 đủ điều
kiện vì TCP split/coalesce; không chạy lại cách ghép ordinal.

## Kỹ thuật bổ sung ngoài bài / gate khóa trước tính

Ghép trace socket-write theo byte-offset TCP, tính cả CONNECT/PING/DISCONNECT.
Yêu cầu full writes không overlap, 8700 PUBLISH1026B, publish/return/done đủ và
write hoàn tất trước publish kế tiếp. Anchor TCP SYN→first payload sequence;
seq modulo2^32 liên tục, không reset/gap/retrans/reorder, captured byte prefix
không vượt bytes đã trace. Không cần mỗi write là một frame.

Với mỗi PUBLISH, timestamp capture là frame chứa byte cuối của message. Message
split dùng frame cuối; message coalesced có thể chung timestamp. Đây là thời điểm
quan sát đủ byte ở tap, không phải broker ACK/consume hay raw packet IPI. Ghi số
split/coalesced/ties; không bỏ chúng hoặc đổi primary packet-KS.

Cửa sổ20s bắt đầu cùng offset handover completion của redirect tính từ first
packet từng run, như primary; control/repeat cùng offset. Chỉ phân rã khi cảhai
tap phủ cửa sổ và >=500 interval PUBLISH. Báo full-PUBLISH coverage và prefix
coverage riêng; missing tail không tự thành loss hoặc pass. Mọi ineligible giữ lý do.

Phân rã Δfront = Δdeadline + Δ(publish−deadline) + Δ(write-end−publish)
+ (Δa1−Δwrite-end) + (Δfront−Δa1). Các clock chỉ so interval, không giả anchor tuyệt
đối monotonic/epoch. Closure kiểm exact integer ns. Micro timestamp có lượng tử
và clockrate có thể lệch. Covariance cộng đúng variance tổng, có thể âm; không
coi SD hay covariance là phần trăm nguyên nhân nhân quả.

Báo mọi cửa sổ500 của publish/write-end/a1/front, D/p exact-auto hai phía,
redirect/control và repeat/control. Diagnostic PUBLISH-completion không là thay
định nghĩa raw IPI của bài. Input SHA/source snapshot lưu riêng, không sửa lô cũ.

## Trạng thái

Audit đã hoàn tất **45/45 lượt đủ gate cửa sổ20s**, từ cùng45lượt cũ; không phải
45lượt mạng mới. Capture cuối flow có thể thiếu tail nên full58s được báo riêng
trong comparison.json; không diễn giải prefix hợp lệ thành full-capture đạt.

Số window diagnostic trượt p≤.10 / tổng15 qua3rep mỗi arm:

| Arm | Redirect/control publish-call | Write-end | a1 completion | Front completion | Repeat/control front |
|---|---|---|---|---|---|
| threaded | 4/15 | 9/15 | 9/15 | 10/15 | 7/15 |
| single-loop | 7/15 | 8/15 | 6/15 | 7/15 | 6/15 |
| deadline control | 2/15 | 3/15 | 3/15 | 3/15 | 7/15 |
| poll-after | 4/15 | 4/15 | 4/15 | 4/15 | 3/15 |
| poll-after + slack | 4/15 | 5/15 | 5/15 | 5/15 | 8/15 |

[Toàn bộ D/p](window_tests.csv), [coverage/components từng run](comparison.json),
[input SHA](input_manifest.json). Không dùng bảng PUBLISH-completion thay raw packet
KS. Count các window phụ thuộc không là số replicate; N mạng mỗi arm vẫn3.

## Bài học / nguyên nhân có bằng chứng

- Ordinal audit thất bại do giả định1write=1frame. Byte-offset kiểm cảcontrolbytes
  giải quyết mapping mà không sửa raw hoặc loại split/coalesced cases.
- Có khác biệt phân phối ngay ở publish-call và giữa repeat-controls; chưa thể
  quy toàn bộ KS fail cho relay, CRIU hoặc đoạn mạng. Chưa xác định riêng nguyên
  nhân biến thiên scheduler; không suy từ covariance thành causal percentage.
- Một loop hoặc timerslack giảm một độ trễ không bảo đảm phân phối giữa lượt giống
  nhau. Front failcount thay đổi cảtăng/giảm so publish nên không có tầng duy nhất
  giải thích mọi arm. Các cặp covariances có thể bù nhau hoặc âm.
- Chỉ timestamps của frame chứa byte cuối, không broker consumption/ACK. Seq/length
  và orderedwrite trace chứng minh byte-range join theo giả định nguồn; PCAP snaplen96
  không cung cấp payload hash toànmessage. Không claim application byte-content audit.
- Kết quả giúp chẩn đoán, **không sửa được primary KS hoặc đủ điều kiện official**.

