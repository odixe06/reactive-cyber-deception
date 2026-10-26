# Frozen quota.50 trial — reference label1800, 2026-10-27

Đã dừng/khôngresume/khôngofficial. [Nguyênnhân bác bỏ và tổnghợp](../pi4_indirect_calibration_20261026/README.md).
Chỉ có1normal+1sat, khôngđủ3case. Tên1800 là lịch sử targetthamchiếu,
**không đại diện Pi1800MHz thực**. Cặpbenchmark4vs1workerkhôngmatched.

Cấu hìnhthực controllerEcore8, CPUquota.50/period10ms,4GiB/no-swap;
lab/IDS12–15ngoàiRAMbudget. Đây là kỹthuậtresourcebudget/CPUaffinity ngoàipaper,
khôngmôphỏng4corePi/toànOS/ARM/NIC. CùngoldExp4flow/rule120packet, sat10nguồn
closedpingpreload25, khôngICMPcache/hping. Đủ120reply/cut101/no loss/RST/retrans
cảhai; raw/analyzer/PCAPgiữ. CPU/RAMprocesskhácscopepaper, khôngrankoverall.

Chạy lạiscript với referencecũ bịguard từchối; khôngoverwriterawhoặcchọnlượtđẹp.
Muốn tiếpdùngreferenceđãkiểmactualworkers rồi tạo rootmới. Chi tiết82tests,
methodstop vàsamplergap43s ởsharedREADME; không sự cố suspend/mạngngoài.
