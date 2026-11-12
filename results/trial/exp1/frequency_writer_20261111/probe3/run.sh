#!/usr/bin/env bash
set -euo pipefail
cd /home/odixe/project/reactive-cyber-deception
trap 'docker stop rcd-controller rcd-ids rcd-lab >/dev/null 2>&1; cp results/trial/exp1/frequency_writer_20261111/frequency_writes.log results/trial/exp1/frequency_writer_20261111/probe3/trace_after_probe.log' EXIT
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -u -m experiments.exp1.run --stage baseline_diagnosis --out results/trial/exp1/frequency_writer_20261111/probe3/workload --stop-on-operational-anomaly
