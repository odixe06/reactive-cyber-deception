# Baseline bài gốc tái dựng — official mới

**Dừng23:34:50 do timeout/harness**, chỉ1controlhoàntất+1baselinepartial.
Useryêucầuchạylại saufix; giữrootnàylàbằngchứngsựcố, khôngnhậpNbalanced
củarootmới. [Sựcố/protocolkhôiphục](../../../../docs/analysis/exp1-baseline-recovery-20261105.md).

Fresh campaign, không nhập pilot/screening/raw cũ. TCPcore tác giả hash-verified
+adapter/cấu hình theo paper đã kiểm; không T/H/L/clock cải tiến.
Protocol: experiments/exp1/baseline_protocol.json, frozen cùng source.

Primary120run=one/two/seq×nosat/sat×20. Thêm120matchedno-redirect controls và
40echo/probe-controls. Tổng280run=14run/block×20block. Mỗi cặp ghép trong cùng
block/boot. Primary giữ payload gốc250request/client; replyxonggửitiếp.
Echo-ID supplementary áp giống cácnhánh sau. Chạy benchmark tuần tự.

ControllerCPU2/2GiB; labCPU4–7/6GiB; IDSCPU4–7/1GiB; không đổi governor/C-state/NTP.
Image/ruleby_dst100/60separateSID/ICMP30nguồn2000request/s56byte giữ nguyên.
Source/config/images/boot trongmanifest; allocation/study/RTT/app/PCAP/logs/
integrity từngrun. Failuremethod/detector vẫn official; khôngredirect không tính
stealthsuccess. Mean±SD/N tại run, hai attacker không tăngN. Không thay lượt xấu
bằng trial. Full/ablation cải tiến chưa chốt; đây chỉ baseline vàđối chứng.

Runner: python -m experiments.exp1.run --stage baseline_campaign --out results/official/exp1/paper_baseline_20261105
