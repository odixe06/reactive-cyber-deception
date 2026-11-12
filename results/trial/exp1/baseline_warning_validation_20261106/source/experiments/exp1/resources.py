"""Verify actual container resources and image IDs after every run."""
import json
import subprocess


def verify_allocation(run, expected_images):
    records = json.loads(subprocess.check_output(["docker", "inspect", "rcd-controller", "rcd-lab", "rcd-ids"], text=True))
    expected = {"/rcd-controller": ("2", 2 * 2**30), "/rcd-lab": ("4-7", 6 * 2**30), "/rcd-ids": ("4-7", 2**30)}
    actual = {r["Name"]: {"cpuset": r["HostConfig"]["CpusetCpus"], "memory": r["HostConfig"]["Memory"],
                           "image": r["Image"]} for r in records}
    (run / "allocation.json").write_text(json.dumps(actual, indent=2) + "\n")
    if any((actual[k]["cpuset"], actual[k]["memory"]) != value for k, value in expected.items()):
        raise RuntimeError(f"Resource allocation changed: {actual}")
    if any(actual[k]["image"] != value for k, value in expected_images.items()):
        raise RuntimeError(f"Container image changed: {actual}")
