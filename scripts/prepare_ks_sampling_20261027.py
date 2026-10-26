"""Freeze arrays from existing captures for the preregistered KS sampling audit."""
import hashlib
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import scipy

from rcd.netexp.analyze_exp1_tls import SERVER_PORT, read_flow

OUT = Path("results/trial/exp1_tls/ks_sampling_20261027")
ARMS = ["packet_baseline", "single_segment", "packet_return", "single_segment_return",
        "mqtt_nagle_control", "mqtt_nodelay"]


def arrays(flow):
    return {"t": flow.t.to_numpy(float), "ticks": flow.t_ticks.to_numpy(np.int64),
            "c2s": flow.c2s.to_numpy(bool), "length": flow.len.to_numpy(np.int32)}


def empty():
    return {"t": np.array([],float), "ticks": np.array([],np.int64),
            "c2s": np.array([],bool), "length": np.array([],np.int32)}


def main():
    (OUT/"raw").mkdir(parents=True,exist_ok=True)
    manifest={"prepared_at":datetime.now().astimezone().isoformat(), "scipy":scipy.__version__,
              "numpy":np.__version__, "loader_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "note":"No packet filtering beyond longest TCP connection/port, same as primary; server union is supplemental, not a continuous victim tap.","runs":{}}
    for arm in ARMS:
        root=Path("results/trial/exp1_tls")/f"{arm}_20261027"
        for run in sorted(root.glob("*/*_r*")):
            if not (run/"meta.json").exists():
                continue
            metadata=json.loads((run/"meta.json").read_text());proto=metadata["proto"]
            key=f"{arm}__{run.parent.name}__{run.name}"
            points={};inputs={};info={};ports={};resolution=None
            for name,file in [("attacker","a1.pcap"),("frontend","front.pcap"),
                              ("victim_only","h1.pcap"),("honey_only","h2.pcap")]:
                path=run/file
                if not path.exists():
                    points[name]=empty();info[name]={"packets":0,"reason":"No capture"};continue
                with path.open("rb") as fh:
                    inputs[str(path)]={"sha256":hashlib.file_digest(fh,"sha256").hexdigest(),"bytes":path.stat().st_size}
                if path.stat().st_size<=24:
                    points[name]=empty();info[name]={"packets":0,"reason":"Empty capture header"};continue
                flow=read_flow(path,SERVER_PORT[proto]);points[name]=arrays(flow)
                res=flow.attrs["timestamp_resolution"]
                if resolution is None: resolution=res
                assert resolution==res,(run,name)
                ports[name]=int(flow.cport.iloc[0])
                info[name]={"packets":len(flow),"client_port":ports[name]}
            assert len(points["attacker"]["t"]),run
            private_ports={ports[p] for p in ("victim_only","honey_only") if p in ports}
            if len(private_ports)>1:
                points["server_union"]=empty();info["server_union"]={"packets":0,"reason":"Private client ports disagree; do not merge flows"}
            else:
                combined={k:np.concatenate([points[p][k] for p in ("victim_only","honey_only")]) for k in empty()}
                order=np.argsort(combined["ticks"],kind="stable")
                points["server_union"]={k:v[order] for k,v in combined.items()}
                info["server_union"]={"packets":len(order),"note":"Chronological union, no deduplication/padding"}
            cache=OUT/"raw"/f"{key}.npz"
            np.savez(cache,**{f"{point}__{k}":v for point,data in points.items() for k,v in data.items()})
            origin=float(points["attacker"]["t"].min())
            event=None
            if run.parent.name=="redirect":
                import csv
                with (run/"controller/events.csv").open() as fh:
                    event=next(float(row["t"]) for row in csv.DictReader(fh) if row["event"]=="handover_done")
            manifest["runs"][key]={"run":str(run),"arm":arm,"phase":run.parent.name,"proto":proto,
                "number":int(run.name.split("_r")[1]),"origin":origin,"event":event,
                "resolution":resolution,"cache":str(cache),"points":info,"inputs":inputs}
            print("prepared",key,info["attacker"]["packets"],flush=True)
    (OUT/"input_manifest.json").write_text(json.dumps(manifest,indent=2))
    print("Runs",len(manifest["runs"]),flush=True)


if __name__=="__main__":
    main()
