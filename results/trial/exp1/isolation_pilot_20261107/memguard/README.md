# MemGuard — kiểm khả năng tương thích offline, 2026-11-07

**Chưa nạp module. Không dùng `.ko` này để insmod trên host hiện tại.**
Upstreamcommit613be205f6b2351743866852f631e664d8e4ace4,buildkernel7.0 thấtbại
exit2 vìin_irq/hrtimer_init APIs. Giữsourcegốc/log. Tạo worktreecompat_linux7,
chỉđổi in_irq→in_hardirq vàtimerinit→hrtimer_setup;buildexit0/vermagicđúng.
Đây chỉlàcompiletest,khôngruntime/performancevalidation.

Loadgate chưađạt:PMUrawtype4dùngđồngnhất,nhưngmáyhybridPtype4/Etype10;
chưa xác minh rawread/writeeventIDs. initfailurebreakloop rồi on_each_cpu
__start_counter cóBUG_ON nếueventNULL:đườngfailkhôngansafe theođọccode,
khôngphảibằngchứngđãpanic. exclude_kernel1 chưa đếmtrafficRAMkernel.
perf_event_paranoid4 chặnprobeuser;khôngtựđổisysctl/quyềnbảomật đểvượt.
Cần PMUvalidation+failcleanup/coremask audit trước bấtkỳload/proposedrootstep;
khôngdùngKaggletasksđangchạylàmcanarychomodulechưaverify.

[Audit](audit.json),[upstreamfail](build.log),[APIpatch](linux7_api.patch),
[compatbuild](compat_build.log),[nguồntácgiả](https://github.com/heechul/memguard).
KhôngcàiDKMS/patchkernel/ghiMSR/đổiquạt/đổiSecureBoot. Moduleko chỉởtrialroot.
