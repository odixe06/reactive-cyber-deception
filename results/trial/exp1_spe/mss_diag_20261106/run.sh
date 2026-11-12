#!/bin/bash
# One B1 H2 redirect; reads the restored socket in the honey and forces an MSS recalculation.
D=results/trial/exp1_spe/mss_diag_20261106
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
$PY -m experiments.exp1_spe.run --protos h2 --seconds 60 --h2-streams 16 --duplex-rate --mqtt-criu-compat --h2-max-requests 100000 \
  --reps 1 --out $D/redirect --config experiments/exp1_spe/baseline/controller.yaml > $D/run.log 2>&1 &
RUN=$!
EV=$D/redirect/h2_r1/controller/events.csv
for i in $(seq 1 240); do grep -q handover_done "$EV" 2>/dev/null && break; sleep 0.5; done
date +%s.%N > $D/t_handover_seen.txt
sleep 8
HONEY=$(docker exec rcd-lab pgrep -f 'mininet:h2' | head -1)
ss_now() { docker exec rcd-lab nsenter -t "$HONEY" -n ss -tin 'sport = :8443' > "$D/ss_$1.txt" 2>&1; }
ss_now before
docker exec rcd-lab nsenter -t "$HONEY" -n ip route show > $D/route_before.txt 2>&1
date +%s.%N > $D/t_mtu_change.txt
docker exec rcd-lab nsenter -t "$HONEY" -n ip route replace 10.0.0.0/24 dev h2-eth0 proto kernel scope link src 10.0.0.1 mtu 1400 > $D/route_change.txt 2>&1
sleep 8
ss_now after
docker exec rcd-lab nsenter -t "$HONEY" -n ip route show > $D/route_after.txt 2>&1
wait $RUN
docker compose stop lab controller ids 2>&1 | tail -1
