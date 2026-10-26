# Pi4 controller-role resource envelope — 2026-10-26

Chỉprobe, không fullExp4, không official. [Nguồn/phạmvi](../../../../docs/paper/pi4-hardware-profile.md).
Composeoverride controller4corehost/4GiB/no-swap, lab+IDS táchCPU nhưngkhông
chung4GiBbudget. Không môphỏng IPC/xungARM; không thayquota0.30hiệnhành.
CPU8–11/12–15 dành hosti5-12500Hhiệntại; chuyểnmáy phải kiểm lscpu/SMTsiblings.

## Đã kiểm

`verify.py` renderCompose rồi chỉlưuresourcefields (không lưu env/.env),
chạy containerprobe tạm từimagecontroller và tựxóa. Runtimeaffinity8,9,10,11,
cpu.max40000/10000, memory.max4294967296, memory.swap.max0đạt.
Chưa chạy Ryu, traffic hay đo metricpaper; không gọiprobe là chức năngredirectđạt.
Assertionđầu khi so memorystringvớiint đã sửa intconversion trướcprobe;
không có container/lượt mạng bị bỏ.

Chạy từreporoot:
```bash
/home/odixe/Tools/miniconda3/envs/rcd/bin/python results/trial/exp4/pi4_role_limits_20261026/verify.py
```

Kỹ thuật ngoài bài: CPUaffinity/quota/memorycap và tắt swap cóchủđích.
Chưa áp dụngoverride lênstack; không đổicpufreq/NTP/hostsetting.
Bài học: thông sốCPUkhôngđủ suy raquotaIntel; probe4cores khônghiệuchuẩn4coreARM.
