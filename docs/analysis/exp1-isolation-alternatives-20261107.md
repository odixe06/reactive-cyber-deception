# Exp1: phương án tăng isolation — 2026-11-07

Phạm vi: nghiên cứu nguồn gốc; chưa áp dụng host, chưa benchmark. Điều kiện đầu vào do phiên chính cung cấp: i5-12500H, kernel 7.0, cgroup v2/systemd; CPUID đã loại CAT/MBA; `rcd.slice` CPUs `2-7`; controller CPU2, CPU3 dự phòng sibling, lab/IDS `4-7`; host `0-1,8-15`; RAM lab min=max=9 GiB, swap=0; cap lab 3.6 GHz. Pilot 24 lượt/12 cặp trước chưa đạt equivalence RTT p99 ±1%; nghiên cứu này không đổi phân loại pilot.

## Đề xuất ngắn nhất

**Thử `cpuset.cpus.partition=root` trước**, `cpuset.cpus.exclusive=2-7`; giữ Docker children `member` và masks hiện tại. Mục tiêu: thêm ranh giới scheduler/exclusive CPU, giữ balancing trong lab `4-7`. Sau đó chạy lại paired pilot theo protocol hiện hành. Đây là đề xuất suy luận, chưa phải cải thiện đã đo.

**Chưa chọn `isolated` làm mặc định.** Nó bỏ load balancing và unbound workqueues khỏi CPUs mục tiêu. Lab nhiều threads chỉ có group affinity `4-7`: mất balancing có thể dồn threads lên CPU, thay đổi hiệu năng. Muốn thử cần thiết kế pin từng thread; biến can thiệp lúc đó gồm cả pinning. Kernel khuyên cpuset runtime thay cho `isolcpus=domain` cố định lúc boot. [Kernel CPU isolation](https://docs.kernel.org/admin-guide/cpu-isolation.html#scheduler-domain-isolation)

`root`/`isolated` không cấp LLC ways, memory channels, bandwidth DRAM hoặc package power riêng. CAT/MBA thiếu theo đầu vào: đổi mount hay `mba_MBps` không tạo lại hardware capability. MBA software controller dùng MBM feedback và điều chỉnh MBA; không phải bandwidth limiter thuần phần mềm thay MBA. [Kernel resctrl](https://docs.kernel.org/filesystems/resctrl.html#memory-bandwidth-allocation)

## Contract partition cần xác nhận

`rcd.slice` trực tiếp dưới `/` ⇒ local partition; `/` luôn partition root. Điều kiện: parent valid; `exclusive.effective` khác rỗng; `cpus.effective` khác rỗng khi có tasks. Exclusive CPUs không trùng exclusive sibling, không lấy sạch CPUs sibling. `exclusive` riêng chưa tạo partition. Child Docker `member` thuộc partition cha, không cần partition riêng. `isolated invalid (...)` không đạt isolation; hotplug/mask changes có thể làm invalid. Parent `member` làm child partitions invalid. [Kernel 7.0 cgroup v2](https://docs.kernel.org/7.0/admin-guide/cgroup-v2.html#cpuset)

Áp dụng vào layout đang biết:

```text
/                         root partition
├─ system.slice           host 0-1,8-15
├─ user.slice             host 0-1,8-15
├─ init.scope             host 0-1,8-15
└─ rcd.slice              proposed root, exclusive 2-7
   ├─ docker-controller   member, CPU2
   ├─ docker-lab          member, CPUs4-7
   └─ docker-ids          member, CPUs4-7
```

CPU3 vẫn dự phòng theo chính sách lab. Không tự tạo child partition cho CPU3. Root CPU mask vẫn có thể hiển thị toàn bộ CPUs; dùng trạng thái partition và effective/exclusive child để xác nhận kết quả.

### systemd và Docker

`CPUSetPartition=` có từ systemd **261**, cần `AllowedCPUs=`; spelling khác `CPUPartition=`. Phiên chính xác nhận máy đang **259.9** ⇒ chưa dùng native property này. [systemd resource control](https://freedesktop.org/software/systemd/man/latest/systemd.resource-control.html#CPUSetPartition=)

Nếu native property không hỗ trợ: helper root ghi hai sysfs fields chỉ là workaround runtime có phối hợp. systemd quy định một writer/cgroup; `Delegate=` trên service/scope chỉ nhường descendants, vẫn giữ chính unit dưới systemd. Không thể coi `rcd.slice` được nhường quyền chỉ nhờ Docker delegation. Không đổi layout/delegation chỉ để thử đầu tiên. [systemd delegation](https://systemd.io/CGROUP_DELEGATION/#two-key-design-rules)

Helper cần chạy khi stack đo dừng, sau mọi `daemon-reload`/`set-property`; không có controller manager khác sửa masks giữa phiên. Không ghi subtree Docker hoặc tự tạo scopes. Kiểm tra lại sau Docker startup, trước/sau workload; trạng thái sai ⇒ dừng, lưu attempt. Helper không bảo đảm systemd sẽ giữ sysfs writes qua unit recreation/reload.

### Thứ tự apply/restore cho helper tương lai

Đây là thiết kế, **chưa phải lệnh đã chạy**:

1. Xác nhận stack đo dừng; `rcd.slice` còn tồn tại; partition hiện `member`; không child partitions. Snapshot nguyên văn `cpuset.cpus`, `cpuset.cpus.exclusive`, `cpuset.cpus.partition` và effective counterparts. Chỉ quản lý hai fields mới; không đổi RAM, IRQ, cap tần số hay host groups.
2. Xác nhận files tồn tại, CPUs2-7 online/available; masks sibling hiện không xung đột; snapshot đủ cho rollback. Nếu tiền điều kiện khác thì báo cụ thể, không sửa siblings tự động.
3. Ghi `2-7` vào `rcd.slice/cpuset.cpus.exclusive`; đọc lại; ghi `root` vào `cpuset.cpus.partition`. Readback phải chính xác `root`, `exclusive.effective=2-7`, `cpus.effective=2-7`. Bất kỳ lỗi nào ⇒ rollback ngay.
4. Start stack theo workflow sẵn có. Xác nhận ba Docker scopes còn dưới `rcd.slice`, masks controller/lab/IDS đúng; children `member`; parent vẫn valid. Giữ verifier RAM/IRQ hiện tại. Không mặc định verifier cũ đã kiểm tra partition: `experiments/cpu_lock.py` hiện chưa đọc hai fields mới.
5. Kết thúc: dừng stack đo; khôi phục `partition=member` **trước**, rồi `exclusive` về giá trị snapshot (hiện rỗng). Đọc lại. Không gọi unlock toàn bộ CPU/RAM chỉ để bỏ partition; `scripts/lock_cpus.sh unlock` có phạm vi rộng hơn.
6. Apply thất bại hoặc restore thất bại: giữ lỗi/readbacks, không tiếp tục measurement. Không tự nâng sang `isolated`, không reset host về all-CPUs.

Phác thảo thao tác ở bước 3, chỉ sau kiểm tra/snapshot:

```sh
printf '2-7\n' > /sys/fs/cgroup/rcd.slice/cpuset.cpus.exclusive
printf 'root\n' > /sys/fs/cgroup/rcd.slice/cpuset.cpus.partition
```

Rollback trường hợp baseline đã xác nhận `member` + exclusive rỗng:

```sh
printf 'member\n' > /sys/fs/cgroup/rcd.slice/cpuset.cpus.partition
printf '\n' > /sys/fs/cgroup/rcd.slice/cpuset.cpus.exclusive
```

## Phương án khác, ưu tiên theo nguyên nhân

| Phương án | Giúp gì | Giới hạn / thứ tự |
|---|---|---|
| IRQ/workqueue affinity hiện có | Giảm nhiễu async | Giữ; không đồng nghĩa tất cả IRQ/kernel threads đã dời. `managed_irq` chỉ best effort. |
| `nohz_full=2-7` | Giảm scheduler ticks khi CPU chỉ có một runnable task | Cần `CONFIG_NO_HZ_FULL`, reboot. Nhiều runnable threads và syscall/network path giảm lợi ích; kernel entry/exit thêm chi phí. |
| `rcu_nocbs=2-7` | Offload RCU callbacks | Cần `CONFIG_RCU_NOCB_CPU`. `nohz_full` đã bao gồm offload cho CPUs đó; thêm flag cùng list thường trùng. Callback threads vẫn cần housekeeping placement. |
| Giới hạn local Kaggle taskgroup | Giảm tải LLC/DRAM/package gián tiếp | User đã cho phép nhóm Kaggle local; không giới hạn desktop/IDE. CPU time ceiling không phải ceiling DRAM/LLC; phải đo lại. |
| Host `IOReadBandwidthMax` / `IOWriteBandwidthMax`, IOPS | Giảm cạnh tranh block device | Chỉ khi xác định IO là nguồn nhiễu; cần device đúng. Không xử lý DRAM bandwidth, mạng hay cache hits. |
| Prefault + `mlock` | Giữ mappings resident, giảm faults | Phải xử lý trong ứng dụng, đủ memlock allowance; swap=0 hiện đã có. Không cấp RAM bandwidth/cache riêng. |
| HugeTLB pool | Dung lượng hugepages dự trữ, giảm translation pressure | Ứng dụng phải dùng hugepage mappings; không biến toàn bộ Docker heap thành hugepages. Không chọn chỉ để “cách ly RAM”. |

Nguồn: IRQ/full-dynticks constraints từ [Kernel CPU isolation](https://docs.kernel.org/admin-guide/cpu-isolation.html); RCU/offload và overhead từ [Kernel NO_HZ](https://docs.kernel.org/timers/no_hz.html#rcu-implications); ceilings IO/CPU từ [systemd resource control](https://freedesktop.org/software/systemd/man/latest/systemd.resource-control.html#IOReadBandwidthMax=); residency từ [Linux mlock(2)](https://man7.org/linux/man-pages/man2/mlock.2.html); pool/mappings từ [Kernel HugeTLB](https://docs.kernel.org/7.0/admin-guide/mm/hugetlbpage.html).

Nếu chọn boot tuning sau chẩn đoán: candidates `nohz_full=2-7 irqaffinity=0-1,8-15 isolcpus=managed_irq,2-7`; giữ scheduler partition điều khiển runtime. Không thêm `isolcpus=domain` vào thử đầu. Cần user reboot/manual bootloader action; chưa thực hiện. Không hứa tick-free với workload đa luồng, không hứa loại SMI.

## Đo nhiễu để chọn bước tiếp

- **PSI** CPU/memory/IO: đo stall do resource contention; không đo trực tiếp LLC occupancy/DRAM bandwidth, PSI thấp không chứng minh hai tài nguyên đó isolated. [Kernel PSI](https://docs.kernel.org/accounting/psi.html)
- **osnoise / rtla osnoise**: phân loại IRQ, SoftIRQ, threads, NMI và phần hardware noise; chạy diagnostic riêng vì sampler tạo tải. [Kernel OSNOISE](https://docs.kernel.org/trace/osnoise-tracer.html)
- **hwlat**: tìm latency firmware/hardware, gồm SMI; chiếm CPU và tắt interrupts trong sampling. Kernel chỉ định dùng chẩn đoán thủ công, không chạy cùng measurement chính. [Kernel hardware latency detector](https://docs.kernel.org/trace/hwlat_detector.html)

Partition hợp lệ chứng minh CPU scheduler boundary. Muốn tuyên bố host-use equivalence, vẫn cần paired trial theo cùng cấu hình/workload/CI criterion. Thay đổi root/isolated/nohz chỉ tạo giả thuyết kiểm chứng; không suy ra ±1% từ cấu hình. Nếu tranh chấp LLC/DRAM/package vẫn chi phối, phương án mạnh là host nhàn theo lịch hoặc máy riêng/hardware hỗ trợ control; cần thỏa thuận điều kiện host thực tế trước.

## Bổ sung: chỉ giới hạn local Kaggle taskgroup

Quyền mới từ user, qua phiên chính: được CPU/I/O cap **nhóm tác vụ Kaggle local**; không cap cả session, terminal, IDE hay desktop. Nghiên cứu này chưa đọc metadata process, chưa di chuyển PID, chưa áp giới hạn. Remote GPU không nằm trong local cgroup; cap local có thể làm chậm upload/download, chuẩn bị dữ liệu, polling hoặc gửi API, không trực tiếp đặt quota cho remote training.

**Tối thiểu:** transient system `.scope` riêng, `Slice=system.slice`; nhận đúng live wrapper trees của `kaggle_as.py` qua `StartTransientUnit`, đặt CPU/I/O ngay khi tạo. Không dùng `systemctl set-property session-*.scope ...` vì scope đó chứa tác vụ ngoài phạm vi. Không chạy lại/killing Kaggle wrappers để lấy isolation.

Contract D-Bus đã đối chiếu source systemd **v259**:

| Property | Variant signature | Giá trị |
|---|---|---|
| `PIDs` | `au` | uint32 PIDs được chọn; chỉ nhận lúc tạo scope |
| `CPUQuotaPerSecUSec` | `t` | microseconds CPU mỗi giây; `1000000` = `CPUQuota=100%`, tổng một CPU cho cả nhóm |
| `IOReadBandwidthMax` | `a(st)` | các cặp `(device_path, uint64_bytes_per_second)` |
| `IOWriteBandwidthMax` | `a(st)` | tương tự, chiều write |
| `Slice` | `s` | `system.slice`, thừa hưởng host CPU restriction hiện có |

Method: `StartTransientUnit(name, "fail", properties, [])`; input signature `ssa(sv)a(sa(sv))`; tên `.scope` duy nhất; chờ JobRemoved và xác nhận kết quả. Property `PIDs` là input lúc tạo, không phải writable property dùng để bổ sung vào scope đang chạy. Source cũng hỗ trợ **`PIDFDs` / `ah`**: nên ưu tiên nếu binding truyền UNIX fds được, giảm race PID reuse. [v259 dbus-scope.c](https://raw.githubusercontent.com/systemd/systemd/v259/src/core/dbus-scope.c), [v259 dbus-cgroup.c](https://raw.githubusercontent.com/systemd/systemd/v259/src/core/dbus-cgroup.c), [v259 Manager D-Bus API](https://raw.githubusercontent.com/systemd/systemd/v259/src/core/dbus-manager.c)

Mức cap thử có thể bắt đầu CPU 100%, read/write mỗi chiều 20 MB/s (`20000000` bytes/s), **chỉ là candidate**, chưa có số đo chọn optimum. CPU quota tính tổng theo thời gian, vẫn có bursts trong quota period. IO cap chỉ block IO trên device đã chỉ định; không cap network throughput hay page-cache hits. Từ đó không được diễn giải “nhóm Kaggle chỉ dùng từng ấy DRAM bandwidth”.

Trình tự helper nên thực hiện sau, cần root user chạy:

1. **Preview counts-only:** tìm đúng entrypoint wrapper, lập descendants theo quan hệ cha/con; loại PID1, helper, shell/terminal tổ tiên, IDE và mọi process không chứng minh thuộc nhóm Kaggle. Đối chiếu UID + identity/start-time nội bộ; không xuất cmdline, env, account names, tokens. In số roots/descendants/ambiguous/excluded, CPU/I/O cap và target scope. Ambiguous >0 ⇒ không migrate.
2. **Apply không signal:** chụp danh sách/identity sát thời điểm dùng; ưu tiên pidfds. Tạo scope với parents chuyên Kaggle và toàn bộ descendants còn sống đã xác nhận. Không lấy cả session để “bắt hết”. Theo dõi JobRemoved; không giả định D-Bus return job path nghĩa là migration hoàn tất.
3. **Audit coverage:** xác nhận từng target còn sống thuộc scope; recount descendants vừa sinh; những child đã tồn tại từ trước không tự chuyển chỉ vì parent chuyển. Fork sau khi parent đã chuyển thường thừa hưởng scope; child fork trong cửa sổ quét/move có thể còn ngoài. Nếu có escape, báo số lượng, không tự động mở rộng sang process chưa xác minh. Source v259 có `AttachProcessesToUnit(scope_name, "", pids)` signature `ssau`; dùng để bổ sung đúng targets đã xác minh nếu API/ủy quyền thực tế cho phép. [v259 Manager API](https://raw.githubusercontent.com/systemd/systemd/v259/src/core/dbus-manager.c)
4. **Không hứa coverage vĩnh viễn:** wrapper ngắn hạn có thể thoát; shared shell ngoài scope sinh wrapper Kaggle mới sẽ tạo sibling ngoài cap. Recount ở checkpoint hữu hạn; không tạo watcher vô hạn quét toàn desktop. Lần launch tiếp theo: bọc đúng command Kaggle bằng `systemd-run --scope` có properties ngay từ đầu, giữ terminal/IDE ngoài scope. [systemd-run source/manual](https://github.com/systemd/systemd/blob/main/man/systemd-run.xml)
5. **Undo chỉ quota:** khôi phục properties bằng runtime `SetUnitProperties`, không `stop` scope còn tasks. `stop` scope đi vào xử lý SIGTERM/SIGKILL; không phải undo vô hại. Không đặt `RuntimeMaxSec` để scope tự timeout. Để scope tự rỗng khi tasks thoát; nếu migration lỗi/partial, audit membership và gỡ cap thay vì kill. [v259 scope.c](https://raw.githubusercontent.com/systemd/systemd/v259/src/core/scope.c)

Race/caveat trên là lý do cần audit, không phải lý do mở rộng quyền sang cả desktop. Cap đúng scope + `rcd.slice` partition root là hai can thiệp độc lập: thử từng bước để còn quy nguyên nhân. Thuật ngữ kết quả nên là “CPU exclusive partition; local Kaggle load limited”, không “RAM/LLC hoàn toàn tách biệt”.


## Triển khai candidate theo quyền mới — chưa áp dụng host

Đã chuẩn bị helpers `scripts/exp1_scheduler_partition.py` và
`scripts/exp1_kaggle_budget.py`, source guard/receipts trong worker;
127 targeted tests pass. Actual trước việc tay vẫn member, không budgetslice.
Candidate chọn200% tổng CPU trên8–15 và16MiB/s mỗi chiều blockIO; đây là
cấu hình thử, không kết luận tối ưu. Thay scope cap riêng lẻ bằng flat
`rcdkaggle.slice` chung cho mọi scope để tổng quota không nhân theo số task.
Known dedicated launcher run_y50_transfer.py được xác định từ metadata và
quan hệcha/con wrapper; đưa parent+descendants để futurefork kế thừa. Chỉ
allowlist,không lấy terminal/IDE tổ tiên. Dùngpidfd,kiểmUID/startticks,readback
CPU/IObudget và enrolment có thời hạn; không StopUnit khiundo. KhôngđổiRAMcap
Kaggle. Cần user sudo,không nới quyền hệ thống để agent tựthực hiện.

Protocol mới thử **cấu hình phối hợp** rootpartition+Kagglebudget; không quy
riêng causalbenefit từng canthiệp.24freshN6pair/case,±1% vàguard98 giữ; không
importdatahayrepeatuntilpass. [Hồ sơ/chạy/hoàn tác](../../results/trial/exp1/isolation_pilot_20261107/scheduler_budget_cap3600/README.md).
