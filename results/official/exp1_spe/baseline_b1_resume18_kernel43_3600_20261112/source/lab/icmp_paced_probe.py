"""Two-second loopback wire preflight; diagnostic fixture, never benchmark data."""
import json
import signal
import subprocess
import sys
import time
from pathlib import Path

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
precision = ['--time-stamp-precision=nano'] if '--nano' in sys.argv[2:] else []
capture = subprocess.Popen(['tcpdump', '--immediate-mode', *precision, '-i', 'lo', '-U', '-w', str(out/'loopback.pcap'), 'icmp'],
                           stdout=subprocess.DEVNULL, stderr=(out/'tcpdump.log').open('w'))
sender = None
try:
    time.sleep(.5)
    sender = subprocess.Popen(['python3', '/work/rcd/netexp/icmp_paced.py', '--target', '127.0.0.1',
        '--interval', '.01', '--payload', '56', '--out', str(out/'sender.json')])
    time.sleep(2)
finally:
    if sender and sender.poll() is None:
        sender.send_signal(signal.SIGINT); sender.wait(timeout=5)
    capture.send_signal(signal.SIGINT); capture.wait(timeout=5)
assert sender.returncode == 0
stats = json.loads((out/'sender.json').read_text())
assert 185 <= stats['sent'] <= 215 and stats['ip_bytes'] == 84, stats
print(json.dumps(stats), flush=True)
