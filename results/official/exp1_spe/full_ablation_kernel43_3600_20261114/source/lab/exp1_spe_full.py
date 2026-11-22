#!/usr/bin/env python3
"""Full/ablation primary workload: stable frontend (F) with the baseline client, optional honey content
overlay (D, RCD_HONEY_BLOB=1) and source-IP service ownership (A, RCD_A_MODE=a|noa). O is controller config."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import exp1_spe_content as content
import exp1_tls

content.proxy.workload = exp1_tls.workload  # primary client unchanged; content wrapper only for the overlay hook

if __name__ == "__main__":
    content.proxy.main()
