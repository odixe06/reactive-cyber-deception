"""Separate publisher-to-frontend echo wait from return-path delay, same TSval."""
import json
from pathlib import Path

import numpy as np

from rcd.netexp.analyze_exp1_tls import read_flow
from scripts.run_mqtt_nodelay_20261027 import ARMS, ROOT


def main():
    for arm in ARMS:
        root=ROOT/f"{arm}_20261027"
        primary={row["rep"]:row["primary"] for row in json.loads((root/"comparison.json").read_text())["rows"]}
        rows=[]
        for run in sorted(root.glob("*/mqtt_r*")):
            if not (run/"meta.json").exists():
                continue
            number=int(run.name.split("_r")[1]);rep=number if run.parent.name=="redirect" else (number+1)//2
            if rep not in primary:
                continue
            attacker=read_flow(run/"a1.pcap",1883);front=read_flow(run/"front.pcap",1883)
            resolution=attacker.attrs["timestamp_resolution"]
            assert resolution==front.attrs["timestamp_resolution"]
            lo=attacker.t.min()+primary[rep]["r_s"]
            sent=attacker[attacker.c2s & attacker.tsval.notna()].drop_duplicates("tsval")
            sent=sent[["tsval","t_ticks"]].rename(columns={"tsval":"value","t_ticks":"sent"})
            def echo(data,name):
                return data[(~data.c2s)&data.tsecr.notna()].drop_duplicates("tsecr")[["tsecr","t_ticks","t"]].rename(
                    columns={"tsecr":"value","t_ticks":name,"t":name+"_wall"})
            echoes=echo(attacker,"arrival")
            echoes=echoes[(echoes.arrival_wall>=lo)&(echoes.arrival_wall<=lo+20)]
            matched=echoes.merge(echo(front,"frontend"),on="value").merge(sent,on="value")
            def quantiles(values):
                return dict(zip(["p01","p50","p99"],map(float,np.quantile(values,[.01,.5,.99]))))
            wait=(matched.frontend-matched.sent).to_numpy(np.int64)/resolution*1000
            path=(matched.arrival-matched.frontend).to_numpy(np.int64)/resolution*1000
            rtt=(matched.arrival-matched.sent).to_numpy(np.int64)/resolution*1000
            rows.append({"run":str(run.relative_to(root)),"rep":rep,"samples":len(matched),
                "matched_echo_fraction":len(matched)/len(echoes),
                "publisher_to_frontend_echo_ms":quantiles(wait),"frontend_to_attacker_ms":quantiles(path),
                "timestamp_echo_rtt_ms":quantiles(rtt),
                "identity_max_error_ms":float(np.max(np.abs(rtt-wait-path)))})
        (root/"ack_decomposition.json").write_text(json.dumps({"note":"Supplemental: same first-echo TSval, r rounded10ms. Publisher-to-frontend includes uplink traversal and ACK policy; not pure delayed-ACK timer. Return path measured separately; no primary changes.","rows":rows},indent=2))
        print(arm,[(row["run"],row["publisher_to_frontend_echo_ms"]["p50"],row["frontend_to_attacker_ms"]["p50"]) for row in rows],flush=True)


if __name__=="__main__":
    main()
