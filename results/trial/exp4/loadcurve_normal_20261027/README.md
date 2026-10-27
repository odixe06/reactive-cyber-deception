# Exp4: normal/no-ICMP reference dùng chung

Cùng cacheconfig/IDSstats/cgroup với [hping](../loadcurve_hping_20261027/README.md)
và [deadline](../loadcurve_deadline_20261027/README.md), không có ICMPgenerator.
3redirect+3placebo,120TCP/request,150ms, mỗi reference dùng chung cho hai phươngán,
không nhân đôi N. Thiết kế và cơ chế ngoài bài ở hai README trên. Cohort đã hoàn tất; trạng thái theo [handover](../../../../docs/operation/handover.md).

Preflight cũ dùng bufferedtcpdump giữởsession/raw/preflight_buffered:199send,
149capture/drop0/checksumđúng. Fixture mới thêm --immediate-mode thu198/198,
offlineSnort396received/analyzed/drop0, parserknown. Chỉsửa fixture2s, khôngđổi
capturemode của maincohort. `-U`không bảođảm capturekernelbufferđãdrain trướcSIGINT;
không lấy0kernelcapture-drop làm bằng chứng hoànthiệnPCAP.

## Kết quả hoàn tất

Cảcohort30run exit0/clockOK/0steps/CPUhostTB9.01%; chức năng30/30, mỗi120reply, redirectcut101/placebonocut,0loss/RST/retrans/IP/MAC/TTL/headerđạt. SnortliveDAQknown30/30,dropped0 mọirun. [comparison](comparison.json), [raw hashes](raw_manifest.json). Bảng TB±SD, N3/hàng.

| Load/phase | Echo/s thực | RTTmean ms | Attackdev ms | LabCPU %/core | IDSCPU %/core |
|---|---:|---:|---:|---:|---:|
| 0/placebo | 0.000±0.000 | 153.732±0.076 | 2.064±0.933 | 2.366±0.161 | 0.285±0.041 |
| 0/redirect | 0.000±0.000 | 154.212±0.461 | 7.076±2.262 | 2.448±0.080 | 0.330±0.017 |

## Bài học / lựa chọn

Deadline đạt gần1000/2000pps hơnhping~991–992/~1970pps nhưng lab/IDSCPU thườngcao hơn, attackdeviation khônggiảm đồngđều. Khônggọi deadlineưu thếtoàndiện. Cùngnominalrate chưa làcùngachievedload: khôngquy toànCPUdelta choriêngtimer. Cache cốđịnh, khônguncachedbaseline mirror-matched, nênkhôngđo causalbenefit cache. Cả1000/2000 chưachứngminh bãohòaPi; controllerbudget0.30hostcore/4GiB,lab/IDSngoàibudget, khôngequivalentPiGHz/RAM. Giữtrial, khôngdùng30successPC claimtáilập CPU/RAMFig.8. Ngưỡng3ms ởExp4/sat chỉdiagnosticrebuild, khôngpaperacceptance.
