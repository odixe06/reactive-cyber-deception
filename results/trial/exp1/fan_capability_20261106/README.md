# Kiểm giao diện quạt — 2026-11-06

Chỉ đọc cấu hình; không chạy workload, không ghi firmware/sysfs, không đổi profile.
Máy Lenovo 82S9 / IdeaPadGaming3-15IAH7, BIOS JMCN48WW(V3.11).
Profile hiện tại `performance`. Bằng chứng: [audit.json](audit.json).

- Không có `fan*_input` hoặc `pwm*` trong hwmon; firmware-attributes không có thiết bị.
- `ideapad_acpi/VPC2004:00/fan_mode` trả `133`. ABI upstream định nghĩa
  `0` silent, `1` standard, `2` dust cleaning, `4` efficient thermal dissipation.
  Driver chỉ nhận ghi 0/1/2/4, không nhận 133: chưa có cách round-trip khôi phục
  trạng thái đọc được. Không thử ghi 4 khi chưa xác minh semantics cho model này.
- Năm thiết bị ACPI Fan chỉ có max_state=1, không có fine_grain_control/state*.
  Đây là thiết bị logic, không chứng minh có năm quạt vật lý; cur_state=0 cũng
  không chứng minh quạt vật lý đang dừng. Không có RPM để xác nhận tăng tốc.
- WMI Gamezone có platform-profile; driver Other/Capdata không có bound device.
  Tài liệu WMI yêu cầu custom cho các thuộc tính Other, nhưng máy này không
  expose chúng. Có lựa chọn custom không đồng nghĩa chỉnh được fan curve.

Kết luận: chưa xác minh được cách tăng riêng tốc độ quạt qua driver hiện có.
Giữ firmware tự điều khiển, giữ Performance. Không cài driver khác, ghi EC,
đổi BIOS hoặc dùng đặc quyền Docker để vượt yêu cầu sudo. Nếu user biết BIOS
có mục fan riêng thì kiểm đúng tên/giá trị trước khi thử; chưa yêu cầu reboot.
Đây chỉ là kiểm vận hành, không phải metric/kết quả chính thức.

Nguồn upstream đối chiếu (master có thể khác kernel đang chạy; không suy tương thích chỉ từ tên file):

- [IdeaPad ABI](https://raw.githubusercontent.com/torvalds/linux/master/Documentation/ABI/testing/sysfs-platform-ideapad-laptop)
- [IdeaPad driver](https://raw.githubusercontent.com/torvalds/linux/master/drivers/platform/x86/lenovo/ideapad-laptop.c)
- [ACPI fan states](https://docs.kernel.org/admin-guide/acpi/fan_performance_states.html)
- [Lenovo WMI Gamezone](https://raw.githubusercontent.com/torvalds/linux/master/Documentation/wmi/devices/lenovo-wmi-gamezone.rst)
- [Lenovo hướng dẫn đúng thế hệ](https://download.lenovo.com/pccbbs/pubs/ip_gaming3_7/html_en/EN/performance_mode.html)
