"""Restore missing control PCAPs only, lazily reading verified backup chunks."""
import hashlib
import json
import subprocess
import tarfile
from datetime import datetime
from pathlib import Path

ROOT=Path("results/trial/exp1_tls/ks_sampling_20261027")
INDEX=ROOT/"raw/backup_index"
PARTS=ROOT/"raw/backup_parts"
REPO="odixe06/reactive-cyber-deception"
TAG="backup-2026-10-24"


def digest(path):
    with path.open("rb") as fh:return hashlib.file_digest(fh,"sha256").hexdigest()


def main():
    PARTS.mkdir(parents=True,exist_ok=True)
    sums={line.split()[1]:line.split()[0] for line in (INDEX/"SHA256SUMS").read_text().splitlines()}
    for name in ["ASSETS.json","project-files.jsonl"]:
        assert digest(INDEX/name)==sums[name],name
    inventory={x["path"]:x for x in map(json.loads,(INDEX/"project-files.jsonl").read_text().splitlines())}
    eligibility=json.loads((ROOT/"backup_eligibility.json").read_text())
    targets={row["pcap"]:row for row in eligibility if not row["exists"] and row["metadata_matches_backup"]}
    parts=sorted(name for name in sums if name.startswith("project-full.tar.gz.part-"))
    report={"started":datetime.now().astimezone().isoformat(),"release":TAG,"targets":list(targets),
        "chunks":[],"restored":[],"note":"Verified each consumed chunk and each restored file; archive suffix/full gzip CRC not claimed if stopping early."}

    def save():
        (ROOT/"restore_report.json").write_text(json.dumps(report,indent=2))

    def metadata_matches(target):
        for suffix in ["meta.json","controller/events.csv"]:
            p=Path(target).parent/suffix
            assert digest(p)==inventory[str(p)]["sha256"],p

    for target in targets:metadata_matches(target)
    save()

    class PartsReader:
        def __init__(self):self.number=0;self.file=None
        def read(self,size):
            data=[];remaining=size
            while remaining:
                if self.file is None:
                    if self.number==len(parts):break
                    name=parts[self.number];path=PARTS/name
                    if not path.exists():
                        print("download",name,flush=True)
                        subprocess.run(["gh","release","download",TAG,"--repo",REPO,"--dir",str(PARTS),"--pattern",name],check=True)
                    sha=digest(path);assert sha==sums[name],name
                    report["chunks"].append({"name":name,"bytes":path.stat().st_size,"sha256":sha});save()
                    self.file=path.open("rb");self.number+=1
                    print("verified",name,flush=True)
                chunk=self.file.read(remaining)
                if not chunk:self.file.close();self.file=None;continue
                data.append(chunk);remaining-=len(chunk)
            return b"".join(data)
        def close(self):
            if self.file is not None:self.file.close()

    stream=PartsReader()
    try:
        with tarfile.open(fileobj=stream,mode="r|gz") as archive:
            for member in archive:
                name=member.name.removeprefix("./")
                if name not in targets:continue
                target=Path(name);metadata_matches(name)
                expected=targets[name]["expected_pcap_sha256"]
                if target.exists():
                    assert digest(target)==expected,target
                else:
                    assert member.isfile() and member.size==targets[name]["bytes"],name
                    temporary=ROOT/"raw"/(target.parent.name+".restore.pcap")
                    extracted=archive.extractfile(member);assert extracted is not None
                    with extracted,temporary.open("wb") as fh:
                        while chunk:=extracted.read(1024*1024):fh.write(chunk)
                    sha=digest(temporary);assert sha==expected,name
                    metadata_matches(name);assert not target.exists(),name
                    temporary.replace(target)
                report["restored"].append({"path":name,"sha256":expected,"bytes":target.stat().st_size});save()
                print("restored",len(report["restored"]),"/",len(targets),name,flush=True)
                if len(report["restored"])==len(targets):break
        assert len(report["restored"])==len(targets),"Backup did not contain every target"
        report["success"]=True
    finally:
        stream.close();report["finished"]=datetime.now().astimezone().isoformat();save()


if __name__=="__main__":
    main()
