# Fresh confirmation N8 — dừng ở8/32, 2026-11-06

Job `rcd-exp1-timing-confirm8-cap3800-20261106` kết thúc20:51:00UTC+7,
workflowexit0/markerđúng nhưng **không hoàn tất xác nhận**:status
`candidate_failed_operational_checks`,8/32planned. Reportcompletefalse,
qualifiedfalse,khôngCI/khôngnhậpofficial. Raw8giữ nguyên,khônggộpvớiN6.

8/8workloadcomplete,0timeout,reply/route/alert/capture/IDS/DAQ/load đúng.
Recomputemetrics8khớp;source60SHA snapshot/active,actual16policy/CPU-RAM/
images/CLI/CPUlock đúng. Boot giữ nguyên;không guardabort. Lượt8
one/r2/challenge vượt2check đãkhóa:housekeepingCPU p9578,45% >50%,
swap-outdelta4096B (4KiB) >0. RAMavailablemin6803MiB,khôngsuythiếuRAM/OOM
chỉtừ1page swap.7lượttrước swapoutdelta0. ProxyCPUdelivered2,422cores lượt8,
trongtarget2–3cores. Khôngquyfailurecho3,8GHz hoặcmethod.

Userxác nhận đang chạy taskpull/auditKaggle đồngthời. Cóbằngchứng đồngthời
vàhostcounters vượt envelope,khôngper-process trace đểquynguyênnhântuyệtđối.
Useryêucầu **chờtới khi báo các task này xong mới tiếp tục**. Khôngđụng/dừng
Kaggletasks,khôngtựretry hoặcnớicheckCPU/swap. Khi userresume,kiểm máyidle/
policy/lock/images,rồi chuẩn bịfreshconfirmationroot riêng (32planned,mộtboot,
cùngN8/±1%/guard98),giữlô8/32 này nhưtrialincomplete,khôngđổisốNhoặcghépsample.

MọiPIDchallenge đãghi khôngcòn,3containers dừng. CPU/RAM/cap vẫn giữ.
[Audit](audit.json),[reportincomplete](sensitivity.json),[log](confirmation.log).
