"""Select all verified ACK treatment runs and full Qwen hybrid cohort; retain trials/controls."""
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def record(destination, source, scope):
    files = [{"file": str(p.relative_to(destination)), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
             for p in sorted(destination.rglob("*")) if p.is_file()]
    (destination / "promotion.json").write_text(json.dumps({
        "promoted_at": datetime.now().astimezone().isoformat(), "source": str(source.relative_to(ROOT)),
        "scope": scope, "selection": "All treatment runs/IDs, no filtering or replacement of failed trials.",
        "files": files}, indent=2))


def main():
    source = ROOT / "results/trial/exp2/ack_during_clone_20261026"
    dest = ROOT / "results/official/exp2/ack_during_clone"
    assert not dest.exists(), dest
    assert json.loads((source / "session/conditions.json").read_text())["clock_ok"]
    frame = pd.read_csv(source / "treatment/rounds.csv")
    checks = ["alert_at_100", "redirected_at_paper_pkt", "no_loss", "no_rst", "same_ip_mac",
              "no_extra_hop", "size_unchanged", "no_server_retrans"]
    assert len(frame) == 3 and (frame.n == 125).all() and frame[checks].all().all()
    dest.mkdir(parents=True)
    for rep in [1, 2, 3]:
        shutil.copytree(source / f"treatment/blocking_r{rep}", dest / f"blocking_ack_r{rep}")
    for name in ["experiment.json", "comparison.json"]:
        shutil.copy2(source / name, dest / name)
    shutil.copy2(source / "session/conditions.json", dest / "conditions.json")
    subprocess.run([sys.executable, "-m", "rcd.netexp.analyze_exp2", "--root", str(dest)], cwd=ROOT, check=True)
    (dest / "README.md").write_text("""# Exp2 cải tiến chính — ACK trong lúc chờ cold clone

Chọn cả ba treatment của [trial](../../../trial/exp2/ack_during_clone_20261026/README.md).
Ba control cùng image/config blocking gốc tại trial/control; không trộn cohort WSL
hoặc ba lượt mask/repack trước. Promotion chỉ đổi tên thư mục blocking_rN thành
blocking_ack_rN; raw/meta/events giữ byte gốc, hash ở promotion.json.

Kỹ thuật ngoài bài: khi clone chưa sẵn sàng, tách ACK thật khỏi clientrequest
đang buffer rồi gửi ACK-only tới victim + IDS. Request payload vẫn chờ clone;
không ACK hộ cho byte client chưa xác nhận, không prewarm/snapshot. Giữ noLLM,
KVM coldboot/CoW/2048MiB/1vCPU, image mask chờ ISO + repack đã chọn trước.

Control4 retrans/lượt → treatment0/lượt, ba cặp; đủ125reply/alert100/cut101,
noRST/IP-MAC-TTL-header giữ nguyên. Boot và blockingpause vẫn ~3.9s; không
tuyên bố ACKsplitting tăng tốcboot hoặc tái lập đường latency phẳng Fig.5.
no_server_retrans là diagnostic bổ sung, không đổi ngưỡng paper. Đích100, hiệnN3.

Runner/campaign chọn mode blocking_ack và root này. Mode blocking vẫn giữ
buffering gốc, không thay dữ liệu baseline. Testhandler và full TCPstack đã kiểm.
""")
    record(dest, source, "Selected improved blocking Exp2; original paper-style buffering remains separate.")

    source = ROOT / "results/trial/exp3/qwen3_full_20261026"
    dest = ROOT / "results/official/exp3/qwen3_fields_sentence_style"
    assert not dest.exists(), dest
    assert json.loads((source / "scoring_coverage_audit.json").read_text())["all_scored"]
    for run in [1, 2]:
        summary = json.loads((source / f"scoring/run{run}/summary.json").read_text())
        improved = summary["models"]["kaggle-vllm__qwen3-8b"]
        faithful = summary["models"]["kaggle-vllm__qwen3-8b__faithful"]
        assert improved["n"] == 1000 and improved["residue_docs"] == 0 and improved["leak"]["mean"] == 0
        assert improved["FC"]["mean"] > faithful["FC"]["mean"]
        assert improved["CC_bert_text_idx"]["mean"] > faithful["CC_bert_text_idx"]["mean"]
        shutil.copytree(source / f"scoring/run{run}", dest / f"run{run}")
    for name in ["experiment.json", "scoring_build.json", "scoring_coverage_audit.json", "processing_manifest.json",
                 "coverage_audit.json", "comparison.csv", "comparison_mean.csv", "paired_deltas.csv", "field_audit.json"]:
        shutil.copy2(source / name, dest / name)
    subprocess.run([sys.executable, "-m", "rcd.honeydata.plot", "--summary",
                    str(dest / "run1/summary.json"), str(dest / "run2/summary.json"),
                    "--out", str(dest / "fig6.png"), "--title",
                    "Exp3 improved hybrid pipeline + Faker control (gray: reported paper values)"], cwd=ROOT, check=True)
    (dest / "README.md").write_text("""# Qwen3-8B — cohort cải tiến bổ sung, 2×1000

Chọn Qwenhybrid từ [trial đầy đủ](../../../trial/exp3/qwen3_full_20261026/README.md).
Qwen là model ngoài paper; không có số Qwen trong Fig.6 để gọi tái lập cùngmodel.
Faithful và năm control chấm cùng runtime giữ cạnh hybrid để audit, không chọn
faithful làm giải pháp đạtpaper vì FCthấp/residuecao. Baselinev2 và cohort
Llama/gpt trước giữ riêng. Mọi1000ID/run retained, kiểm thêm900ID ngoài pilot.

Kỹ thuật ngoài bài: promptJSONfields, parserrepair, exacttemplate renderer,
typedFakerfallback và sentence-style đã khóa từ pilot cũ; không thay metric,
splitter hay encoder. Tỷ lệ model94.38/94.26%, còn lại fallback; không gọi LLMthuần.

TB hai run: hybridFC0.986380/CC0.945884/SS_doc0.925162,0residue/overlap;
faithful0.733350/0.914873/0.942107,845/862doc cònplaceholder. SSgiảm0.016945,
không che tradeoff. Faker-style0.990568/0.950698/0.929181 ngang/hơn; chưa có
ưu thế LLM. PHONEunique chỉ9.55/9.25% trên2000field/run; macro không chứng
minh đa dạng/nghĩa/đánh lừa attacker. Nguồn/hash/coverage/paired và fieldaudit đi kèm.

Chọn làm cohortQwenhybrid chính để so sánh pipeline, không chọn constrainedJSONpilot.
Generation, rawlogs và mọi lỗi/schema/fallback giữ tại trial; promotionhash kiểm
tất cả file đã copy. Fakerfilelặp là một control deterministic, không hai replicate.
""")
    record(dest, source, "Selected full Qwen hybrid cohort; faithful/other models retained only as paired controls.")


if __name__ == "__main__":
    main()
