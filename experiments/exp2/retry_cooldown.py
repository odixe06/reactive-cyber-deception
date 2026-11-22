"""Run Exp2 with a delay between housekeeping exclusions and the next attempt."""

from functools import partial
import json
import time

from experiments.exp2 import run

RETRY_COOLDOWN_SECONDS = 180
MAX_ATTEMPTS_PER_BLOCK = 5


def wait_before_thermal_admission(wait_until_cool, sensor, limits, receipt):
    campaign = receipt.parent
    if campaign.is_relative_to(run.ROOT / "results/official/exp2"):
        exclusions = run.ROOT / "results/trial/exp2/runtime_exclusions" / campaign.name
        latest = max(exclusions.glob("block*_attempt*/exclusion.json"),
                     key=lambda path: path.stat().st_mtime, default=None)
        if latest is not None:
            exclusion = json.loads(latest.read_text())
            remaining = RETRY_COOLDOWN_SECONDS - (time.time() - latest.stat().st_mtime)
            if remaining > 0 and exclusion["reason"].startswith("housekeeping CPU load above limit"):
                print(f"EXP2_RETRY_COOLDOWN rep={exclusion['rep']} attempt={exclusion['attempt']} "
                      f"remaining_s={remaining:.1f}", flush=True)
                time.sleep(remaining)
    return wait_until_cool(sensor, limits, receipt)


if __name__ == "__main__":
    run.wait_until_cool = partial(wait_before_thermal_admission, run.wait_until_cool)
    run.main(max_attempts_per_block=MAX_ATTEMPTS_PER_BLOCK)
