#!/usr/bin/env python3
"""B1 topology with the same persistent SSH file-read client as F/D."""
import exp1_spe_ssh_content as content
import exp1_tls as direct

direct.start_services = content.content.start_with_overlay
direct.workload = content.ssh_workload

if __name__ == '__main__':
    direct.main()
