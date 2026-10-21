#!/bin/bash
# Build the "victim machine image" (paper §3.3, option chosen by the paper) inside rcd-lab:
# Debian 12 genericcloud + corporate SSH/file service, configured once by cloud-init, then frozen.
# Clones are copy-on-write qcow2 overlays of this file.
#   docker exec rcd-lab bash /work/lab/vm/build_golden.sh
set -euo pipefail
IMG=/work/lab/images
VM=/work/lab/vm
KEYS=/work/results/exp1_tls/keys            # same client key as Exp1 (SSH use case)
OUT=$IMG/victim-golden.qcow2
WORK=$(mktemp -d)
mkdir -p "$KEYS"
[ -f "$KEYS/client_key" ] || ssh-keygen -q -t ed25519 -N '' -f "$KEYS/client_key"
[ -f "$KEYS/vm_host_ed25519" ] || ssh-keygen -q -t ed25519 -N '' -f "$KEYS/vm_host_ed25519"

# sensitive corporate files of the victim: first N_DOCS corpus documents; their marked sensitive
# values go to the asset manifest (the "Database" of Fig. 3) used to sanitize them for the LLM
N_DOCS=${N_DOCS:-5}
mkdir -p "$WORK/corp/files" "$IMG/assets"
python3 - "$WORK/corp/files" "$IMG/assets/victim1.json" "$N_DOCS" <<'PY'
import json, sys, pathlib
out, manifest, n = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), int(sys.argv[3])
docs = []
for line in list(open("/work/data/corpus/docs.jsonl"))[:n]:
    d = json.loads(line)
    d["name"] = f"{d['template']}_{d['doc_id']}.txt"
    (out / d["name"]).write_text(d["text"])
    docs.append({k: d[k] for k in ("name", "doc_id", "text", "pii")})
manifest.write_text(json.dumps({"asset": "victim1", "path": "/srv/corp", "docs": docs}, indent=1))
PY
genisoimage -quiet -V CORPDATA -r -J -o "$WORK/corp.iso" "$WORK/corp"

indent() { sed 's/^/      /' "$1"; }
cat > "$WORK/user-data" <<EOF
#cloud-config
hostname: files
manage_etc_hosts: true
ssh_pwauth: false
users:
  - name: corp
    shell: /bin/bash
    ssh_authorized_keys: ["$(cat $KEYS/client_key.pub)"]
ssh_keys:
  ed25519_private: |
$(sed 's/^/    /' $KEYS/vm_host_ed25519)
  ed25519_public: $(cat $KEYS/vm_host_ed25519.pub)
write_files:
  - path: /opt/rcd/echo_server.py
    permissions: '0755'
    content: |
$(indent /work/rcd/netexp/echo_server.py)
  - path: /opt/rcd/honeydata_sync.sh
    permissions: '0755'
    content: |
$(indent $VM/honeydata_sync.sh)
  - path: /opt/rcd/mgmt_ip.sh
    permissions: '0755'
    content: |
$(indent $VM/mgmt_ip.sh)
  - path: /etc/systemd/system/rcd-echo.service
    content: |
$(indent $VM/rcd-echo.service)
  - path: /etc/systemd/system/rcd-honeydata.service
    content: |
$(indent $VM/rcd-honeydata.service)
  - path: /etc/systemd/system/rcd-mgmt.service
    content: |
$(indent $VM/rcd-mgmt.service)
  - path: /etc/systemd/network/10-data.network
    content: |
      [Match]
      MACAddress=00:00:00:00:00:01
      [Network]
      Address=10.0.0.1/24
      LinkLocalAddressing=no
      IPv6AcceptRA=no
runcmd:
  - mkdir -p /srv/corp /var/log/rcd /mnt/corp
  - mount -o ro /dev/disk/by-label/CORPDATA /mnt/corp && cp -a /mnt/corp/files/. /srv/corp/ && umount /mnt/corp
  - rm -f /etc/network/interfaces.d/50-cloud-init
  - systemctl disable networking.service || true
  - systemctl enable systemd-networkd rcd-echo rcd-honeydata rcd-mgmt
  - touch /etc/cloud/cloud-init.disabled
  - sync
  - poweroff
EOF
printf 'instance-id: victim-golden\nlocal-hostname: files\n' > "$WORK/meta-data"
cloud-localds "$WORK/seed.img" "$WORK/user-data" "$WORK/meta-data"

cp "$IMG/debian-12-genericcloud-amd64.qcow2" "$OUT.tmp"
qemu-img resize -q "$OUT.tmp" 4G
echo "build_golden: first boot with cloud-init (log: $IMG/golden-build.log)"
timeout 600 qemu-system-x86_64 -enable-kvm -cpu host -m 1024 -smp 2 -display none -no-reboot \
    -drive file="$OUT.tmp",if=virtio,format=qcow2 \
    -drive file="$WORK/seed.img",if=virtio,format=raw \
    -drive file="$WORK/corp.iso",if=virtio,format=raw,readonly=on \
    -serial file:"$IMG/golden-build.log"
mv "$OUT.tmp" "$OUT"
rm -rf "$WORK"
grep -q "Cloud-init.*finished" "$IMG/golden-build.log" && echo "build_golden: OK -> $OUT" || { echo "cloud-init did not finish"; exit 1; }
