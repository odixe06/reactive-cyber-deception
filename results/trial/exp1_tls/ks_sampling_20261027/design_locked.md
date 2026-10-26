# KS: audit điểm đo, hai mẫu, kích thước và p-value

User2026-10-27 yêu cầu kiểm nghiệm giả thuyết cách lấy mẫu rebuild khác bài;
không mặc định KS formula sai hoặc chọn cách cho p cao nhất. Thiết kế này ghi
**trước audit mới**. Official và primary hiện hành không thay.

## Bài công bố và phần chưa biết

PDF §4.2.3: đo RTT/Th/retrans phía Attacker; KS trên inter-packet intervals,
every500IPI, hai mẫu, Table2 p.11/.14/.18. Không chỉ rõ riêng tapIPI, hai tập nào,
500 mỗi mẫu hay tổng, chiều gói/ACK, overlap, library/method hoặc cách aggregation.
Không công bốD. [Đối chiếu nguồn](../../../../docs/paper/measurement-clarifications.md).
Tree tác giả kiểm2026-10-27 lưu author_tree.json, chỉ có bộ TCPmigration/README,
không có file benchmarkKS/TLS trong tree. Không thể tự khẳng định biết implementation.

## Rebuild hiện hành

Attacker a1.pcap, longestTCPflow; bulkdirection(c2sSSH/MQTT,s2cH2), gồm cả pureACK
trong chiều đó. Redirect so control cùng offsetr=handover_done−firstpacket,
window[r,r+20s]. Mỗi sample500IPI, block rời bước500; mọi p>.10. Không phải so
trước/sau trong cùng flow. IPI trừ integer timestamp ticks trước đổi seconds.
SciPy1.17.1,ks_2samp defaulttwo-sided/methodauto/axis0/nan_policypropagate/keepdimsFalse.
Source installed: auto chọn exact nếu max(n1,n2)<=10000; khi exact thất bại có
fallbackasymp. Đánh dấu method/numericalwarnings, không gọi p cóties làexactnull
thực nghiệm. Công thức D=sup_x|F_n(x)−G_m(x)|; kiểm độc lập bằng ECDF/searchsorted.

## Dữ liệu khóa

H2 bốn arm ngày27/10, mỗi arm1redirect+2controls (12runs). MQTTbaseline/NODELAY
mỗi arm3redirect+6controls (18runs). Tổng30runs, không sinh traffic mới.
So cả primary redirect/control và repeatcontrol/placebo. Đọc PCAP raw bất biến,
lưu hash/source/library metadata. Không lọc outlier/retrans/window thất bại.

## Các biến thể sẽ báo đầy đủ

1. **Điểm đo:** Attacker chính; frontend công khai và server-side(h1+h2) chỉ
   sensitivity. Ghép server theo wallclock sau transfer; đây không là một tap
   vật lý Victim liên tục. Báo victim-only/honey-only thiếu coverage, không tạo
   giả hậu kỳ khi Victim đã dừng. Cùng window tuyệt đối anchored từ Attacker.
2. **Selector:** c2s/s2c/all hai chiều; mỗi selector có bản allTCP và payload-only.
   Không coi hai chiều/payload-only đều là tác giả đã dùng; báo packetcount/ACK.
3. **Hai mẫu:** redirect/control alignedpostwindow; control/control cùngoffset;
   nearestNIPI trước/sau event cùngflow; adjacentpostblocks(trượt hoặc rời);
   full20s(globalKS) và10draws500IPI chọn đều khônghoànlại/fixedseed20261027.
   Random/global là diagnostic, không gọi strict every500 như primary.
4. **Kích thước:**250 mỗi mẫu(500tổng),499 mỗi mẫu(500packet),500 mỗi mẫu(500IPI),
   1000 mỗi mẫu(sensitivity ngoài bài). ThiếuN+1packet trước/sau thì báo thiếu;
   khôngpad/dùng0/bù từflowkhác/âm thầm loại toànrun khỏi bảng.
5. **P và aggregation:** auto/exact/asymptotic; Dmanual vs SciPy. Báo từngwindow,
   Ntest,pmin/pmedian/pmean/failfraction và allpass riêng. Không thay allpass bằng
   median/mean để tự promote. Sốtest thayđổi là confound phải nêu.
6. **Giả định null:** với primary500 chọn windowIDs0/middle/last định trước;
   tie-aware permutation999 lần/seedcốđịnh, blocksize1/5/25/100 để kiểm độnhạy
   vớitính phụthuộc. Blockexchangeability/stationarity cũng là giảđịnh, không
   coi blockp mặc định đúng. Dkhôngđổi. Thêm IIDUniformnullsimulation2000pairs
   n500 để kiểm empiricalfalsepositive; không áp xácsuấtIID lên PCAPthực.

## Tiêu chí kết luận

- Dmanual khác SciPy: bug implementation, cần repro/regression và sửa cóversion.
- Chỉ sampling/point/aggregation đổi kết luận: khác định nghĩa, chưa chứng minh
  formula sai hoặc biết tác giả dùng cách nào. Kiểm controls/placebo và đủmẫu.
- Cách bám bài nhất phải được chọn từ text/phạmvi quan sát/khả năng hìnhthànhmẫu,
  không từp cao. Những chi tiết bài bỏ ngỏ giữ nhãnchưa biết; khôngpromoteaudit.
- Báo effectD và coverage cùngp; không đồng nhất failKS với migrationbịpháthiện
  khi controls cũngfail. Báo bài học và hướng test kế tiếp dựa kết quả.

## Trạng thái

Đã khóa kế hoạch, audit script đang triển khai. H2headroom/nanocapture deferred
để ưu tiên yêu cầu sampling. Không cóheadroomnetworkrun; prototypehelperchưađủ
flags đã bỏ, không để script chưa chạy được thành phương án đã hoàn tất.

## Follow-up sau matrix, khai báo trước khi tính tiếp

Matrix65,458test đã chạy. GSO1nearest500 trước/saucompletion đạtD.040/p.819,
nhưng primary crossrunfail96/171. Không dùng riêng cửa sổ đầu để chọn phươngpháp.
Sẽ kiểm quanh **alert**, quanh**completion**, pre-alert/post-completion(ghi rõ
transition bị tách khỏi hai state), và fixedprebaseline so **mọi** postblock20s.
Control dùng actualalert+thời giantransfer tươngứng làmplacebo, không nói cómigrate.
Báo sốinterval chạmtransition/maxIPI để khôngchegap bằngtáchstate.

Sẽ mở cohortofficialVM riêng nếu đủraw: hiện18redirect(3proto×6), chỉctrlh2_r1
cóPCAP. Khônggộp WSL/native/proxy; backupmetadatađangkiểm, khôngtựnhận17ctrl
chưa khôi phục là đầyđủ. NullsimAR1/ties đãthêmvàcodesha lưu; môphỏng không khẳng
định PCAP có cùngrho. ExactKSfinite500p-valuecógrid rời, kiểmcriticalD trước
đánhgiá empiricalfalsepositive so nominalalpha.
