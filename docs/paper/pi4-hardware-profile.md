# Raspberry Pi 4: thông số và phạm vi cấu hình — 2026-10-26

## Nguồn chính thức, khác với thông tin bài công bố

[Raspberry Pi hardware documentation](https://www.raspberrypi.com/documentation/computers/sbcs.html)
ghi Pi4B dùng BCM2711, bốn core ARM Cortex-A72/64bit, LPDDR4, có bản4GB,
Ethernet1Gb/s. [Thông báo Raspberry Pi ngày2021-11-09](https://www.raspberrypi.com/news/bullseye-bonus-1-8ghz-raspberry-pi-4/)
giải thích một số bo mạch4GB đời mới/firmware chuyển defaultturbo1.5→1.8GHz.
Paper chỉ nêu Pi4/4GB, hai thiết bị cùngLAN/phân vai controller vàclient;
không cung cấp revision/firmware/xungthực. Không tự khẳng định tácgiả dùng1.5GHz.

## Có thể cấu hình trên hostx86

[Docker resource docs](https://docs.docker.com/engine/containers/resource_constraints/)
cho phép quotaCPU, affinityCPU và trầnRAM/swap. Những giá trị này không môphỏng
IPC, cache, băngthôngRAM, interrupt/NIC hoặc governor/throttling củaPi.
Pin4coreIntel/4GiB chỉ là envelope cấu trúc; container không chứa OSriêng,
4GiB dànhcontroller không bằng toànPi4GB còn phải chứaOS/cácdịchvụ.
Memoryswap=memory tắt swapcontainer; đây là giảđịnh trial, paper không chỉ địnhswap.

[Profilecontrollerrole](../../results/trial/exp4/pi4_role_limits_20261026/README.md)
đã kiểm Compose và runtime cgroup, chưa chạyRyu/networkExp4. CPU8–11 là bốn
core vật lýkhácnhau trên host hiện tại; lab/IDS12–15 vẫn ngoài budgetRAMcontroller.
Đây chưa phải haiPi được môphỏng đầyđủ. Không thay officialquota0.30.

## Hai mức1.5/1.8GHz user yêu cầu so

Chỉ suy ra tỉlệxung1.2, không suy raCPUquotaIntel đúngtừGHz. Khảo sátquota
0.30/0.36 (nếu userchọn) kiểmnhạy cảmvới20%thời gianCPU, không đo haiPi thật;
0.30gốc chưabenchmarkPi. Phải báo raw/mọifailures và so điểm bài mà không
chọnquota vì gần biểuđồ rồi gọi làhiệuchuẩn. Thôngtinlựachọn/status ởhandover.
Muốn hiệuchuẩn, cần cùngworkloadmicrobench/packetpath trênPi4 với xung1.5 và1.8,
đo thật rồi tìmquota khớpthônglượng/latency; không chỉ dùng điểmbenchmarkchung.

Không chọn full-systemQEMUraspi4b làm thaythế đo mạng ởđợt này: [QEMU docs](https://www.qemu.org/docs/master/system/arm/raspi.html)
hiện mô tả model4core/2GiB và chưa cóGENETEthernet/PCIeRootPort; emulation cũng
không chứngminh timing bằng silicon thật. Chạy ARMuserspace chỉ kiểm compatibility,
không giải quyết hiệuchuẩnCPU.

## Kết luận đợt đã dừng 2026-10-27

Publicbenchmark đã thử để tránh quota tùyý nhưng **bị bác bỏ**: raw1500 ghim1core
với4worker, raw1800 có1worker. CùngCPUusage100% khôngcùngrecipe. 10benchmarkCPU
và4networkobservations giữ tại [trial](../../results/trial/exp4/pi4_indirect_calibration_20261026/README.md),
không phải phép so1.5/1.8GHz đãhoànthành. Đãthêmguard chặn cảcalibration/network
trước chạy. Không thayofficial0.30/khôngchọnprofile4hostcore làmPi tươngđương.

Với userkhôngcóPi, phươngán thực tế vẫn là resourcebudget trênPC cósourcebenchmark
độc lập và khai báo giới hạn, nhưng phải tìm **reference matched thật sự** trước.
Lần này chưa tìmđược cặp cùngthreads/bitness/recipe đủđể chọn cấu hình "gầnpaper
nhất". Benchmark từxa/public khôngđòiusercóthiếtbị, nhưng thiếu metadata thìkhông
đủ hiệuchuẩn. Không dùngGHzratio/độgầnFig8để lấp chỗthiếu.
