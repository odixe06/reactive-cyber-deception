# KS sampling — audit hoàn tất ngày 2026-10-27

**Không thấy lỗi công thức D; cách dựng hai mẫu ảnh hưởng mạnh tới p.** PDF thiếu
đặc tả để xác nhận duy nhất cách tác giả tính. Giữ primary và official hiện hành.
[Báo cáo trả lời năm câu hỏi, công thức, số thực tế và giới hạn](../../../../docs/analysis/ks-sampling-audit-20261027.md).

## Thiết kế và dữ liệu

[Thiết kế ghi trước audit, gồm các follow-up được khai báo trước khi tính](design_locked.md)
là hồ sơ lịch sử, không phải trạng thái hiện tại. 30 lượt native/proxy và 36 lượt
VM/WSL được giữ riêng. Không sinh thêm traffic cho audit; không gộp cửa sổ thành N
mạng mới. Control thiếu đã khôi phục có SHA từ backup; xem [receipt](restore_report.json).

Primary: Attacker, bulk direction gồm ACK, redirect/control cùng offset sau
completion, 20 s, 500 IPI/mẫu, block rời, mọi p>.10. Các diễn giải khác là sensitivity
ngoài đặc tả bài, không đổi metric để chọn kết quả đẹp.

## Từng phương án và kỹ thuật bổ sung

Mỗi thư mục dưới [variants](variants/) có cơ chế và output riêng:

| Nhánh | Cơ chế, khác biệt so bài |
|---|---|
| [250/mẫu](variants/indexed_n250/README.md), [499/mẫu](variants/indexed_n499/README.md), [500/mẫu](variants/indexed_n500/README.md), [1000/mẫu](variants/indexed_n1000/README.md) | Diễn giải 500 tổng IPI, 500 packet, 500 IPI/mẫu; 1000 là sensitivity ngoài mô tả. Không thay N âm thầm |
| [Pre/post](variants/event_before_after/README.md), [event boundaries](variants/event_boundaries/README.md) | Cùng flow trước/sau alert/completion, baseline cố định so mọi post block; placebo control và transition gap báo riêng |
| [Adjacent rolling](variants/adjacent_rolling/README.md), [disjoint](variants/adjacent_disjoint/README.md) | Hai block 500 kế tiếp, bước 500/1000; đo biến thiên trong flow, không thay cross-run |
| [Overlap](variants/overlap_step250/README.md), [time aligned](variants/time_aligned_500/README.md) | Giữ N nhưng đổi bước/ghép theo thời gian; phải báo reuse và thiếu coverage |
| [Global](variants/global_20s/README.md), [uniform draws](variants/uniform_draws/README.md) | Toàn bộ20s hoặc10 draw không hoàn lại, seed20261027; không phải strict every500 |
| [Timestamp order](variants/timestamp_order/README.md) | So record order và sắp timestamp ổn định, giữ mọi packet/ties. Không chỉnh PCAP hoặc hiệu chuẩn đồng hồ |
| [P methods](variants/p_methods/README.md), [null dependence](variants/null_dependence/README.md) | Exact/asymp/limiting/one-sided; block permutation và mô phỏng null. Chẩn đoán giả định, không chọn method theo p |

Điểm đo và packet selector có trong groups.csv/official_groups.csv: Attacker,
frontend, victim-only, honey-only, h1+h2 union; c2s/s2c/hai chiều, all/payload.
Tap private là sensitivity kiến trúc proxy; không giả Victim còn nhận packet sau
transfer. Không đủ N+1 packet ghi N/A; không padding hoặc ghép flow.

## Kết quả / bài học

- D khớp ECDF độc lập, sai số tối đa1.11e-16. Native65458 phép, VM20779 phép sau
  loại các thiết kế time-aligned không hợp lệ do timestamp đảo thứ tự.
- Không chạy binary search trên timestamp chưa đơn điệu: 531 phép VM time-aligned
  từng được tính trước phát hiện đã được thay bằng N/A; primary không ảnh hưởng.
- Đổi 250/499/500/1000 không cứu SSH/H2 VM. Nearest pre/post có thể đạt nhưng
  baseline trước alert so mọi post block vẫn trượt. Không dùng một p tốt đại diện.
- Negative IPI chỉ xuất hiện ở selector gộp chiều trong dữ liệu này; sắp thứ tự
  không đổi D của6758 phép bulk. Đây không là nguyên nhân KS primary thất bại.
- P chuẩn nhạy phụ thuộc/ties và số test; p cao không chứng minh cùng phân phối.
  Block permutation cũng cần giả định. Không coi mean/median p là p toàn cục.
- Mọi số chi tiết, N, D, p, thiếu mẫu, nguồn và giới hạn ở báo cáo liên kết đầu file.

## Tái lập offline

Từ repo root, dùng conda `rcd`, `PYTHONPATH=.`. Không cần Docker cho phần offline.
Raw PCAP được bỏ qua Git; restore bằng receipt/backup nếu thiếu. Đọc README của
restore helper trước tải; helper không ghi đè file có sẵn.

```bash
export PYTHONPATH=.
RCD_PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
$RCD_PY scripts/prepare_ks_sampling_20261027.py
$RCD_PY scripts/audit_ks_sampling_20261027.py
$RCD_PY scripts/audit_ks_null_20261027.py
$RCD_PY scripts/audit_ks_event_windows_20261027.py
$RCD_PY scripts/audit_ks_official_20261027.py
$RCD_PY scripts/audit_ks_sensitivity_extensions_20261027.py
$RCD_PY scripts/audit_ks_p_grid_20261027.py
$RCD_PY scripts/audit_ks_time_order_20261027.py
$RCD_PY scripts/summarize_ks_sampling_20261027.py
```

`input_manifest.json` khóa native PCAP/source; `official_validation.json` khóa
VM PCAP; `validation.json` khóa runtime/SciPy source. Snapshot helper và hash trong
`source/`/`source_manifest.json`; checksum output trong `evidence_manifest.json`.
Full tests: `PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python -m pytest -q`.
