# MemGuard / Alder Lake hybrid — audit PMU, 2026-11-07

**Chưa đủ điều kiện nạp module.** Compat patch chỉ giải quyết build API;
default event sai nền tảng, failure path có thể `BUG_ON`. Đây là nghiên cứu
chỉ đọc; chưa chạy `perf`, probe, benchmark, build, module hoặc đổi host.
Job đo mạng đang chạy theo thông tin phiên; bàn giao cũ không dùng làm bằng
chứng job đã dừng. Không đụng Kaggle, source đo hay dữ liệu trial khác.

## Phạm vi và nguồn

- Host được cung cấp: i5-12500H, `7.0.0-42-generic`; CPU0–7 thuộc
  `cpu_core` type4, CPU8–15 thuộc `cpu_atom` type10; `perf_event_paranoid=4`.
  Những giá trị này chưa được đo lại trong audit.
- Đọc đúng [source local](../../results/trial/exp1/isolation_pilot_20261107/memguard/source/memguard.c),
  đối chiếu [MemGuard commit613be205…](https://github.com/heechul/memguard/blob/613be205f6b2351743866852f631e664d8e4ace4/memguard.c).
  Compat `in_irq→in_hardirq`, `hrtimer_init→hrtimer_setup` đã build nhưng chưa
  load là trạng thái được cung cấp, không phải kết quả thử trong audit.
- Intel map pin `5d7b37d5671a49c72abf735dc81d147c7776119c`, V1.41,
  ngày công bố 2026-08-21: [Golden Cove/P](https://github.com/intel/perfmon/blob/5d7b37d5671a49c72abf735dc81d147c7776119c/ADL/events/alderlake_goldencove_core.json),
  [Gracemont/E](https://github.com/intel/perfmon/blob/5d7b37d5671a49c72abf735dc81d147c7776119c/ADL/events/alderlake_gracemont_core.json).
  [mapfile](https://github.com/intel/perfmon/blob/5d7b37d5671a49c72abf735dc81d147c7776119c/mapfile.csv)
  ánh xạ Alder Lake model97/9A và hybrid core type40/20 vào hai file này.
- Linux upstream tagv7.0 pin `028ef9c96e96197026887c0f092424679298aae8`.
  Chưa đối chiếu toàn bộ patch Ubuntu `7.0.0-42-generic`.

## Event thực sự nghĩa gì

Raw x86: byte thấp là EventSel, byte tiếp là UMask. MemGuard truyền thẳng
`config=counter_id`, không đặt `config1` hay cmask bổ sung.

| Cấu hình | P-core Golden Cove | E-core Gracemont | Kết luận chắc chắn |
|---|---|---|---|
| read `0x08b0` | B0/08 thuộc `ARITH.IDIV_ACTIVE`; Intel yêu cầu `CounterMask=1`, tức encoding đầy đủ `0x010008b0` | Không có EventSelB0 trong map | Không có cơ sở gọi default này là memory read/LLC miss. Default còn thiếu cmask của event divider được mô tả |
| write `0x40b0` | Không có B0/40 trong map | Không có EventSelB0 trong map | Không có event Intel được tài liệu hóa tương ứng; không được gán nghĩa writeback |

Nguồn: [P map](https://github.com/intel/perfmon/blob/5d7b37d5671a49c72abf735dc81d147c7776119c/ADL/events/alderlake_goldencove_core.json),
[E map](https://github.com/intel/perfmon/blob/5d7b37d5671a49c72abf735dc81d147c7776119c/ADL/events/alderlake_gracemont_core.json).
Không có mapping **không chứng minh** syscall sẽ reject, count luôn0 hay
hardware có hành vi cụ thể. Counter mở thành công cũng không xác minh nghĩa.

Ứng viên để nghiên cứu tiếp, chưa thay module:

| PMU / event | Cấu hình Intel | Phạm vi, giới hạn |
|---|---|---|
| P `OFFCORE_REQUESTS.DATA_RD` | Event21/UMask08 → `0x0821` | Demand + L2-prefetch + page-walk reads; không lọc riêng DRAM |
| P `OFFCORE_REQUESTS.L3_MISS_DEMAND_DATA_RD` | 21/10 → `0x1021` | Demand data reads miss L3; không phải toàn bộ traffic RAM |
| P `L2_LINES_OUT.NON_SILENT` | 26/02 → `0x0226` | Modified lines evict L2 sang L3; không phải DRAM writes |
| E `OCR.DEMAND_DATA_RD.DRAM` | B7/01 hoặc02, filter `0x784000001` ở MSR1A6/1A7 | Demand reads được DRAM phục vụ; cần `config1` qua kernel offcore support |
| E `OCR.DEMAND_RFO.DRAM` | B7/01 hoặc02, filter `0x784000002` | RFO/PREFETCHW được DRAM phục vụ; đây là đọc để lấy ownership, không phải DRAM writeback |

Nguồn: [P map](https://github.com/intel/perfmon/blob/5d7b37d5671a49c72abf735dc81d147c7776119c/ADL/events/alderlake_goldencove_core.json),
[E map](https://github.com/intel/perfmon/blob/5d7b37d5671a49c72abf735dc81d147c7776119c/ADL/events/alderlake_gracemont_core.json).
Chưa tìm được cặp per-core read/write có nghĩa tương đương trên P/E để thay
hai default. Đổi hai hex chưa đủ. Phải chốt mục tiêu: quota LLC/offcore proxy
hay DRAM bandwidth. Công thức MemGuard giả định64B/event không tự biến proxy
thành số byte DRAM; `exclude_kernel=1` còn bỏ kernel-mode counting, nên không
bao trọn traffic network/kernel. Uncore DRAM counters, nếu có, cần audit riêng;
chưa chứng minh dùng được để throttle từng core.

## Hybrid PMU: alias nào, phần nào chưa biết

[Linux hybrid documentation](https://github.com/torvalds/linux/blob/028ef9c96e96197026887c0f092424679298aae8/tools/perf/Documentation/intel-hybrid.txt)
mô tả PMU riêng, CPU mask riêng và PMU ID trong `config[63:32]` cho
`PERF_TYPE_HARDWARE`/`PERF_TYPE_HW_CACHE`. `perf` userspace có thể tạo hai event
tự động. Không được suy tính năng đó sang kernel caller raw của MemGuard.

Đã theo [generic `perf_init_event`](https://github.com/torvalds/linux/blob/028ef9c96e96197026887c0f092424679298aae8/kernel/events/core.c#L13082)
và [x86 registration/event_init](https://github.com/torvalds/linux/blob/028ef9c96e96197026887c0f092424679298aae8/arch/x86/events/core.c#L2509):

- Generic alias từ HARDWARE/HW_CACHE sang RAW không đổi raw4 thành atom10.
- Upstream đăng ký big-PMU với type4; PMU còn lại cấp ID động.
- `x86_pmu_event_init` yêu cầu raw type khớp PMU và CPU thuộc supported mask.
  Với topology đã cung cấp, upstream dự đoán raw4 + CPU8 bị `-ENOENT`;
  raw10 là đường chọn E rõ ràng. Đây là suy luận từ cả dispatch/mask,
  **không chỉ** vì sysfs có type10.

Chưa biết kernel Ubuntu có patch forwarding/alias khác hay không; chưa probe
nên chưa khẳng định errno thực tế. Cần đọc đúng vendor source hoặc probe
counting-only sau job. Không hardcode10 cho máy/boot khác.

## Failure path khiến chưa được `insmod`

[MemGuard source pin](https://github.com/heechul/memguard/blob/613be205f6b2351743866852f631e664d8e4ace4/memguard.c#L754):
`init_counter` đổi `ERR_PTR` thànhNULL. Vòng CPU dừng bằng `break` khi thiếu
read/write event, nhưng `init_module` vẫn tạo debugfs, gọi
`on_each_cpu(__start_counter, NULL, 0)` và trả0. `__start_counter` có
`BUG_ON(!read_event)`/`BUG_ON(!write_event)`; CPU fail và CPU chưa init có thể
đi vào lỗi kernel. Các CPU trước đã enable counter và wake throttle thread.
Đường cleanup cũng giả định mọi CPU đã init. Không thử load để xem fail.

Gates bắt buộc cho adaptation tương lai:

1. Allocation/counter/thread lỗi phải trả errno và unwind phần đã tạo;
   kiểm cả cpumask/percpu allocations. Giữ mask từng trạng thái allocated,
   initialized, enabled, timer-started; không callback CPU chưa sẵn sàng.
2. Tạo/kiểm đủ resources trên selected CPUs trước enable timer/throttling;
   cleanup null-safe; xử lý CPU hotplug hoặc từ chối topology đổi.
3. Chọn PMU + encoding + filter theo core type; CPU scope phải nhất quán
   với active/reclaim/throttle masks. P-only không phải cách ly toàn host
   nếu E-core vẫn tạo traffic tự do.
4. Xác minh nghĩa event, simultaneous pinned counters, counting scope và
  64B/event trước quota; overflow/NMI/irq_work/timer semantics cần pilot riêng
   sau đó. Counting pass chưa chứng minh module throttle an toàn.

## Probe gốc nhỏ nhất — chỉ sau job, chưa thực thi

Điều kiện bắt đầu: owner xác nhận job mạng kết thúc, supervisor/artifact cho
thấy cleanup xong; không campaign đo khác. Giữ sysctl, CPU/RAM/profile nguyên.
Root chạy helper userspace riêng, không module; không cấp capability thường
trực. [Kernel perf security](https://docs.kernel.org/admin-guide/perf-security.html)
phân biệt aggregate counters và sampling chứa IP/address/data.

Protocol đề xuất cụ thể:

1. Ghi kernel release/build ID, CPU/core type, online mask và
   `/sys/bus/event_source/devices/{cpu_core,cpu_atom}/{type,cpus,format/*}`.
   Đọc đúng vendor source nếu sẵn; không install package/đổi sysctl tự động.
2. Helper gọi `perf_event_open(pid=-1, cpu=<explicit>, group_fd=-1)` lần lượt
   trên một P CPU2 và một E CPU8. Attr: `disabled=1,pinned=1,exclude_kernel=1`,
   `sample_period=0,sample_type=0,freq=0,precise_ip=0`, metadata flags0;
   chỉ `read_format=TOTAL_TIME_ENABLED|TOTAL_TIME_RUNNING`. Không `mmap`,
   ring buffer, `perf record`, IP/address/data/callchain/cmdline/task metadata.
3. Gate dispatch: open/close **disabled** raw cycles `0x003c` trên P/type4,
   E/type4 và E/type lấy từsysfs. Ghi errno từng tổ hợp. Nhờ cùng control
   event documented trên cả P/E, phân biệt dispatch với default event sai.
4. Gate defaults: open/close disabled hai config gốc trên đúng PMU từng loại.
   Chỉ ghi acceptance; không diễn giải count như memory traffic. Gate
   candidates: P `0x0821`/`0x1021`, E B7/01 + `config1=0x784000001`, nhưng
   chỉ khi sysfs/vendor source xác nhận offcore format/filter hỗ trợ.
5. Chỉ control/candidate được tài liệu hóa mới enable tối đa250ms/event,
   tuần tự, tối đa8 windows/2s tổng counter-active, watchdog10s toàn helper;
   một event mỗi lần. Đọc count/enabled/running rồi disable/close trong
   `finally` mọi đường lỗi. Dừng khi errno, zero running time hoặc multiplex;
   không đổi NMI watchdog để ép pass. Idle count0 chưa chứng minh unsupported.

Output chỉ CPU/PMU type/config/config1/errno/count/time; không process list.
Probe này kiểm open/scheduling/counting cơ bản. Không có stress workload,
không hiệu chuẩn DRAM, không tạo sampling/overflow tương tự MemGuard.
Nếu cần semantic calibration bằng read/write workload, lập pilot riêng sau
khi xem kết quả probe; chưa tự chạy hoặc sửa module ở bước này.

**Việc tay:** chỉ cần root nếu phase probe được triển khai sau job; hiện tại
không yêu cầu user chạy lệnh. Chưa có lý do nới `perf_event_paranoid=4`.
