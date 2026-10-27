# MQTT: phân rã IPI cùng packet, diagnostic riêng

## Căn cứ / phép kiểm trước chạy

Poll-after/timerslack giảm deadline lateness nhưng primaryKS chưa ổn định.
Chưa biết jitter phát sinh ở scheduler, Paho/socket hay đường truyền. Dùng raw45run
của5arms×3rep×(redirect+2controls), không tạo traffic mới hoặc đổi primaryKS.

Chỉ ghép ordinal sau kiểm đủ8700publish/8700fullsocketwrites1026B, cùng TCPseq,
stream khônggaps/reorder/retrans/RST, writes khôngoverlap. Fullcapturegate đòi
8700PUBLISH ởcảa1/front. Source review trước audit thấy stopcapture ngay khi
clientxong: có thể thiếuđuôi, nên báo full_capture_eligible riêng.

Diagnostic prefix chỉ dùng khi capturebắt đầu bằng đúngCONNECT/seq ởcảhai điểm,
mọipayload liên tục/đúng writeboundaries, seqPUBLISH commonprefix bằngnhau và
capturephủ đủ20swindow. Báo N/duration/tailcoverage, không gọi prefix làfull58s.
Prefix thiếuwindow/gap/reorder phải ineligible, không bù/gộp/sort để khớp. Đây là
quy tắc khóa trước thực thi audit, từ code producer; không chọn dựa trên p.

## Kỹ thuật phân tích ngoài bài

Với message i: deadline d, publish-call p, socket-write w, capturea1 a, front f.
Đặt Δ là chênh giữa message i+1 vài. Đồng nhất thức:

`Δf = Δd + Δ(p-d) + Δ(w-p) + (Δa-Δw) + (Δf-Δa)`.

Tách jitter lịch gửi, publish→write, write→a1 vàa1→front bằng **interval**;
không suy độ trễ tuyệt đối socket→wire từ clockperf/epoch không cóanchor.
Clockrate có thể lệch nhẹ, capturemicro có lượng tử hóa; ghi giới hạn, không
nhận thành thời gianhardware chính xác. TCPseq/len chứng minh mapping khi đủgate,
không dùng payload giả định chỉ vì số lượng gần nhau.

Capturedprefix và20s theo cùng offsetredirect ởmọirun, nhưng chỉPUBLISH đãghép; đây là
diagnostic khácrawbulk primary. KS500IPI trênpublish/write/a1/front để quy vị trí
khácbiệt, không lấy một hàngđạt thay official. Cov(component,totalerror) cộng
thành variance tổng, có thể âm; không coi SD lớn nhất là phần trăm nguyênnhân.

Đãaudit saucohortExp4; kếtquả vàgiớihạn ởdưới.

## Kết quả audit / bài học

45run đãaudit, **0/45eligible**, reason`Packetization differs from write boundaries`. [comparison](comparison.json) giữmọireason, [input manifest](input_manifest.json) ghiinputhash.105fulltestsđạt. Khôngtínhvariance/KS tầngkhi mappingchưađủbằngchứng, khôngloạirunrồichọnp.

8700fullsocketwrite1026B khôngchứngminh8700frame1026B: TCP cóthểsplit/coalesce khibyteschờcwnd/window dùNODELAYbật. Witnesspollafterslack/redirectr1:a1/front cùng8614frame1026B+23frame1448B+1frame248B+1frame1332B; CONNECT28B/PING2B riêng.34PUBLISH cópacketizationkhác ở.306–.467s,trướcprimaryoffset1.073s. Chỉvídụchẩnđoán, khôngsuytấtcả45run chỉkhácstartup. KhônglàTCPmấtdata/Paho viếtthiếu.

Kếtluận: ghéptheoordinalfullrun chưahợplệ; chưaquyriêngjitter choscheduler/kernel/path. Nếuresume, cầnbyte-offsetmapping fullorderedwrites kểCONNECT/PING, kiểmseqranges/coverage20s; giữcoalescedcases riêng. Khôngchạythêmnetwork/test mới trongphiênđóng.

Bước tiếp đã thực hiện ở [byte-offset audit](../mqtt_byte_offsets_20261027/README.md):
giữ negative finding ordinal này; dùng TCP byte ranges kể controlwrites để kiểm
prefix20s. Không đổi hoặc sửa kết quả ordinal0/45 thành45/45.
