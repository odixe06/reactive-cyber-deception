#!/bin/bash
# Trial-only image: remove a 2 s honeydata wait from Exp2, which does not use LLM/ISO.
# Original golden image stays unchanged. Run inside privileged rcd-lab, with no VMs running.
set -euo pipefail
SOURCE=/work/lab/images/victim-golden.qcow2
OUT=/work/lab/images/victim-no-honeydata.qcow2
mkdir -p /var/lib/rcd-vms
WORK=$(mktemp -d /var/lib/rcd-vms/exp2-image.XXXXXX)
RCD_LOOP=
cleanup() {
    mountpoint -q "$WORK/root" && umount "$WORK/root"
    [ -z "$RCD_LOOP" ] || losetup -d "$RCD_LOOP"
    rm -rf "$WORK"
}
trap cleanup EXIT
[ ! -e "$OUT" ] || { echo "refusing to overwrite $OUT"; exit 1; }
qemu-img convert -f qcow2 -O raw "$SOURCE" "$WORK/disk.raw"
RCD_LOOP=$(losetup --find --show --partscan "$WORK/disk.raw")
ROOTDEV="${RCD_LOOP}p1"
if [ ! -b "$ROOTDEV" ]; then
    RCD_DEVNUM=$(cat "/sys/class/block/$(basename "$ROOTDEV")/dev")
    mknod "$ROOTDEV" b "${RCD_DEVNUM%:*}" "${RCD_DEVNUM#*:}"
fi
mkdir "$WORK/root"
mount "$ROOTDEV" "$WORK/root"
mv "$WORK/root/etc/systemd/system/rcd-honeydata.service" \
   "$WORK/root/etc/systemd/system/rcd-honeydata.service.baseline"
ln -s /dev/null "$WORK/root/etc/systemd/system/rcd-honeydata.service"
sync
umount "$WORK/root"
losetup -d "$RCD_LOOP"
RCD_LOOP=
qemu-img convert -f raw -O qcow2 "$WORK/disk.raw" "$OUT"
echo "Trial golden: $OUT"
sha256sum "$SOURCE" "$OUT"
