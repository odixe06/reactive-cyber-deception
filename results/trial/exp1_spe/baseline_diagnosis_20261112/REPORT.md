# Chẩn đoán B1 H2 — 2026-11-12

**Đã quan sát trực tiếp actualMSS1448→524 sau CRIU, giữ524 tới cuối phiên.
Throughput B1 25,138 so control49,733Mbit/s, giảm49,453%.**
Phiên vẫn tiếp tục/RST0; điều này không có nghĩa giữ nguyênhiệunăng.

Job `rcd-exp1-spe-h2-diagnosis-20261112` succeeded16:51:20 UTC+7/exit0/marker.
2/2raw hợp lệ, [audit43checks](post_completion_audit.json),76artifactSHA,
72frozenSHA;3containersstopped/OOMfalse. [Protocol](protocol.json).
Observer ápđều2nhánh; đây làtrialN1, không nhập baselinefresh20.

![MSS, throughput vàqueue theo thời gian](tcp_diagnosis.png)

[PDF](tcp_diagnosis.pdf), [socketCSV](socket_summary.csv),
[queueCSV](queue_summary.csv), [Th1s](throughput_1s.csv).
Control tronghình aligned theooffsettừworkloadstart;
metricprimary dùngoffsettừTCPflowstart nhưanalyzerđãkhóa.

## Bằng chứng socket và throughput

| Quan sát | Control | B1 trướcCRIU | B1 sauCRIU |
|---|---:|---:|---:|
| ActualMSS | 1448 (507sample) | 1448 (55sample) | **524 (451sample)** |
| PMTU | 1500 | 1500 | 1500 |
| Thprimary20s | 49,733Mbit/s | — | **25,138Mbit/s** |
| RTTmedianprimary | 177,252ms | — | 164,937ms |
| Modepayloadpost tạiattacker | 1448 | — | 524 |

ActualMSS trong`ss` khác với `advmss1460` hoặc MSSclamp1460 màCRIUlog báo.
Socket honey xuất hiện0,066s sauhandover; mọi451sample ESTAB tới51,239s đều524.
Không có thayMTU/route/shaper/MSS haymoduleF trongprobe.

Trong5–20s, median cwnd/RTT củaB1≈993,5packet/165,911ms;
median từngsample `cwnd×MSS×8/RTT`≈25,327Mbit/s, khớpTh25,167Mbit/s
ởđoạnnày. Controlmodel≈50,304 soTh49,733Mbit/s.
Điều này hỗ trợ giới hạnflightbytes/cwnd ởsocket524, khôngchỉoverheadheader.
Không cô lập được chính xác vì saoTCP_REPAIR tạo/cacheMSS524 hoặc vì sao
smoke trước tự trở1448 sau<1s. Không tự gán là lỗi duy nhất của kernel/CRIU.

## Queue và retrans: tap không phải toàn đường truyền

Returnpath TBF52Mbit + netem150ms/limit1000packet.
Với524bytepayload, cần nhiều packet hơn để giữ cùngbyteflight;
backlog gần1000 ở0,180s sauhandover, dropped tăng645→1567→1959.
Cuốiphiên dropped3734 ởB1 so235control; hai qdisc in cùngcounter,
**không cộng hai lần parent+child**.

Mô hình đơn giản `1000×524×8/0,15≈27,95Mbit/s` cho thấypacketlimit cóthể
giới hạnpayload thấp hơn52Mbit/s; khôngphảiước lượngcausalchínhxác vìqueue/
ACK/cwnd/overhead biếnthiên. Quan sátB1 giữ524,queuepressurevàcwndphùhợp
giải thíchTh≈25Mbit/s. N1khôngđủđịnhlượngđónggóp riêngtừngkhâu.

`ss` cuối socket honey ghi bytes_retrans1645258, retrans0/3144;
socketcontrol ghi340280byte/retrans0/235. Counterhoney đượcreset lúc restore,
không coi là cùng cửa sổ20s hoặc so trực tiếpphầntrămtừcác số này.
PCAPattacker vẫn0byteoverlap ởcửa sổprimary: các retrans có thể bù packet
đãdroptrướctap, nên receiver chỉthấymỗi byte một lần.
**0%retransquan sát tại attacker không chứng minh server không retrans.**
Lỗi highwater cũ vẫnđượcsửađúng: out-of-order không tự làduplicatebyte.

## Netfilter và ứng dụng

Sauworkload,victim giữ2CRIU DROP rules,counter0; honey không córules.
Giải thích lỗi deleteiptables ởrestore khácnamespace; không córulehoney
trongsnapshot đểquy nó lànguồnchặnpath đangphục vụ.
GiữB1nguyêntrạng,khôngtựdisableTCP-lock hoặcđổimigrateflags.

H2B1completed690/706started so control1330/1346,failed/errored/timeout0;
16request đangdởmỗi nhánh khi hết58sbenchmark. TCPsessiontiếptục51,28s
sauhandover,RST0,CRIUdump48ms+restore42ms=90ms,khôngphảitotalpause.
KSprimaryD0,212, SciPyreferencep≈3,00×10⁻¹⁰; empiricalp/detection=N/A
vì1control,**khôngKSgate**. Khôngđổi sampling đểlấypgầnpaper.

## Chạy lại baseline

Userchọn cùngNExp1: **20/ô → 3protocol×2arm×20=120fresh**.
B1 khôngobserver; giữcurrentworkload/profile/config/MSS/queue nguyên;
giữmọiThfail/migrationfail/RST/KSoutcome,khôngretrytớipass.
KS D/p/detectionmôtả,reportmean±sampleSD/N/failures.
[Protocol120](../../../../experiments/exp1_spe/baseline_protocol.json),
[launcher](../../../../experiments/exp1_spe/baseline_campaign.py).
Trạngthái/root/job mới ở [handover](../../../../docs/operation/handover.md).
