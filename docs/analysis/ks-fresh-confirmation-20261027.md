# Kiểm chứng KS trên cohort mới — thiết kế và kết quả

Theo yêu cầu user: kiểm chứng các nghi vấn về công thức, định nghĩa hai mẫu,
phụ thuộc của IPI và biến thiên giữa lượt. Chỉ thay cấu hình/thực thi/phép đo;
không thêm P1/P2/P3 hoặc đổi cơ chế chuyển phiên. Trạng thái sống ở
[handover](../operation/handover.md).

## Phân biệt câu hỏi cần trả lời

| Nghi vấn | Phép kiểm khóa trước | Điều phép kiểm chưa chứng minh |
|---|---|---|
| Công thức D sai? | So SciPy D với ECDF độc lập cho mọi cửa sổ mới | Khớp D không xác nhận tác giả dựng cùng hai mẫu |
| Exact/asymp gây sai lệch lớn? | Tính cả hai trên cùng samples, báo mọi đổi verdict | Không chọn method theo p gần Table2 |
| Pre/post hay control khác nhau? | Indexed250/499/500/1000, nearest-pre/post, fixed-pre/all-post, adjacent | Không xác nhận cách tác giả dùng khi paper chưa công bố |
| Tự tương quan làm p chuẩn chưa phù hợp? | ACF1/5/25/100; block permutation1/25/100 ở window0/giữa/cuối | ACF hoặc block sensitivity chưa xác định null thật; block cần stationarity/exchangeability |
| Biến thiên nền bị quy cho migration? | Hai fresh controls mỗi rep và cùng offset placebo | Cùng cấu hình không bảo đảm hai sample có cùng phân phối thực |
| Throughput lệch do lớp tính byte? | FQ52/53.64Mbit, giữ packetization/taps/estimator | Khớp ratio không xác nhận cấu hình tác giả hoặc throughput application goodput |

## Dữ liệu / giới hạn trước kết quả

- [H2 fresh calibration](../../results/trial/exp1_tls/h2_loadcalibration_20261027/README.md):
  18run, haiarm×3rep×(redirect+2controls),45s, Attacker+frontend.
- [MQTT byte-offset](../../results/trial/exp1_tls/mqtt_byte_offsets_20261027/README.md):
  tái phân tích45run đã có, không là45replicate mới. PUBLISH-completion IPI là
  diagnostic riêng; primary vẫn raw packet IPI.
- Bài báo ghi pSSH/H2/MQTT=.11/.14/.18 nhưng không đặc tả đủ cách tổng hợp p.
  P-value gần bảng không tự là tái lập đúng. Không đổi primary mọip>.10.
- Đối chiếu [audit cũ](ks-sampling-audit-20261027.md) và
  [định nghĩa từ PDF](../paper/measurement-clarifications.md). Native và WSL/VM
  không gộp thành cùng cohort; thiếu đủ501packet ghi N/A, không giảm N âm thầm.

## Kết quả

Đã hoàn tất18lượt H2 mới và4lượt kiểmrequestcap. Mọi dữ liệu giữtrial;
không thay primary hoặc official.109tests đạt3.23s.

## Kết luận định lượng của cohort18run

40.872 phép tính mới, D so ECDF độc lập sai số lớn nhất1.11e-16; exact-requested
và asymp đổi0verdict. Có30exactfallback(21ởN499,1ởN500,8ởN1000), ghiactual_method
ởtừngrow; không giả exact luôn thànhcông. Đây là lỗi/giớihạn tínhsố đượctheodõi,
không giải thích primary fail.

Bảng dưới chỉ Attacker/500IPI, gộp counts của haiarm nhưng báo N riêng trong raw;
không gộp chúng thành một cấu hình. Mọi test được giữ, thiếu mẫu ghi N/A.

| Định nghĩa hai mẫu | 52Mbit: lượt đạt | 53.64Mbit: lượt đạt | Window fail / tổng cả haiarm |
|---|---|---|---|
| Redirect so control, mọi block20s | 0/3 | 0/3 | 301/1044 |
| Repeat-control so control | 0/3 | 0/3 | 342/1044 |
| 500IPI ngay trước/sau alert, cùng flow redirect | 3/3 | 3/3 | 0/6 |
| 500IPI ngay trước/sau completion, cùng flow redirect | 3/3 | 3/3 | 0/6 |
| Fixedpre-alert500 so mọi blockpost20s, redirect | 0/3 | 0/3 | 277/1044 |
| Adjacentdisjoint500 trongpost20s, redirect | 0/3 | 0/3 | 35/519 |

Pre/postcompletion p52=.999740/.819151/.612624; p53.64=.998774/.770437/.960301.
Đây là kết quả theo thiết kế khóa trước, không tìm window đẹp saukhi xem p.
Một p của đoạn ngắn quanh event không tương đương kiểm mọi block trong20s: số
phép thử và khoảng thời gian quan sát khác nhau. **Có cách dựng mẫu đạtngưỡng,
nhưng chưa xác nhận đó là cách tác giả dùng hoặc toànflow bấtbiến.**

Cả250/499/500/1000 mỗi mẫu vẫn0/3 primary ởmỗi arm. Nên chưa có bằng chứng
chọn500tổng thay500/mẫu sẽ cứu kết quả. Bài không đủ thôngtin suyduynhất sampling.

## Phụ thuộc IPI và calibration p

ACFlag1 Attacker của18flow từ−.4821đến−.1677; không được gán mô hìnhAR1dương
của mô phỏng cũ cho dữ liệu này. Phụ thuộc cóthật theo mô tả ACF, chưa xácđịnh
null model hoặc chứngminh toànseries stationarity.

72window khóa index0/giữa/cuối gồm cảAttacker/frontend vàredirect/repeatpairs:

| Phươngpháp p trên cùng D | Window p≤.10 /72 | Đổi verdict so standard |
|---|---|---|
| StandardKS exact-requested | 22/72 | — |
| Permutationblock1 | 34/72 | 12 |
| Permutationblock25 | 40/72 | 18 |
| Permutationblock100 | 33/72 | 11 |

Block1/25 dùng999MonteCarlo+1correction; block100 duyệt đủ252assignments.
Ties và phụ thuộc ảnh hưởng calibration; block cũng cần exchangeability/stationarity
và có tradeoffpower. Không chọn block để tăngp; các cách này không tạo cải thiện
nhấtquán và không thayprimary.72window không là72replicate.

## Throughput và lỗi chức năng cần tách

53.64Mbit cho TCPpayload xấp xỉ51.30Mbit/s, phù hợp ratio frame1514/payload1448
đã dự báo; đây là hiệu chuẩn workload/lớpđo, chưa là cải tiến thuậttoán hoặc
cấu hình paper đãxácnhận. Table2pre51.3/post50.4, không đòi bảnrebuild phải giảm
throughput để khớp từngô. Không đổi estimator để làm đẹp điểm.

Phát hiện RST cả9/9flow53.64, gồmcontrol khôngmigration, từ~42s; ngoài cửa sổ
primary20s. StrictnoRST/sessiongate vẫngiữfail, không bỏRSTcuốiflow hoặc gọi
exit0làsessionpass. Nginx1.18 córequestbudgetHTTP2mặcđịnh1000, kháckeepalive_requests
đangđặt; kiểm riêng ở [request-cap trial](../../results/trial/exp1_tls/h2_request_cap_20261027/README.md).
Đối chứng4control chỉđổi directive: cap1000 hoàn thành993–995request/RST1/2;
cap100000 hoàn thành1007–1008/RST0/2. Hỗ trợ giả thuyếtrequestbudget góp đóng
phiên sớm; chưa fullredirectvalidation hoặc parseTLS/GOAWAY. Không tự bỏRST
khỏi primary dù xảy ra ngoài20sKS.

[Toàn bộ D/p/actualmethod](../../results/trial/exp1_tls/h2_loadcalibration_20261027/ks_tests.csv),
[groupN/pass/fail](../../results/trial/exp1_tls/h2_loadcalibration_20261027/ks_groups.csv),
[ACF](../../results/trial/exp1_tls/h2_loadcalibration_20261027/dependence.json),
[permutation](../../results/trial/exp1_tls/h2_loadcalibration_20261027/permutation.json).

## Kết luận trả lời nghi vấn

Chưa thấy lỗi công thức D hoặc chênh exact/asymp giải thích thất bại. Có bằng
chứng mạnh rằng **định nghĩa hai mẫu, thời gian quan sát và số cửa sổ** đổi kết
luận đạt/trượt trên cùng dữ liệu. Nearestpre/post đạt ngưỡng bài nhưng p không
phải chỉ số cần ép gần .14; chưa biết cách tác giả tổng hợp nên không chọn làm
official. Ngay control-repeat cũng trượt, không quy mọi khác biệt cho redirection.

Giữ nguyên primary để so hồi quy; công bố song song pre/post/placebo cùng D/N và
tất cả cửa sổ. Muốn biết chính xác phép tính Table2 cần đặc tả hoặc benchmarkcode
của tác giả. Không có phép thử nội bộ nào chứng minh duy nhất cách tác giả dùng.

Tăng rate khắc phục absolute TCPpayload throughput nhưng chưa giải quyết KS và
đã làm lộ requestbudget ứng dụng. Sửa directive là phương án cấu hình có bằng
chứng control-only; bước fullmatchedredirect vớicapcao vẫn chưa chạy, không gọi
đã tái lập toàn bộ chỉ tiêu bài. Các kỹ thuật ngoài bài và mọi giới hạn ở trial.
