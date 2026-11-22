"""Audit a finished Exp4 campaign and render the baseline report."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from experiments.exp4.run import ROOT, digests, read


def audit(root, manifest):
    expected = manifest["protocol"]["repetitions_per_condition"]
    runs = {(name, rep): root / f"one_{name}_r{rep}" for rep, name, _ in manifest["plan"]}
    planned = {(name, rep) for name in ("nosat", "sat") for rep in range(1, expected + 1)}
    if set(runs) != planned or read(root / "audit.json")["status"] != "PASS":
        raise ValueError("Incomplete Exp4 campaign")
    source_paths = [root / "source" / path for path in manifest["source_sha256"]]
    frozen = {str((ROOT / path).relative_to(root / "source")): digest
              for path, digest in digests(source_paths).items()}
    if frozen != manifest["source_sha256"]:
        raise ValueError("Frozen source hashes differ from the campaign manifest")
    policy = read(root / "source/experiments/exp1/host_policy.json")
    records = []
    artifact_count = 0
    for run in runs.values():
        receipt = read(run / "admitted.json")
        hashes = receipt["raw_sha256"]
        if digests([ROOT / path for path in hashes]) != hashes:
            raise ValueError(f"Raw data hash mismatch for {run.name}")
        for phase in ("before_workload", "after_workload"):
            if (read(run / f"host_policy_{phase}.json") != policy
                    or read(run / f"cpu_lock_{phase}.json") != manifest["cpu_lock"]):
                raise ValueError(f"Host profile drift in {run.name} ({phase})")
            allocation = read(run / f"allocation_{phase}.json")
            if {name: config["image"] for name, config in allocation.items()} != manifest["images"]:
                raise ValueError(f"Container image drift in {run.name} ({phase})")
        if not (read(run / "outcome.json")["completed"] and read(run / "housekeeping_load.json")["within_limit"]
                and read(run / "thermal_admission.json")["status"] == "ready"
                and read(run / "housekeeping_admission.json")["status"] == "ready"):
            raise ValueError(f"Operational guard mismatch in {run.name}")
        artifact_count += len(hashes)
        records.append(receipt["metrics"])
    rounds = pd.DataFrame(records)
    pd.testing.assert_frame_equal(rounds, pd.read_csv(root / "rounds.csv"), check_dtype=False)
    return runs, rounds, artifact_count


def plot(root, runs, quota_fraction):
    frames = []
    for (name, rep), run in runs.items():
        rtt = pd.read_csv(run / "rtt_a1.csv")
        rtt = rtt.loc[rtt.i > 0].sort_values("t_send")
        samples = pd.read_csv(run / "controller/samples.csv").sort_values("t")
        joined = pd.merge_asof(rtt, samples, left_on="t_send", right_on="t", direction="nearest")
        joined["env"] = name
        joined["ryu_cpu_quota"] = joined["proc_cpu_pct"] / quota_fraction
        frames.append(joined)
    packets = pd.concat(frames)
    figure, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharex=True)
    for ax, (column, unit) in zip(axes, (("rtt_ms", "RTT (ms)"), ("proc_rss_mb", "RSS Ryu (MiB)"),
                                         ("ryu_cpu_quota", "CPU Ryu (% quota)"))):
        for name, label, color in (("nosat", "Normal", "#12619a"), ("sat", "Saturated", "#b94032")):
            values = packets.loc[packets.env == name].groupby("i")[column].agg(["mean", "std"])
            ax.plot(values.index, values["mean"], color=color, label=label)
            ax.fill_between(values.index.to_numpy(), (values["mean"] - values["std"]).to_numpy(),
                            (values["mean"] + values["std"]).to_numpy(), color=color, alpha=0.14)
        ax.axvline(100, color="#515762", lw=1, ls="--")
        ax.set(xlabel="Yêu cầu TCP", ylabel=unit, xlim=(1, 120))
    axes[0].legend(loc="upper left")
    figure.tight_layout()
    figure.savefig(root / "fig8_pc_baseline.png", dpi=180)
    plt.close(figure)


def make_report(root):
    manifest = read(root / "manifest.json")
    runs, rounds, artifact_count = audit(root, manifest)
    quota = manifest["quota_us"] / manifest["protocol"]["cfs_period_us"]
    rate = next(pps for _, name, pps in manifest["plan"] if name == "sat")
    groups = [rounds.loc[rounds.env == name] for name in ("nosat", "sat")]
    details = [
        "# Exp4 — baseline PC theo §4.5", "",
        f"Quota Ryu {quota:.2f} core Intel, RAM 4 GiB, CPU2 trần 3,6 GHz.",
        f"Saturated dùng {rate} ICMP request/s. Mỗi lượt gửi 120 yêu cầu TCP.",
        f"Đã kiểm {len(runs)} lượt, {artifact_count} SHA raw, image và guard trước/sau.", "",
        "| Phép đo | Normal | Saturated |", "|---|---:|---:|",
    ]
    for column, label in (("rtt_mean_ms", "RTT trung bình theo lượt (ms)"),
                          ("rtt_p99_ms", "RTT p99 theo lượt (ms)"), ("ryu_rss_peak_mib", "Đỉnh RSS Ryu (MiB)"),
                          ("ryu_cpu_pct_of_quota", "CPU Ryu (% quota)"),
                          ("controller_cgroup_peak_mib", "Đỉnh RAM cgroup (MiB)"),
                          ("controller_cgroup_cpu_pct_of_quota", "CPU cgroup (% quota)"),
                          ("actual_icmp_request_pps", "Tốc độ ICMP đạt (request/s)")):
        values = [f"{g[column].mean():.2f} ± {g[column].std():.2f} (N={g[column].count()})"
                  if g[column].count() else "N/A" for g in groups]
        details.append(f"| {label} | {values[0]} | {values[1]} |")
    for column, label in (("all_replies", "Đủ 120 phản hồi"), ("trigger_at_100", "Đúng mốc 100"),
                          ("redirected", "Chuyển tuyến"), ("no_rst", "Không thấy RST")):
        details.append(f"| {label} | {groups[0][column].sum()}/{len(groups[0])} | "
                       f"{groups[1][column].sum()}/{len(groups[1])} |")
    details += ["", "Số đo dạng trung bình ± SD mẫu. Mỗi lượt là một quan sát.",
                "Bài gốc dùng hai Raspberry Pi 4 trên LAN và chưa công bố phạm vi CPU/RAM,",
                "mẫu số CPU hoặc offered rate. Profile x86 dùng quota ước lượng từ Geekbench.",
                "[Bài gốc, §4.5](../../../../1-s2.0-S138912862600215X-main.pdf#page=13).", "",
                "[Biểu đồ theo yêu cầu TCP](fig8_pc_baseline.png) vẽ trung bình và ±1 SD.",
                "[Bảng lượt](rounds.csv) · [Tổng hợp](aggregate.csv) · [Manifest](manifest.json).", ""]
    plot(root, runs, quota)
    (root / "REPORT.md").write_text("\n".join(details))
    (root / "report_audit.json").write_text(json.dumps({"status": "PASS", "runs": len(runs),
         "raw_sha256_verified": artifact_count, "source_sha256_verified": len(manifest["source_sha256"])}, indent=2) + "\n")
    print("EXP4_REPORT_COMPLETE")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    make_report(parser.parse_args().root.resolve())
