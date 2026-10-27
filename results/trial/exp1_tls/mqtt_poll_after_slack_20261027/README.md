# MQTT deadline refinement: mqtt_poll_after_slack

Thiết kế khóa sau18run scheduling đầu, trước thử refinement. Cohort mới, không
reusecontrol của lô trước. 3arm×3rep, mỗi1redirect+2controls, đảoorder ởrep2.

## Nguyên nhân đã đo, giả thuyết và cơ chế ngoài bài

Singleloop giảm publish→write nhưngpoll trước publish làmdeadline lateness cao;
KS chưa đạt ổn định. Probe /proc xác nhận timer_slack50000ns trên feeder. Đây là
hai ứng viên đo được, chưa chứng minh là toàn bộ nguyên nhân KS.

- `mqtt_deadline_control`: singleloop, poll(timeout=0) trước publish, slack mặc định.
- `mqtt_poll_after`: publish đúng deadline trước, poll sau publish rồi sleep tới
  deadline tiếp theo; không đặt phần xử lý ACK/keepalive lên đường gửi quan trọng.
- `mqtt_poll_after_slack`: như poll-after, thêm PR_SET_TIMERSLACK(1ns) trước tạo
  thread/socket. Giảm kernel timer coalescing, không busyspin/chrt/realtimepriority.

Mỗi bước thêm một yếu tố so nhánh trước; không có arm poll-before+1ns để đo đầy
đủ interaction2×2, ghi rõ giới hạn. Nguồn Linux:
[PR_SET_TIMERSLACK](https://man7.org/linux/man-pages/man2/PR_SET_TIMERSLACK.2const.html).
Arm thư mục này: `mqtt_poll_after_slack`; effective flags/timer đọc trong meta/clientlog.

Giữ NODELAY1/150msg/s/QoS0/1000B/PUBLISH1026B/60srun/58sfeed, relay/privateCRIU/
fastpath+IDS mirror, probes buffered giống mọi arm. Toàn bộ là điều kiện ngoài
bài hoặc phần chưa được công bố; không đổi primaryAttacker500IPI/control20s/
mọip>.10, workload, timestamp hoặc ngưỡng. Một TCPconnection, đủ8700message,
noRST/retrans/session/backend; RTT<=3ms,|ΔTh|<=2%, CPU/clock/drop được báo.

Dự đoán poll-after giảmdeadline lateness; low-slack giảm phần coalescing, có thể
vẫn còn scheduling/kernelpath noise. Nếu KS vẫn trượt/control cũng trượt, giữ
trial, không gọi trễdeadline giảm đồng nghĩa đã tái lập Table2. Không promoteN1.

```bash
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/run_pipeline_trials_20261027.py --experiment mqtt_deadline --reps 3
```

## Kết quả đủ cohort

27run chung:3arm×3rep×(redirect+2controls), tất cả hoàn tất. Source/imagehash
và clockmonitor cùng cohort; clockOK/0steps, CPUhostTB6.81%.
[comparison](comparison.json), [mọi cửa sổ D/p](window_tests.csv),
[raw hashes](raw_manifest.json). Bảng dưới chỉ arm này, không chọn lượt đẹp:

| Rep | Đạt mọi gate | KS pmin primary | KS fail/window | Repeat fail/window | Deadline p50 (µs) | Publish→write p50 (µs) |
|---:|---|---:|---|---|---:|---:|
| 1 | False | 4.5751877e-05 | 2/5 | 2/5 | 83.5 | 103.6 |
| 2 | False | 0.016379128 | 2/5 | 3/5 | 138.1 | 121.1 |
| 3 | False | 0.024066147 | 1/5 | 4/5 | 108.0 | 126.0 |

## Bài học / không chọn official

Control1/3, poll-after0/3, poll-after+slack0/3 đạt mọi gate. Publish trước poll
và slack1ns giảm deadline lateness, **không sửa KS**. Không coi p thấp hơn là
bằng chứng can thiệp gây hại với N3 và repeat-controls cũng trượt; kết luận chắc
là chưa đạt độ ổn định đã đặt. Giữ mọi arm trongtrial, official không đổi.
Schedulinguserspace chỉ là một tầng; bước chẩn đoán tiếp ghép ordinal PUBLISH
socket-write→front/a1 bằng TCPseq/len, kiểm coverage/no retrans trước khi tính
intervaldelta. Không giả định monotonictrace có wallclockanchor; QoS0done chỉ
là socketacceptance, không brokerACK/wiredeparture.
