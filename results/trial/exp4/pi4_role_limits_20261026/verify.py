"""Validate role limits without starting the RCD stack or exposing Compose env."""
import json
import subprocess
from pathlib import Path

root=Path(__file__).resolve().parent
command=['docker','compose','-f','compose.yaml','-f',str(root/'compose.controller-role.yaml'),'config','--format','json']
config=json.loads(subprocess.check_output(command,text=True))
fields=['cpuset','cpu_period','cpu_quota','mem_limit','memswap_limit']
resources={name:{k:s[k] for k in fields if k in s} for name,s in config['services'].items() if name in ['controller','lab','ids']}
assert resources['controller']['cpu_quota']==40000
assert int(resources['controller']['mem_limit'])==4*2**30
assert int(resources['controller']['memswap_limit'])==4*2**30
assert resources['controller']['cpuset']=='8-11'
(root/'compose_resources.json').write_text(json.dumps(resources,indent=2))
probe="""import json,os
from pathlib import Path
print(json.dumps({'affinity':sorted(os.sched_getaffinity(0)), 'cpu_max':Path('/sys/fs/cgroup/cpu.max').read_text().strip(),'memory_max':Path('/sys/fs/cgroup/memory.max').read_text().strip(),'swap_max':Path('/sys/fs/cgroup/memory.swap.max').read_text().strip()}))"""
output=subprocess.check_output(['docker','run','--rm','--name','rcd-pi4-role-probe','--cpuset-cpus=8-11','--cpu-period=10000','--cpu-quota=40000','--memory=4g','--memory-swap=4g','--entrypoint=python','rcd/controller:dev','-c',probe],text=True)
actual=json.loads(output)
assert actual=={'affinity':[8,9,10,11],'cpu_max':'40000 10000','memory_max':str(4*2**30),'swap_max':'0'},actual
(root/'runtime_probe.json').write_text(json.dumps({'actual':actual,'scope':'Ephemeral controller-image cgroup probe; no Ryu traffic or full Exp4 measurement.'},indent=2))
(root/'host_cpu_topology.txt').write_text(subprocess.check_output(['lscpu','-e=CPU,CORE,SOCKET,MAXMHZ'],text=True))
print('Compose limits verified; runtime cgroup probe PASS; ephemeral container removed.')
