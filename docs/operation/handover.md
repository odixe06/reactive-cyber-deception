# Bàn giao — hoàn tất đợt tiếp tục, 2026-10-26T21:46:21+07:00

User yêu cầu đọc CONTEXT và tiếp phiên; Docker đã mở, máy được chạy lâu, hạn
hai giờ cũ không còn hiệu lực. Đợt này hoàn tất scoring còn thiếu, fullpaired
Exp2 và hai cải tiến mạng; không có job dang dở. Không tự suy đã đạt mọi tiêu
chí bài hoặc đủ campaign100.

## Trạng thái đã kiểm

- Hai scorer trên `accanniez` đều COMPLETE, pull exit0, đủsummary/CSV/ID/codehash:
  `rcd-qwen3-full-eval-20261026` (2×1000,7phương án/run,guard35phút),
  `rcd-constrained-eval-20261026` (2×100,9phương án/run,guard20phút).
  Chỉ chấm output cũ, không sinh lại. Source/ledger ở [kaggle-runs](kaggle-runs.md).
- Không còn kernel dự án, watcher, generator hay trialrunner đang chạy.
  RCDlab/IDS/controller đã dừng sau đo; Dockerdaemon giữ nguyên. Không đổi
  credentialglobal/NTP/clocksource; nativeUbuntu7.0.0-38-generic/tsc.
- Ba lô mạng hoàn tất vớiconditionsclock_ok=true: directboot3cặp,
  ICMPba nhánh×3run, ACKsplitting3cặp. Inhibitor chỉ quanh phép đo.
- **80testpass**, gồm handlerACK regression và selectionmode. Diff/hash/link/
  secret/sizeaudit và Git cuối xem session-log/commit; checkpointCONTEXTlocal là
  chỉ mục, AGENTS/CLAUDE cùng rule50%/trướccompact.

## Đã chọn / chưa chọn

1. **Exp2 chính: ACKsplitting + image mask/repack**, official
   `results/official/exp2/ack_during_clone/`, đủ3treatment,3control tại
   `results/trial/exp2/ack_during_clone_20261026/control/`.
   Chỉ ACK thật được tách/forward khi clonewait, payload vẫnbuffer/blocking;
   noLLM/KVM/coldboot/CoW/2048MiB/1vCPU/hai probe giữ.4→0retrans cả3cặp,
   125reply/alert100/cut101/noRST/IP-MAC-TTL-header đạt. Readiness~3.9s,
   không claim bỏ blockingpause. **Runner/campaign modeblocking_ack/rootmới**;
   modeblocking và cohortmask/repack/WSL giữ nguyên, không trộnN.
2. **Qwenhybrid full** đã chọn riêng ở
   `results/official/exp3/qwen3_fields_sentence_style/`:2×1000, pipelinehashcũ,
   FC/CC/SSdoc0.986380/0.945884/0.925162,0residue/overlap, kiểm900ngoài thiết kế.
   FaithfulQwen là control (FC0.733350,845/862doc cònplaceholder), không chọn
   làm phươngán đạtpaper. SSgiảmsofaithful, Fakerngang/hơn, PHONElặp là giới hạn
   công khai; không claim LLMthuần/LLMvượtFaker/realism. Qwen thêm ngoài paper.
3. **ConstrainedJSON khôngchọn**: pilot2×100 đãchấm, LlamaFC/CCgiảm,
   Qwentăngnhỏ nhưng fieldmodelgiảm/diversitygiảm; không cần mởfull theo bằng
   chứng này. Dữliệu `results/trial/exp3/constrained_json_20261026/`.
4. **Directbootfull hợp lệ vẫntrial**:
   `results/trial/exp2/direct_kernel_resumed_20261026/`, readiness4.236→3.553s,
   paired−1.021/−1.028/0.000s, RSS333.47→362.03MiB,4retranscảhai nhánh.
   Không quy retrans cho bootpath; lô cũ bịloại giữ riêng, xem incidents.
5. **ReactiveICMPcache vẫntrial**:
   `results/trial/exp4/reactive_icmp_cache_20261026/`. Đãapply/build/chạy,
   không còn là prototypechưa chạy. Học exactflow/idle30s/mirrorIDS, không
   topologyoracle; ba nhánh baseline/proactive/reactive cùngimage/thứtựxoay.
   ReactiveRTT151.806ms/Δ1.453ms, chức năng3/3; controllerCPUgiảm nhưng
   lab/hostCPUtăngmạnh, achievedrate khác, DAQdropchưa có. Không claim Pi/thấp
   costtoànhost. `resource_and_mirror_audit.json` giữscope/rate/counter/PCAP.

Cơ chế ngoài paper, số liệu/bài học có nơi chính tại [results](../results.md),
[trialmap](../results-trial.md), [lessons](../lessons-learned.md),
[analysis](../analysis/performance-root-causes.md), [deviations](../deviations.md).

## Bước tiếp theo khi tiếp tối ưu

1. ICMP: profile CPU từngprocess trong lab (ping/victim/OVS và phầnkernel)
   bằng matchedrun; scope cho thấy lab chi phối, **chưa chứng minh busywait**.
   Nếu kiểm nguồn phát, giữ payload/rate thật và IDSvisibility, thư mục trial mới.
   Muốn đoDAQdrop phải có counters thật; SIGUSR1exit0 với Snort-q không xuất
   stats trong lô này. PCAPcollector không chứng minh Snort phân tích hết.
2. TLS: KS vẫn mở, công thứcD/tickprecision đã kiểm, control-control cũng fail;
   cần tác giả sampling hoặc thiết kế noisecontrol. BBRprivate restorebindfail
   chưa chứng minh doBBR; publiconlyBBR vẫn proposal, chưa triểnkhai/chạy.
3. Nếu tăngN Exp2, tiếp **rootACK mới/modeblocking_ack**, không trộn ba cohort.
   Full100campaignmạng chưa xong; không tựresume WSLcohort trênnative.
4. Exp3: chất lượng entity/type/diversity còn hạn chế; muốn cải thiện phải
   methodtrial riêng, giữ metric/holdout/Fakercontrol và khai báo ngoài paper.
   Không sinh lại Gemini/Qwen/oldfull hoặc chấm lại cácjob đã đủ nếu không có
   thay đổi có lý do. Scoringfile ở trial/scoring/runN/generations khớp stem
   vớimetric; generationpilot banđầu giữ riêng để không nhầm constrained/control.

## Vận hành / Git / việc tay

Theo yêu cầu user mới: gián đoạn suspend/tắt máy/kết nối ngoài hệthống chỉ ghi
ở [incidents](incidents.md), không gọi là thấtbại kỹthuật. Bug phầnmềm xử lý
trạng thái chưa rõ vẫn là kỹthuật. Không xóa raw hoặc dùng lô thiếu điều kiện.

Hiện không cần user thao tác tay. MởDocker lại nếu cần đo sau reboot; Python
`/home/odixe/Tools/miniconda3/envs/rcd/bin/python`, Kaggleaccountprocessscoped.
`.env`, credentials, agents/instructions/CONTEXT giữ localignored. Source commit `f507c20`, evidence/promotion `25d2791`; commit tài liệu cuối
xem gitlog/status. Khi chốt kiểm origin/main bằng HEAD; không dùng cbb2243
làm trạng thái cuối. Không có runtime cần tiếp quản ngay.
