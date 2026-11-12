"""Verify actual container resources and image IDs after every run."""
import json
import subprocess


def verify_allocation(run, expected_images):
    records = json.loads(subprocess.check_output(["docker", "inspect", "rcd-controller", "rcd-lab", "rcd-ids"], text=True))
    expected = {"/rcd-controller": ("2", 2 * 2**30), "/rcd-lab": ("4-7", 6 * 2**30), "/rcd-ids": ("4-7", 2**30)}
    actual = {r["Name"]: {"cpuset": r["HostConfig"]["CpusetCpus"], "memory": r["HostConfig"]["Memory"],
                           "memory_swap": r["HostConfig"]["MemorySwap"],
                           "image": r["Image"]} for r in records}
    (run / "allocation.json").write_text(json.dumps(actual, indent=2) + "\n")
    if any((actual[k]["cpuset"], actual[k]["memory"]) != value for k, value in expected.items()):
        raise RuntimeError(f"Resource allocation changed: {actual}")
    if any(actual[k]["memory_swap"] != value[1] for k,value in expected.items()):
        raise RuntimeError(f"Lab swap is not disabled in container configuration: {actual}")
    if any(actual[k]["image"] != value for k, value in expected_images.items()):
        raise RuntimeError(f"Container image changed: {actual}")
    return records


def verify_startup(run, expected_images, expected_command):
    """Reject a wrong or stopped stack before generating any measured traffic."""
    records = verify_allocation(run, expected_images)
    (run / "allocation_before_workload.json").write_text((run / "allocation.json").read_text())
    states = {r["Name"]: {"running": r["State"]["Running"], "command": r["Config"]["Cmd"]} for r in records}
    (run / "startup.json").write_text(json.dumps(states, indent=2) + "\n")
    if not all(r["running"] for r in states.values()) or states["/rcd-controller"]["command"] != expected_command:
        raise RuntimeError(f"Controller command or service startup differs: {states}")
