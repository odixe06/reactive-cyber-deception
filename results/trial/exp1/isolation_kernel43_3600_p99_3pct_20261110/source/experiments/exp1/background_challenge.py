"""Bounded browser/IDE proxy on host CPUs only; no privileged operations."""
import argparse
import json
import mmap
import multiprocessing as mp
import os
from pathlib import Path
import signal
import time

import psutil

HOST={0,1,8,9,10,11,12,13,14,15}


def cpu_worker(cpu, duty, stop):
    os.sched_setaffinity(0,{cpu})
    # Stagger cores instead of making every CPU burst simultaneously.
    time.sleep(sorted(HOST).index(cpu)*.01)
    value=1
    while not stop.value:
        start=time.monotonic()
        until=start+.1*duty
        while time.monotonic()<until:
            value=(value*1664525+1013904223)&0xffffffff
        time.sleep(max(0,start+.1-time.monotonic()))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--ready',type=Path,required=True)
    ap.add_argument('--seconds',type=float,default=2250)
    args=ap.parse_args()
    protocol=json.loads(Path(__file__).with_name('runtime_robustness_protocol.json').read_text())
    assert set(protocol['challenge_cpu_ids'])==HOST
    assert HOST<=os.sched_getaffinity(0) and not HOST&set(range(2,8))
    os.sched_setaffinity(0,HOST)
    size=protocol['challenge_resident_bytes']
    minimum=protocol['minimum_available_ram_bytes']
    assert psutil.virtual_memory().available>=size+minimum,'Insufficient RAM for bounded challenge'
    # A single shared byte avoids reentering Event/Condition locks in signal handlers.
    stop=mp.RawValue('b',0)
    signal.signal(signal.SIGTERM,lambda *_:setattr(stop,'value',1))
    signal.signal(signal.SIGINT,lambda *_:setattr(stop,'value',1))
    workers=[]
    buffer=mmap.mmap(-1,size)
    try:
        for offset in range(0,size,4096):
            if offset%(64*2**20)==0 and psutil.virtual_memory().available<minimum:
                raise RuntimeError('Challenge allocation stopped: low RAM')
            buffer[offset]=1
        if stop.value:return
        for cpu in sorted(HOST):
            process=mp.Process(target=cpu_worker,args=(cpu,protocol['challenge_cpu_duty_fraction_per_logical_cpu'],stop))
            process.start();workers.append(process)
        args.ready.write_text(json.dumps({'pid':os.getpid(),'cpu_ids':sorted(HOST),
            'worker_pids':[p.pid for p in workers],'resident_bytes_requested':size,
            'resident_bytes_actual':psutil.Process().memory_info().rss,'ready_at':time.time()},indent=2)+'\n')
        deadline=time.monotonic()+args.seconds
        position=0
        while not stop.value and time.monotonic()<deadline:
            time.sleep(.1)
            if psutil.virtual_memory().available<minimum or not all(p.is_alive() for p in workers):
                if stop.value:break
                raise RuntimeError('Challenge stopped: low RAM or missing CPU worker')
            # Slow page touches retain a realistic working set without saturating RAM bandwidth.
            for _ in range(800):
                buffer[position]=(buffer[position]+1)&255
                position=(position+4096)%size
    finally:
        stop.value=1
        for process in workers:
            process.join(timeout=2)
            if process.is_alive():
                process.terminate();process.join(timeout=2)
        buffer.close()


if __name__=='__main__':
    main()
