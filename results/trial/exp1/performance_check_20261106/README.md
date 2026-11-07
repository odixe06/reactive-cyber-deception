# Kiểm chế độ Performance — 2026-11-06

User tự đổi balanced→performance;sysfs xác nhận platform_profile=performance,
governor powersave và EPP balance_performance. Balanced trước là userreported,
không giả định sysfs cũ đã được lưu. Không tự thay profile hoặc CPU/RAM/xung.

Protocol khóa trước đo tại `protocol.json`:hai no-redirect author controls
one/sat,two/sat,N1/case;250request/attacker,cùngrule/load/images/WARNING30/
CPUlock/metric và guard đãchốt. Dừngcheck nếu guardreject,không lặp mù3lần.
Mục tiêu:đánh giá điều kiện vận hành có cho chạy đủ workload dưới guard không.
Chưa chứng minh mức tăng hiệu năng nhân quả,N1 không là kết quả phương pháp.
Không nhập trial vào official. Không đưa operationalmonitor vào bảng/plot
kết quả chính thức.

## Audit hoàn tất — 2026-11-06 12:56 UTC+7

Jobcheck succeeded theo contract,**không có loadedcase hoàn tất**.
PlatformPerformance/governor/EPP/minmax/turbo/AC giữ nguyên trước–sau;52source
SHA,actualCPU/RAM/image/CLI/startup/CPUlock trước–sau đúng.
Controlone/sat bịguardreject tronglabsetup trướcrequestđầu:monitor≈14,99s,
0requestrow,nometa.complete;guardevent92°C>90°C,exit137 chủđộng,khôngOOM.
Theo protocol dừngởđây,two/sat chưa chạy. Stackdừng,Nofficial0.

Kết luận giới hạn:modePerformance chưa làmcontrolcótải đápứng điều kiện
vận hành hiện tại. Không có sốRTT/throughputhoànchỉnh để địnhlượng lợiích
hoặc kết luận Performance không bao giờ cải thiện. N1abortedcontrolkhông là
nghiên cứu nhân quả. Không đổi ngưỡng/load/quota để ép hoàn tất.
[Audit](audit.json),[readiness](readiness.json),[guardevent](controls/baseline/one_sat_r1/environment_invalid.json).
