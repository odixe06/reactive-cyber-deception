"""Read DAQ acquisition counters only; absent counters remain unknown."""
import re


def daq_stats(text):
    blocks = text.split('Packet I/O Totals:')
    if len(blocks)==1:
        return {'known': False, 'counters': {}}
    last = blocks[-1].split('===', 1)[0]
    counters = {key.lower(): int(value) for key, value in re.findall(
        r'^\s*(Received|Analyzed|Dropped|Filtered|Outstanding|Injected):\s*(\d+)', last, flags=re.M)}
    return {'known': all(k in counters for k in ['received', 'analyzed', 'dropped']),
            'counters': counters, 'snapshot_blocks': len(blocks)-1}
