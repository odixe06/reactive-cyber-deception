"""Export sensitivity matrices and the five-question evidence report; no metric changes."""
import csv
import gzip
import hashlib
import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from scripts.audit_ks_sampling_20261027 import OUT


def method_differences(native, official):
    primary_ids={r["group_id"] for r in native if r["point"]=="attacker"
                 and r["selector"]==r["bulk_selector"] and r["scheme"]=="indexed" and r["n"]==500}
    with gzip.open(OUT/"window_tests.csv.gz","rt") as fh:
        windows=[r for r in csv.DictReader(fh) if int(r["group_id"]) in primary_ids]
    result={"exact_asymp_primary":{"windows":len(windows),
            "flipped":sum((float(r["p_exact"])>.1)!=(float(r["p_asymp"])>.1) for r in windows)},
            "legacy_epoch_effect":[]}
    with gzip.open(OUT/"official_window_tests.csv.gz","rt") as fh:
        by_group={}
        for r in csv.DictReader(fh):by_group.setdefault(int(r["group_id"]),[]).append(r)
    for row in official:
        if row["scheme"]!="legacy_epoch_subtraction":continue
        current=next(r for r in official if r["arm"]==row["arm"] and r["rep"]==row["rep"]
                     and r["scheme"]=="indexed" and r["kind"]==row["kind"]
                     and r["selector"]==row["selector"] and r["n"]==500)
        a,b=by_group[current["group_id"]],by_group[row["group_id"]]
        assert len(a)==len(b)
        result["legacy_epoch_effect"].append({"arm":row["arm"],"rep":row["rep"],"windows":len(a),
            "decision_changed_indices":[int(x["window"]) for x,y in zip(a,b)
                if (float(x["p_auto"])>.1)!=(float(y["p_auto"])>.1)],
            "max_D_change":max(abs(float(x["D"])-float(y["D"])) for x,y in zip(a,b))})
    (OUT/"method_decision_differences.json").write_text(json.dumps(result,indent=2))
    return result


def main():
    native=json.loads((OUT/"groups.json").read_text())
    official=json.loads((OUT/"official_groups.json").read_text())
    event=json.loads((OUT/"event_groups.json").read_text())
    align=json.loads((OUT/"time_alignment.json").read_text())["rows"]
    validation=json.loads((OUT/"validation.json").read_text())
    old_validation=json.loads((OUT/"official_validation.json").read_text())
    methods=json.loads((OUT/"p_methods.json").read_text())
    null=json.loads((OUT/"null_simulation.json").read_text())
    permutation=json.loads((OUT/"permutation.json").read_text())["rows"]
    differences=method_differences(native,official)
    time_order=json.loads((OUT/"time_order.json").read_text())
    allgroups=[{**r,"cohort":"native_proxy"} for r in native]+official
    primary=[r for r in allgroups if r["point"]=="attacker" and r["selector"]==r["bulk_selector"]
             and r["scheme"]=="indexed" and r["n"]==500 and r["kind"]=="redirect_control"]
    fields=sorted({k for r in primary for k in r})
    with (OUT/"primary_summary.csv").open("w",newline="") as fh:
        w=csv.DictWriter(fh,fieldnames=fields);w.writeheader();w.writerows(primary)
    arms=["packet_baseline","single_segment","packet_return","single_segment_return",
          "mqtt_nagle_control","mqtt_nodelay","official_vm_ssh","official_vm_h2","official_vm_mqtt"]
    columns=["index250","index499","index500","index1000","pre/post@alert","pre/post@done","fixedpre/allpost","time-aligned500"]
    matrices=[]
    for negative in [False,True]:
        matrix=np.full((len(arms),len(columns)),np.nan);cells=[]
        for i,arm in enumerate(arms):
            row=[]
            for j,col in enumerate(columns):
                kind="repeat_control" if negative else "redirect_control"
                if col.startswith("index"):
                    n=int(col[5:]);items=[r for r in allgroups if r["arm"]==arm and r["point"]=="attacker"
                        and r["selector"]==r["bulk_selector"] and r["scheme"]=="indexed" and r["n"]==n and r["kind"]==kind]
                elif col=="time-aligned500":
                    if arm.startswith("official"):
                        items=[r for r in official if r["arm"]==arm and r["selector"]==r["bulk_selector"]
                               and r["scheme"]=="time_aligned_500" and r["kind"]==kind]
                    else:
                        items=[{**r["time_aligned_500"],"all_p_gt_0_10":r["time_aligned_500"]["p_min"]>.1 if r["time_aligned_500"]["tests"] else None}
                               for r in align if r["arm"]==arm and r["kind"]==kind]
                else:
                    scheme={"pre/post@alert":"around_alert","pre/post@done":"around_done","fixedpre/allpost":"fixed_pre_alert_all_post"}[col]
                    items=[r for r in event if r["arm"]==arm and r["selector"]==r["bulk_selector"] and r["n"]==500
                           and r["scheme"]==scheme and r["phase"]==("control" if negative else "redirect")]
                valid=[r for r in items if r["tests"]];passed=sum(r["all_p_gt_0_10"] is True for r in valid)
                cell={"arm":arm,"negative_control":negative,"method":col,"passed_sets":passed,
                      "assessable_sets":len(valid),"planned_sets":len(items),"windows":sum(r["tests"] for r in valid),
                      "failed_windows":sum(r["failed"] for r in valid)}
                row.append(cell)
                if valid:matrix[i,j]=passed/len(valid)
            cells.append(row)
        matrices.append((matrix,cells))
    export=[r for _,cells in matrices for row in cells for r in row]
    with (OUT/"sensitivity_matrix.csv").open("w",newline="") as fh:
        w=csv.DictWriter(fh,fieldnames=list(export[0]));w.writeheader();w.writerows(export)
    fig,axes=plt.subplots(1,2,figsize=(17,7),layout="constrained")
    cmap=plt.get_cmap("RdYlBu").copy();cmap.set_bad("#dddddd")
    for ax,(matrix,cells),title in zip(axes,matrices,["Redirect test sets","Repeat/control placebo test sets"]):
        im=ax.imshow(matrix,vmin=0,vmax=1,cmap=cmap,aspect="auto")
        ax.set_xticks(range(len(columns)),columns,rotation=45,ha="right",fontsize=9)
        ax.set_yticks(range(len(arms)),arms,fontsize=9);ax.set_title(title)
        for i,row in enumerate(cells):
            for j,c in enumerate(row):
                ax.text(j,i,f'{c["passed_sets"]}/{c["assessable_sets"]}' if c["assessable_sets"] else "N/A",ha="center",va="center",fontsize=9)
    fig.colorbar(im,ax=axes,shrink=.7,label="Fraction of assessable sets with every p > 0.10")
    fig.suptitle("Sampling sensitivity, not an algorithm ranking; cells = passed / assessable sets\nDifferent window counts; missing samples are N/A. WSL VM and native proxy stay separate.",fontsize=11)
    fig.savefig(OUT/"sampling_sensitivity.png",dpi=170);fig.savefig(OUT/"sampling_sensitivity.svg");plt.close(fig)

    table=["| Cohort/arm | 250/sample | 499/sample | 500/sample | 1000/sample |","|---|---|---|---|---|"]
    for arm in arms:
        values=[]
        for n in [250,499,500,1000]:
            x=[r for r in allgroups if r["arm"]==arm and r["point"]=="attacker" and r["selector"]==r["bulk_selector"]
               and r["scheme"]=="indexed" and r["n"]==n and r["kind"]=="redirect_control"]
            valid=[r for r in x if r["tests"]]
            values.append(f'{sum(r["all_p_gt_0_10"] is True for r in valid)}/{len(valid)}; {sum(r["failed"] for r in valid)}/{sum(r["tests"] for r in valid)} fail')
        table.append("| "+arm+" | "+" | ".join(values)+" |")
    permutation_table=[]
    for block in [1,5,25,100]:
        vals=[next(p for p in r["permutations"] if p["block"]==block) for r in permutation]
        permutation_table.append(f'| {block} | {sum(v["p"]<=.1 for v in vals)}/{len(vals)} | {sum((v["p"]>.1)!=(r["p_auto"]>.1) for v,r in zip(vals,permutation))} |')
    null_table=[f'| {r["AR1_rho"] if r["AR1_rho"] is not None else "IID 10 values/ties"} | {100*r["empirical_false_positive"]:.2f}% | [{100*r["ci95"][0]:.2f}, {100*r["ci95"][1]:.2f}]% |' for r in null["rows"]]
    flipped=sum(len(r["decision_changed_indices"]) for r in differences["legacy_epoch_effect"])
    total=sum(r["windows"] for r in differences["legacy_epoch_effect"])
    source=next(r for r in native if r["arm"]=="single_segment" and r["point"]=="attacker" and r["selector"]==r["bulk_selector"] and r["scheme"]=="indexed" and r["n"]==500 and r["kind"]=="redirect_control")
    views=[]
    for point in ["attacker","frontend","server_union","victim_only","honey_only"]:
        r=next(r for r in native if r["arm"]=="single_segment" and r["point"]==point and r["selector"]==r["bulk_selector"] and r["scheme"]=="indexed" and r["n"]==500 and r["kind"]=="redirect_control")
        views.append(f'| {point} | {r["failed"]}/{r["tests"]} | {r["D_median"] if r["tests"] else "Không đủ mẫu"} |')
    bulk_order=[r for r in time_order["rows"] if r["selector"]==r["bulk_selector"]]
    bidir_order=[r for r in time_order["rows"] if r["selector"]!=r["bulk_selector"]]
    negative=[r for r in time_order["quality"] if r["negative_ipis"]]
    report=f'''# Audit KS: điểm đo, hai mẫu, 500 IPI, D và p-value

## Kết luận

Chưa thấy lỗi công thức KS D: {validation['window_tests']:,} phép tính native và
{old_validation['window_tests']:,} phép tính VM khớp ECDF độc lập, sai số tối đa
{max(validation['max_D_error'],old_validation['max_D_error']):.3g}. Đây là tính lại
trên **30 lượt mạng native/proxy và 36 lượt VM/WSL**, giữ riêng hai cohort;
không tăng số lần lặp thực nghiệm. Audit quanh sự kiện thêm
{len(json.loads((OUT/'event_tests.json').read_text())):,} phép tính.

Cách dựng hai mẫu ảnh hưởng mạnh tới p. PDF không đủ để xác định duy nhất cách tác
giả đã dùng. Không chọn cách vì p gần Table 2. Một số lượt VM còn khoảng ngắt thật
khoảng 0,7 s tại chuyển hướng; thay sampling không làm mất gián đoạn này.
Mọi phép tính mới giữ trong trial; primary và official giữ nguyên.

## Năm câu hỏi: điều đã biết và chưa biết

| Câu hỏi | Rebuild hiện hành | Bài công bố |
|---|---|---|
| Đo ở Attacker hay Victim? | `a1.pcap`, interface Attacker; chọn TCP connection dài nhất | RTT/throughput/retransmission đo phía Attacker; không đặc tả riêng tap IPI. Dùng Attacker cho IPI là suy luận, chưa được tác giả xác nhận |
| Hai mẫu là trước/sau redirect? | **Không**: redirect so control chạy riêng, cùng offset từ đầu flow; đoạn 20 s sau `handover_done` | Không định nghĩa rõ trước/sau, hai cửa sổ kế tiếp hay control riêng |
| 500 IPI mỗi mẫu hay tổng? | **500 mỗi mẫu**, cần 501 packet/đoạn; block rời, bước 500 | Chỉ ghi “every 500 inter-packet intervals”; chưa xác định mỗi mẫu/tổng/nhịp test |
| KS statistic là gì? | Khoảng cách lớn nhất giữa hai ECDF; từng cửa sổ có D riêng | Không công bố D hoặc thuật toán triển khai |
| P-value tính thế nào? | SciPy {validation['scipy']}, `ks_2samp`, hai phía, `method="auto"`; n=m=500 chọn exact nếu tính thành công | Không công bố thư viện, phiên bản, method, alternative hoặc cách tổng hợp |

Nguồn: [PDF §4.2.3, tr.11](../../1-s2.0-S138912862600215X-main.pdf#page=11),
[đối chiếu câu chữ và phần bỏ ngỏ](../paper/measurement-clarifications.md).
Repo tác giả được kiểm ngày 2026-10-27 chỉ có TCP migration/README, không có
benchmark KS/TLS trong [tree đã lưu](../../results/trial/exp1_tls/ks_sampling_20261027/author_tree.json).
Bài báo ghi p SSH/H2/MQTT là .11/.14/.18, không ghi ba D tương ứng.

## Công thức và quy trình tái lập

1. Chọn flow, tap, chiều và loại packet **trước khi xem p**. Primary dùng bulk:
   c2s cho SSH/MQTT, s2c cho H2; giữ cả ACK thuần trong chiều đó.
2. Chọn đoạn thời gian. Với primary, offset r = thời điểm `handover_done` trừ
   timestamp đầu flow redirect. Control dùng cùng r tính từ đầu flow control;
   lấy packet trong [r,r+20 s] ở mỗi flow.
3. Với timestamp ticks q và độ phân giải R, IPI_i = (q_(i+1)−q_i)/R.
   Trừ số nguyên trước rồi đổi giây; không trừ trực tiếp hai epoch float lớn.
   501 packet tạo 500 IPI; không đưa interval bắc qua ranh giới pre/post vào hai mẫu.
4. Với mẫu A có n IPI, B có m IPI: F_n(x) = số A_i≤x chia n;
   G_m(x) = số B_j≤x chia m. **D = max_x |F_n(x)−G_m(x)|**, xét hợp các giá trị
   quan sát của A/B, xử lý ties bằng ECDF phải (`searchsorted(..., side="right")`).
   D nằm [0,1], không có đơn vị; đổi cả hai mẫu từ giây sang µs không đổi D.
5. P hai phía là xác suất dưới H0 thu được **D≥D quan sát**, với cỡ mẫu n,m.
   “Exact” dùng phân phối null hữu hạn của KS hai mẫu; không phải `p=1−D`,
   không phải một mẫu KS so phân phối chuẩn, không nhân đôi tail của D tuyệt đối.
   Mô hình chuẩn giả định hai mẫu độc lập từ cùng phân phối liên tục.
6. Primary chia các block đầy đủ 500, giữ mọi cửa sổ; báo D, p từng cửa sổ,
   p_min/p_median và số trượt. Quy ước đã chốt là **mọi p>.10**. Mean/median p
   không tự trở thành p-value của kiểm định toàn cục.

Call tương đương hiện hành:

```python
ks_2samp(ipi_a, ipi_b, alternative="two-sided", method="auto",
         axis=0, nan_policy="propagate", keepdims=False)
```

Runtime: Python {validation['python']}, NumPy {validation['numpy']}, SciPy
{validation['scipy']}; signature và source SHA trong
[validation.json](../../results/trial/exp1_tls/ks_sampling_20261027/validation.json).
Installed source đặt `MAX_AUTO_N=10000`; auto thử exact nếu max(n,m)≤10000,
fallback asymp khi thất bại kèm warning. Với hai phía, nhánh asymp của phiên bản này
là `kstwo.sf(D, round(n*m/(n+m)))`. Chuỗi giới hạn
`2*sum((-1)**(k-1)*exp(-2*k*k*z*z))`, z=D*sqrt(n*m/(n+m)), chỉ là chẩn đoán
riêng trong audit, không thay exact. Với n=m=500, n_eff=250.
Nguồn: [SciPy source v1.17.1](https://github.com/scipy/scipy/blob/v1.17.1/scipy/stats/_stats_py.py),
[API docs hiện hành v1.18](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html).
Tên exact không đảm bảo p được hiệu chuẩn đúng cho IPI phụ thuộc hoặc timestamp ties.

## D và p thực tế: cùng PCAP, khác hai mẫu

Ví dụ H2 GSO1, tap Attacker, bulk TCP:

| Cách dựng hai mẫu | D | P / kết quả |
|---|---|---|
| Primary redirect/control, block 500 sau completion | min/median/max = {source['D_min']:.3f}/{source['D_median']:.3f}/{source['D_max']:.3f} | p_min={source['p_min']:.6g}; {source['failed']}/{source['tests']} cửa sổ trượt |
| 500 IPI ngay trước/sau completion, cùng flow | .040 | .819151; chỉ **một** phép thử |
| 500 IPI ngay trước/sau alert, cùng flow | .044 | .718919; chỉ **một** phép thử |
| Baseline cố định trước alert so mọi block 500 sau completion trong 20 s | Từng D trong event_tests.csv | 19/171 trượt, p_min≈5.293e-6 |

Control placebo của hàng cuối cũng trượt 7/171 và 56/170 cửa sổ. Một cửa sổ pre/post
đạt không chứng minh toàn bộ timing bất biến; chưa tách được riêng tác động migration
khỏi biến thiên nền bằng một lượt H2. Chi tiết D/p và coverage ở
[event CSV](../../results/trial/exp1_tls/ks_sampling_20261027/event_tests.csv).

MQTT NODELAY chỉ có khoảng 138–145 bulk packet trước completion, cả hai chiều
234–249 packet: thiếu cả 501 packet cho 500 IPI và 251 packet cho 250 IPI.
SSH VM cũng thiếu pre500 trong các lựa chọn liên quan. Ghi **N/A**;
không padding, ghép flow hoặc âm thầm giảm N. Muốn đo pre500 cần workload/baseline
mới; benign prefix rồi mới arm IDS là kỹ thuật ngoài bài, **chưa chạy**.

## Kích thước và cách chia mẫu có cứu được kết quả không?

Bảng: **số lượt đạt mọi cửa sổ / số lượt đủ mẫu; cửa sổ trượt / tổng cửa sổ**.
250/mẫu diễn giải 500 IPI tổng hai mẫu; 499/mẫu diễn giải 500 packet;
1000/mẫu chỉ là sensitivity. Số test đổi theo N, không so fail count đơn thuần.

{chr(10).join(table)}

![Độ nhạy theo sampling](../../results/trial/exp1_tls/ks_sampling_20261027/sampling_sensitivity.png)

Các control/placebo dùng lại flow, không phải lượt mạng độc lập mới. Time-aligned,
raw-global, random, adjacent và các selector được báo đầy đủ trong
[matrix CSV](../../results/trial/exp1_tls/ks_sampling_20261027/sensitivity_matrix.csv),
[native CSV](../../results/trial/exp1_tls/ks_sampling_20261027/groups.csv),
[VM CSV](../../results/trial/exp1_tls/ks_sampling_20261027/official_groups.csv).
KS trên mean/median block 500 đổi đối tượng quan sát, không còn raw IPI của bài;
không dùng cách này để công nhận đạt.

## Vị trí đo và chất lượng timestamp

Cùng H2 GSO1, 500 IPI/mẫu, redirect/control:

| Tap | Cửa sổ trượt/tổng | D_median |
|---|---|---|
{chr(10).join(views)}

Frontend/server chỉ là sensitivity của kiến trúc relay ngoài bài. `server_union`
ghép h1+h2 theo wallclock cùng host, không phải một tap Victim liên tục.
Victim dừng phục vụ sau transfer không cung cấp được mẫu post500. Không đổi sang
điểm nội bộ chỉ vì p tốt hơn; góc nhìn Attacker vẫn phù hợp mục tiêu phát hiện timing.

Khi gộp hai chiều theo thứ tự record PCAP, {len(negative)} tập chọn có IPI âm trong
cửa sổ 20 s, tối đa {max(r['negative_ipis'] for r in negative)} IPI âm/tập,
nhỏ nhất {min(r['min_negative_us'] for r in negative):g} µs. Không xác nhận nguồn đảo
thứ tự chỉ từ PCAP; không quy thành clock jump khi monitor không thấy jump.
Audit sắp timestamp ổn định, **giữ mọi packet/ties**, không lọc khoảng âm:

- Chiều bulk: {sum(r['record_order']['tests'] for r in bulk_order):,} phép tính,
  {sum(r['decision_flips'] for r in bulk_order)} đổi quyết định; mọi D giữ nguyên.
- Hai selector gộp chiều: {sum(r['record_order']['tests'] for r in bidir_order):,}
  phép tính, {sum(r['decision_flips'] for r in bidir_order)} đổi quyết định.
- Sắp thứ tự không hiệu chuẩn độ chính xác timestamp. Time-aligned cần timestamp
  đơn điệu để dùng binary search; những biến thể VM không thỏa được ghi N/A,
  không chạy `searchsorted` trên dữ liệu chưa sắp. Primary bulk không bị ảnh hưởng.

[Toàn bộ đối chứng thứ tự](../../results/trial/exp1_tls/ks_sampling_20261027/time_order.json).

## Công thức p hay giả định null?

Exact/asymp đổi **{differences['exact_asymp_primary']['flipped']}/{differences['exact_asymp_primary']['windows']}**
quyết định primary native (gồm redirect/control và repeat control).
Epoch float cũ so integer ticks đổi **{flipped}/{total}** cửa sổ VM, không đổi quyết
định cả lượt. Cả 18 p_min official khớp phép trừ float cũ; p_min corrected của H2 r6
khác nhưng cả hai vẫn rất nhỏ. CSV lịch sử giữ nguyên. Hai chi tiết số học này
không giải thích phần lớn sai lệch.

Known-null mô phỏng: mỗi mô hình 2000 cặp, mỗi mẫu 500, cùng phân phối biên ở hai series.

| AR1 rho / mô hình | False positive tại p≤.10 | CI95 |
|---|---|---|
{chr(10).join(null_table)}

AR1 chỉ kiểm cơ chế, **không chứng minh PCAP có đúng rho đó**. Tương quan âm/dương
và ties hiệu chuẩn p khác nhau. Equal500 có grid D=1/500; critical D=.078,
xác suất reject IID liên tục hữu hạn là
{methods['finite_grid_calibration']['finite_continuous_IID_rejection_probability']:.6f}
ở nominal .10; CI rho0 bao phủ mức hữu hạn này.

Block permutation trên 60 cửa sổ IDs 0/giữa/cuối khóa trước, D giữ nguyên:

| Block IPI | p≤.10 /60 | Đổi quyết định so standard |
|---|---|---|
{chr(10).join(permutation_table)}

Block100 có 252 cách gán, duyệt đủ; block khác dùng 999 lần Monte Carlo, seed cố
định, +1 correction. Tail `Dperm>=Dobs`, không nhân đôi D hai phía lần nữa.
Exchangeability/stationarity vẫn là giả định; block lớn giảm power. Không chọn
block vì cho pass. [Chi tiết](../../results/trial/exp1_tls/ks_sampling_20261027/permutation.json).

Nếu giả sử các test độc lập theo IID liên tục, xác suất mọi 171 p vượt .10 khoảng
{methods['finite_grid_calibration']['P_all_171_pass_if_independent']:.3g}; **không phải
xác suất của PCAP thực**. Nó chỉ minh họa khác biệt giữa mọi cửa sổ đạt và một p
đại diện. Ví dụ hai mẫu cùng mean=median=1 vẫn có D=.5,
p={methods['same_mean_median_different_distribution']['p']:.3g}.
RTT/throughput trung bình đạt không kéo theo cùng phân phối IPI.

## Có suy được method từ Table 2 không?

Kiểm toàn bộ grid D cho equal250/499/500, exact/asymp/chuỗi giới hạn; giữ numerical
warnings. Nếu giả định **một test, equal500, hai phía, exact, làm tròn hai chữ số**,
p=.11 có thể từ .111368; .14/.18 không xuất hiện trên grid làm tròn đó.
**Không chứng minh bài sai:** Table nói kết quả tổng hợp; N, aggregation, alternative
và quy tắc số học chưa công bố. Không suy thư viện từ p gần nhất hoặc chọn mean p
để khớp. [P-grid và giả định](../../results/trial/exp1_tls/ks_sampling_20261027/p_grid_compatibility.json).

## Lựa chọn và bước tiếp

Bám phần có nguồn: raw IPI, KS hai mẫu, công bố rõ cỡ mẫu/nhịp test và từng cửa sổ.
Attacker và two-sided là lựa chọn có lý do, chưa phải tham số tác giả xác nhận.
**Chưa có đủ thông tin để chọn duy nhất 500/mẫu hay 500/tổng, pre/post hay control.**
Giữ các diễn giải trong trial; giữ primary để so hồi quy. Không thay min p bằng
median, giảm ngưỡng hoặc chọn cửa sổ tốt để gọi đạt bài.

Đánh giá hiệu ứng chuyển hướng nên bổ sung pre-alert/post-event cùng flow khi đủ
mẫu, control/placebo, khoảng ngắt chạm transition và effect D. Chốt thiết kế trước
lượt mới. Tách biến thiên nguồn, đường đi và migration trước thêm cơ chế state.
GSO1 đã bỏ burst nhưng chưa giải quyết KS; NODELAY giảm echo-wait, chưa giải quyết
KS; hai shaper đồng tốc thêm queue. Cải tiến pipeline tiếp theo phải dựa trên
[bản đồ lý thuyết và bằng chứng](pipeline-improvements-20261027.md).

## Artefact và tái lập

17 PCAP control thiếu đã khôi phục: metadata/event hash khớp, 18/18 control PCAP
khớp SHA backup. Chỉ đọc 7 chunk đã xác minh, dừng khi đủ file; không tải hết archive
hoặc ghi đè file có sẵn. [Receipt](../../results/trial/exp1_tls/ks_sampling_20261027/restore_report.json).
Công cụ, tham số, từng kỹ thuật đo bổ sung và lệnh chạy ở
[trial README](../../results/trial/exp1_tls/ks_sampling_20261027/README.md).
Số cửa sổ/mô phỏng không thay số lượt mạng độc lập. Official không đổi.
'''
    Path("docs/analysis/ks-sampling-audit-20261027.md").write_text(report)
    # Every tested measurement design has a separate reviewable trial subfolder.
    designs={f"indexed_n{n}":[r for r in allgroups if r["scheme"]=="indexed" and r["n"]==n] for n in [250,499,500,1000]}
    designs.update({name:[r for r in allgroups if r["scheme"]==name] for name in ["event_before_after","adjacent_rolling","adjacent_disjoint","global_20s","uniform_draws","overlap_step250","time_aligned_500"]})
    designs["time_aligned_500"] += [
        {"cohort":"native_proxy","arm":r["arm"],"rep":r["rep"],"kind":r["kind"],
         "point":"attacker","selector":"s2c_all" if r["arm"] in arms[:4] else "c2s_all",
         "n":500,"scheme":"time_aligned_500",
         **{k:v for k,v in r["time_aligned_500"].items() if k!="windows"}}
        for r in align]
    descriptions={
        **{f"indexed_n{n}":f"Chia block rời {n} IPI mỗi mẫu, ghép theo index. Báo mọi block đầy đủ; phần dư không tạo test." for n in [250,499,500,1000]},
        "event_before_after":"Lấy N+1 packet gần nhất mỗi phía completion trong cùng flow; không lấy interval bắc qua event. Thiếu packet ghi N/A.",
        "adjacent_rolling":"So block 500 IPI với block 500 kế tiếp, bước 500. Hai test kế nhau dùng chung một block, không độc lập.",
        "adjacent_disjoint":"So các cặp block 500 IPI kế tiếp, bước 1000; không tái dùng block giữa các test.",
        "global_20s":"So toàn bộ IPI trong 20 s, cho phép N hai mẫu khác nhau. Đây không phải nhịp every500 IPI.",
        "uniform_draws":"Mỗi mẫu lấy ngẫu nhiên 500 IPI không hoàn lại; lặp 10 draw, seed20261027. Chẩn đoán tác động vị trí block, không tạo replicate mạng.",
        "overlap_step250":"Cửa sổ 500 IPI, bước 250. Có overlap; tăng số test và phụ thuộc, không tăng số lượt mạng.",
        "time_aligned_500":"Giữ 500 IPI/mẫu nhưng ghép theo thời gian kết thúc IPI đầu block reference. Binary search cần timestamp đơn điệu; thiếu coverage hoặc đảo thứ tự ghi N/A.",
    }
    for name,rows in designs.items():
        folder=OUT/"variants"/name;folder.mkdir(parents=True,exist_ok=True)
        fields=sorted({k for r in rows for k in r})
        with (folder/"groups.csv").open("w",newline="") as fh:
            w=csv.DictWriter(fh,fieldnames=fields);w.writeheader();w.writerows(rows)
        (folder/"README.md").write_text(f"# KS: {name}\n\n{descriptions[name]}\n\nĐây là diễn giải/phép đo bổ sung ở phần bài bỏ ngỏ, chưa được tác giả xác nhận; không phải thuật toán phòng thủ mới.\nTham số, cohort, tap, selector, N, coverage và kết quả trong [groups.csv](groups.csv). Zero test là N/A, không phải pass.\nCơ chế chung và phần ngoài bài: [thiết kế](../../README.md), [báo cáo](../../../../../../docs/analysis/ks-sampling-audit-20261027.md).\nGiữ primary/official; raw test giữ group ID và cohort riêng.\n")
    for name,artifact,description in [
        ("event_boundaries","event_groups.csv","So quanh alert/completion, tách pre-alert/post-completion, hoặc cố định baseline trước alert với mọi block post20s; báo riêng interval chạm transition. Control dùng alert thật và thời gian transfer treatment làm placebo."),
        ("timestamp_order","time_order.json","Đối chứng thứ tự record với timestamp được sắp ổn định trước diff. Giữ mọi packet và ties; không sửa raw PCAP hoặc hiệu chuẩn đồng hồ. Kiểm riêng bulk và hai chiều."),
        ("null_dependence","permutation.json","Giữ D, hoán vị nhãn theo block1/5/25/100 IPI. Block100 duyệt đủ252 gán; nhánh khác999 Monte Carlo,+1 correction. Cần exchangeability/stationarity, không mặc định đúng hơn standard."),
        ("p_methods","p_methods.json","Cùng cặp IPI, so exact/asymp/chuỗi giới hạn và hai alternative một phía; báo n_eff. Không chọn phía hoặc method sau khi nhìn p để công nhận đạt."),
    ]:
        folder=OUT/"variants"/name;folder.mkdir(parents=True,exist_ok=True)
        (folder/"README.md").write_text(f"# KS: {name}\n\n{description}\n\nKỹ thuật kiểm định bổ sung ngoài đặc tả bài; không đổi primary hoặc official.\n[Kết quả đầy đủ](../../{artifact}), [báo cáo và giới hạn](../../../../../../docs/analysis/ks-sampling-audit-20261027.md).\n")
    # Archive current analysis source separately from source frozen at network launch.
    source=OUT/"source";source.mkdir(exist_ok=True)
    helpers=sorted(Path("scripts").glob("*ks*20261027.py"))
    helpers += [Path("rcd/netexp/analyze_exp1_tls.py"),Path("tests/test_ks_sampling_audit.py")]
    hashes={}
    for path in helpers:
        target=source/("sampling_tests_snapshot.py" if path.name.startswith("test_") else path.name)
        shutil.copyfile(path,target)
        hashes[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    (OUT/"source_manifest.json").write_text(json.dumps({"sources":hashes,
        "runtime_validation":"validation.json","note":"Analysis source snapshots; network source remains in each original trial root."},indent=2))
    evidence={}
    for path in sorted(OUT.rglob("*")):
        if not path.is_file() or any(p in {"raw","source","__pycache__"} for p in path.relative_to(OUT).parts):continue
        if path.name in {"README.md","design_locked.md","evidence_manifest.json"}:continue
        evidence[str(path.relative_to(OUT))]=hashlib.sha256(path.read_bytes()).hexdigest()
    (OUT/"evidence_manifest.json").write_text(json.dumps(evidence,indent=2))
    print("KS report, matrices, figures, variant folders written",flush=True)


if __name__=="__main__":
    main()
