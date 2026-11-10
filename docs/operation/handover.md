# Bàn giao — 2026-11-10 continuation

User yêu cầu tiếp tục baseline cùng cấu hình/điều kiện;đãchấp nhận so IRQaffinity
phân bố qua boot. Không claim chứngminh per-deviceequivalence legacy.

- Parent `results/official/exp1/paper_baseline_kernel43_3600_20261110`:
 260finalized/252balanced18block;partial19giữraw,khôngnhậpNbalanced.
- Newroot `results/official/exp1/paper_baseline_kernel43_3600_resume_20261110`:
 first19,last20,28newplanned;prelaunchPASS CPU/RAM/IRQdistribution/partition/
 budget/images/all16policy/kernel/Python/packages/sourceengine. Onlyrun.py
 orchestrationopt-inchanged;283testsPASS. CurrentIRQidentitysaved.
- Strictwithin-bootIRQdriftcheckgiữ;no retryoperational/harness;methodfailuresgiữ.
- Chuẩn bịpush rồi launchjob `rcd-exp1-baseline28-resume-20261110` bằng
 codex-long-jobsqueue/sleepinhibit/taskset8–15. Khôngmodelpoll/sửafrozensource.

Completionaudit28mới và252parent,nguồngốchai bootbáoriêng,cùngmetric.
Không dùngaudit_stage20 trênrootmới(missingrep1–18),kiểmcontinuationreceipt.
Sauđủ280 mới báo hoàn tất;full/noH/noL+Clockcònchờpilot,khôngtựmở.
Không cầnlệnhtay;profile3,6GHz/rootexclusive/RAM9noswap/WARNING30giữ.
Khôngđọcarchive,khôngxóaraw,khôngđụngthayđổiGitcósẵnngoàiphạmvi.
