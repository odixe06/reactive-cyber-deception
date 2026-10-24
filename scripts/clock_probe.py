"""Wall-clock steps: time.time() against time.monotonic() every 50 ms (2026-10-23: WSL's clock stepped
+2.6-2.9 s every ~35 s under experiment load with clocksource tsc).

    python scripts/clock_probe.py [seconds]
"""
import sys
import time

t_end = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 120)
off0 = prev = time.time() - time.monotonic()
jumps = []
while time.time() < t_end:
    off = time.time() - time.monotonic()
    if abs(off - prev) > 0.05:
        jumps.append((round(time.time(), 1), round(off - prev, 3)))
    prev = off
    time.sleep(0.05)
print("wall-clock steps (epoch, s):", jumps, "drift total:", round(prev - off0, 3))
