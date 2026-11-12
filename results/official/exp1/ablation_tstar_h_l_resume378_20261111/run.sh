#!/usr/bin/env bash
set -euo pipefail
cd /home/odixe/project/reactive-cyber-deception
trap 'docker stop rcd-controller rcd-ids rcd-lab >/dev/null 2>&1' EXIT
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -u results/official/exp1/ablation_tstar_h_l_resume378_20261111/preflight.py
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -u -m experiments.exp1.run --stage ablation_campaign --continue-from results/official/exp1/ablation_tstar_h_l_resume462_20261111 --out results/official/exp1/ablation_tstar_h_l_resume378_20261111 --stop-on-operational-anomaly
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -u results/official/exp1/ablation_tstar_h_l_resume378_20261111/verify_artifacts.py
