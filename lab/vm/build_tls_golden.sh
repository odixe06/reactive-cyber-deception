#!/bin/bash
# Image for the Exp1 §4.2.3 live-migration trial (user, 2026-10-22): Debian 12 genericcloud with the three
# Table 2 services configured as in lab/exp1_tls.py (stunnel 10.0.0.1:4433 -> sshd, nginx HTTP/2 over TLS on
# 8443 serving blob.bin, mosquitto on 1883), same keys. The data NIC (MAC :01) gets 10.0.0.1 from networkd.
#   docker exec rcd-lab bash /work/lab/vm/build_tls_golden.sh
set -euo pipefail
IMG=/work/lab/images
KEYS=/work/results/exp1_tls/keys
OUT=$IMG/tls-golden.qcow2
WORK=$(mktemp -d)
mkdir -p "$WORK/keys"
cp "$KEYS"/{cert.pem,key.pem,blob.bin,client_key.pub,ssh_host_ed25519_key,ssh_host_ed25519_key.pub} "$WORK/keys/"
genisoimage -quiet -V RCDKEYS -r -J -o "$WORK/keys.iso" "$WORK/keys"

unit() {  # name, ExecStart
    printf '      [Unit]\n      Description=%s\n      After=network.target\n      [Service]\n      ExecStart=%s\n      Restart=always\n      RestartSec=1\n      [Install]\n      WantedBy=multi-user.target\n' "$1" "$2"
}
cat > "$WORK/user-data" <<EOF
#cloud-config
hostname: files
manage_etc_hosts: true
ssh_pwauth: false
package_update: true
packages: [stunnel4, nginx, mosquitto]
users:
  - name: corp
    shell: /bin/bash
    ssh_authorized_keys: ["$(cat "$KEYS/client_key.pub")"]
write_files:
  - path: /etc/rcd/stunnel.conf
    content: |
      pid =
      foreground = yes
      output = /var/log/rcd/stunnel.log
      [ssh]
      accept = 10.0.0.1:4433
      connect = 10.0.0.1:22
      cert = /etc/rcd/keys/cert.pem
      key = /etc/rcd/keys/key.pem
  - path: /etc/rcd/nginx.conf
    content: |
      pid /run/rcd-nginx.pid;
      error_log /var/log/rcd/nginx_error.log;
      events {}
      http {
        access_log off;
        server { listen 10.0.0.1:8443 ssl http2; ssl_certificate /etc/rcd/keys/cert.pem; ssl_certificate_key /etc/rcd/keys/key.pem; root /etc/rcd/keys; keepalive_requests 100000; }
      }
  - path: /etc/rcd/mosquitto.conf
    content: |
      user root
      listener 1883 10.0.0.1
      allow_anonymous true
      log_dest file /var/log/rcd/mosquitto.log
      max_keepalive 600
  - path: /etc/ssh/sshd_config.d/rcd.conf
    content: |
      PasswordAuthentication no
      HostKey /etc/rcd/keys/ssh_host_ed25519_key
  - path: /etc/systemd/system/rcd-stunnel.service
    content: |
$(unit "stunnel ssh" "/usr/bin/stunnel4 /etc/rcd/stunnel.conf")
  - path: /etc/systemd/system/rcd-nginx.service
    content: |
$(unit "nginx h2" "/usr/sbin/nginx -c /etc/rcd/nginx.conf -g 'daemon off;'")
  - path: /etc/systemd/system/rcd-mosquitto.service
    content: |
$(unit "mosquitto" "/usr/sbin/mosquitto -c /etc/rcd/mosquitto.conf")
  - path: /etc/systemd/network/10-data.network
    content: |
      [Match]
      MACAddress=00:00:00:00:00:01
      [Network]
      Address=10.0.0.1/24
      LinkLocalAddressing=no
      IPv6AcceptRA=no
runcmd:
  - mkdir -p /etc/rcd/keys /var/log/rcd /mnt/keys
  - mount -o ro /dev/disk/by-label/RCDKEYS /mnt/keys && cp -a /mnt/keys/. /etc/rcd/keys/ && umount /mnt/keys
  - chmod 600 /etc/rcd/keys/key.pem /etc/rcd/keys/ssh_host_ed25519_key
  - systemctl disable nginx mosquitto stunnel4 || true
  # a halted vCPU of a nested KVM guest (WSL2) wakes up late: +-20 ms RTT between runs (2026-10-23)
  - echo 'GRUB_CMDLINE_LINUX_DEFAULT="\$GRUB_CMDLINE_LINUX_DEFAULT idle=poll"' > /etc/default/grub.d/99-rcd.cfg && update-grub
  - rm -f /etc/network/interfaces.d/50-cloud-init
  - systemctl disable networking.service || true
  - systemctl enable systemd-networkd rcd-stunnel rcd-nginx rcd-mosquitto
  - touch /etc/cloud/cloud-init.disabled
  - sync
  - poweroff
EOF
printf 'instance-id: tls-golden\nlocal-hostname: files\n' > "$WORK/meta-data"
cloud-localds "$WORK/seed.img" "$WORK/user-data" "$WORK/meta-data"

cp "$IMG/debian-12-genericcloud-amd64.qcow2" "$OUT.tmp"
qemu-img resize -q "$OUT.tmp" 4G
echo "build_tls_golden: first boot with cloud-init, packages from the Debian mirror (log: $IMG/tls-golden-build.log)"
timeout 900 qemu-system-x86_64 -enable-kvm -cpu host -m 1024 -smp 2 -display none -no-reboot \
    -drive file="$OUT.tmp",if=virtio,format=qcow2 \
    -drive file="$WORK/seed.img",if=virtio,format=raw \
    -drive file="$WORK/keys.iso",if=virtio,format=raw,readonly=on \
    -nic user,model=virtio-net-pci \
    -serial file:"$IMG/tls-golden-build.log"
mv "$OUT.tmp" "$OUT"
rm -rf "$WORK"
grep -q "Cloud-init.*finished" "$IMG/tls-golden-build.log" && echo "build_tls_golden: OK -> $OUT" || { echo "cloud-init did not finish"; exit 1; }
