#!/bin/bash
# Locked two-scenario Exp4 Pi trial: pilot then 6 pairs at 600 and 500 MHz; restores the host on exit.
# Usage from repo root, stack stopped, base lock active: bash experiments/exp4/pi_campaign.sh
# Optional: MHZS="500" PAIRS=10 ARMS="baseline full" (defaults: 600 500, 6, baseline).
set -eu
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
su() { if [ -n "${SUDO_PW:-}" ]; then echo "$SUDO_PW" | sudo -S -p "" "$@"; else sudo "$@"; fi; }
trap 'su bash experiments/exp4/pi_host.sh restore; echo CAMPAIGN_HOST_RESTORED' EXIT
for mhz in ${MHZS:-600 500}; do
  if [ $mhz = 600 ]; then grid="240 260 280 300 320"; else grid="200 220 240 260"; fi
  su bash experiments/exp4/pi_host.sh apply $mhz
  ts=$(date +%Y%m%d_%H%M%S); pilot=results/trial/exp4/pi${mhz}_locked_pilot_$ts
  echo "CAMPAIGN_PILOT $mhz $pilot"
  $PY -B -m experiments.exp4.pi_profile --mhz $mhz --out $pilot --pilot-rates $grid
  rate=$($PY -c "import json;print(json.load(open('$pilot/selection.json'))['selected_icmp_request_pps'])")
  ts=$(date +%Y%m%d_%H%M%S); pairs=results/trial/exp4/pi${mhz}_locked_pairs_$ts
  echo "CAMPAIGN_PAIRS $mhz rate=$rate $pairs"
  $PY -B -m experiments.exp4.pi_profile --mhz $mhz --out $pairs --rate $rate --pairs ${PAIRS:-6} --arms ${ARMS:-baseline}
  echo "CAMPAIGN_DONE $mhz"
done
echo CAMPAIGN_COMPLETE
