#!/usr/bin/env python3
"""B1 topology with exactly the same content client/overlay as the F application suite."""
import exp1_spe_content as content
import exp1_tls as direct

direct.start_services = content.start_with_overlay
direct.workload = content.content_workload

if __name__ == '__main__':
    direct.main()
