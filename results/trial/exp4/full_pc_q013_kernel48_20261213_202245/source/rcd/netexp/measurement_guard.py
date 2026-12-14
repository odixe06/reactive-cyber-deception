"""Operational temperature admission/abort checks, separate from scientific metrics."""
import json
import time


def check_temperature(run, sensor, limit_c, phase):
    try:
        measured_c = int(sensor.read_text()) / 1000
        reason = "temperature_limit" if measured_c > limit_c else None
    except (AttributeError, OSError, ValueError):
        measured_c, reason = None, "temperature_sensor_unavailable"
    if reason is None:
        return False
    (run / "environment_invalid.json").write_text(json.dumps({
        "reason": reason, "recorded_at": time.time(), "measured_c": measured_c,
        "limit_c": limit_c, "phase": phase, "sensor": str(sensor),
        "included_in_official_N": False,
    }, indent=2) + "\n")
    return True


def wait_until_cool(sensor, policy, receipt):
    start = time.monotonic()
    below_since = None
    while True:
        now = time.monotonic()
        try:
            current = int(sensor.read_text()) / 1000
        except (AttributeError, OSError, ValueError):
            receipt.write_text(json.dumps({"status": "sensor_unavailable", "sensor": str(sensor)}) + "\n")
            return False
        below_since = (now if below_since is None else below_since) if current <= policy["resume_cpu_package_c"] else None
        ready = below_since is not None and now - below_since >= policy["cool_stable_seconds"]
        expired = now - start >= policy["cool_timeout_seconds"]
        receipt.write_text(json.dumps({"status": "ready" if ready else "expired" if expired else "waiting",
                                       "measured_c": current, "elapsed_s": now-start,
                                       "stable_s": now-below_since if below_since is not None else 0,
                                       "sensor": str(sensor)}, indent=2) + "\n")
        if ready or expired:
            return ready
        time.sleep(1)
