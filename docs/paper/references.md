# Tài liệu tham khảo

Danh mục để trích dẫn. Thêm dòng ngay khi dùng nguồn mới. Cột **Đã đọc** cho biết có được trích nội dung hay không; nguồn chỉ đọc
tóm tắt thì cần đọc toàn văn trước khi trích trong bài viết. PDF có sẵn liệt kê ở `references/manifest.json`, không đưa vào git.

## Bài gốc

Beltrán-López, P., Gil Pérez, M., Vasilomanolakis, E., Nespoli, P. **Reactive cyber deception: Stealth-based adaptive redirection to
on-demand honeypots with AI-driven data generation.** Computer Networks 281 (2026) 112203.
[DOI 10.1016/j.comnet.2026.112203](https://doi.org/10.1016/j.comnet.2026.112203). PDF tại repo root.
[Code tác giả](https://github.com/pedrobeltranl/Reacting-through-Deception-TCP-Stealth-Redirection-to-on-demand-Honeypots).

## KS và phát hiện timing (Exp1 mã hóa)

| Trích dẫn | Dùng cho | Đã đọc |
|---|---|---|
| Gianvecchio, S., Wang, H. **Detecting covert timing channels: an entropy-based approach.** Proc. 14th ACM CCS, 2007, pp. 307–316. [DOI 10.1145/1315245.1315284](https://doi.org/10.1145/1315245.1315284) | Điểm KS = max\|S1(x)−S2(x)\| so với lưu lượng hợp lệ; cutoff theo percentile điểm hợp lệ; báo false/true positive | Phần KS và thiết lập đánh giá |
| Gianvecchio, S., Wang, H. **An Entropy-Based Approach to Detecting Covert Timing Channels.** IEEE TDSC 8(6), 2011, pp. 785–797. [DOI 10.1109/TDSC.2010.46](https://doi.org/10.1109/TDSC.2010.46) | Bản tạp chí của bài trên | Chưa đọc toàn văn |
| Phipson, B., Smyth, G. K. **Permutation P-values Should Never Be Zero: Calculating Exact P-values When Permutations Are Randomly Drawn.** Stat. Appl. Genet. Mol. Biol. 9(1), 2010, Article 39. [DOI 10.2202/1544-6115.1585](https://doi.org/10.2202/1544-6115.1585), [arXiv 1603.05766](https://arxiv.org/abs/1603.05766) | p = (b+1)/(m+1) | Công thức trong toàn văn arXiv |
| Chandy, M., Schifano, E. D., Yan, J., Zhang, X. **Nonparametric Block Bootstrap Kolmogorov-Smirnov Goodness-of-Fit Test.** The American Statistician 80(2), 2026, pp. 241–248. [DOI 10.1080/00031305.2025.2588131](https://doi.org/10.1080/00031305.2025.2588131), [arXiv 2511.05733](https://arxiv.org/abs/2511.05733) | Null KS chuẩn giả định độc lập; dữ liệu phụ thuộc chuỗi làm sai p | Chỉ phần tóm tắt |

Giao thức dùng các nguồn này: [`ks_protocol.json`](../../experiments/exp1_spe/ks_protocol.json).

## Honeypot, cô lập, an toàn pipeline

Nội dung và giới hạn so sánh R1–R7: [pipeline-safety](../analysis/pipeline-safety-references-20261027.md#3-nguồn-tham-khảo-và-giá-trị-đối-chứng).

| Mã | Trích dẫn |
|---|---|
| R1 | Fan, Du, Smith-Creasey, Fernández. **HoneyDOC: An Efficient Honeypot Architecture Enabling All-Round Design.** IEEE JSAC 37(3), 2019, pp. 683–697. [DOI 10.1109/JSAC.2019.2894307](https://doi.org/10.1109/JSAC.2019.2894307) |
| R2 | d'Ambrosio, Lista, Perrone, Romano. **SMASH: An SDN-MTD framework for efficient honeypot deployment and insider threat mitigation.** Computer Networks 269, 2025, 111327. [DOI 10.1016/j.comnet.2025.111327](https://doi.org/10.1016/j.comnet.2025.111327) |
| R3 | Acosta, Basak, Kiekintveld, Kamhoua. **Lightweight On-Demand Honeypot Deployment for Cyber Deception.** ICDF2C 2021, xuất bản 2022. [DOI 10.1007/978-3-031-06365-7_18](https://eudl.eu/doi/10.1007/978-3-031-06365-7_18) |
| R4 | Agache et al. **Firecracker: Lightweight Virtualization for Serverless Applications.** NSDI 2020. [USENIX](https://www.usenix.org/conference/nsdi20/presentation/agache) |
| R5 | Debenedetti et al. **AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents.** 2024. [arXiv 2406.13352v3](https://arxiv.org/abs/2406.13352v3) |
| R6 | Debenedetti et al. **Defeating Prompt Injections by Design.** 2025. [arXiv 2503.18813v2](https://arxiv.org/abs/2503.18813v2) |
| R7 | Featonby, M. **Making retries safe with idempotent APIs.** Amazon Builders' Library. [Link](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) |
| — | Farooqui, Singh, Chouhan, Cui. **Dynamic On Demand Decoy Deployment Using MicroVMs.** Bản tác giả 2026, chưa xác minh DOI. [PDF Essex](https://repository.essex.ac.uk/43133/1/On_demand_microVM_based_Deception%20%284%29.pdf) |

## Tài liệu kỹ thuật

[SciPy `ks_2samp`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html),
[Docker resource constraints](https://docs.docker.com/engine/containers/resource_constraints/),
[Linux `tcp(7)`](https://man7.org/linux/man-pages/man7/tcp.7.html),
[`tc-fq(8)`](https://man7.org/linux/man-pages/man8/tc-fq.8.html),
[`tc-tbf(8)`](https://man7.org/linux/man-pages/man8/tc-tbf.8.html),
[Kernel segmentation offloads](https://www.kernel.org/doc/html/latest/networking/segmentation-offloads.html),
[CFS bandwidth control](https://docs.kernel.org/scheduler/sched-bwc.html),
[Raspberry Pi hardware](https://www.raspberrypi.com/documentation/computers/sbcs.html).
