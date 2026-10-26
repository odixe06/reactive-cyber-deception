#!/bin/bash
# Trial: extract unchanged kernel/initramfs from the selected Exp2 image; never edit source.
set -euo pipefail
SOURCE=/work/lab/images/victim-no-honeydata.qcow2
OUT=/work/lab/images/exp2-direct-boot
[ ! -e "$OUT" ] || { echo "refusing overwrite: $OUT"; exit 1; }
! pgrep -f '^qemu-system-x86_64 ' >/dev/null || { echo 'stop VMs before extraction'; exit 1; }
WORK=$(mktemp -d /var/lib/rcd-vms/direct-boot.XXXXXX)
RCD_LOOP=
cleanup() {
    mountpoint -q "$WORK/root" && umount "$WORK/root"
    [ -z "$RCD_LOOP" ] || losetup -d "$RCD_LOOP"
    rm -rf "$WORK"
}
trap cleanup EXIT
qemu-img convert -f qcow2 -O raw "$SOURCE" "$WORK/disk.raw"
RCD_LOOP=$(losetup --find --show --partscan "$WORK/disk.raw")
ROOTDEV="${RCD_LOOP}p1"
if [ ! -b "$ROOTDEV" ]; then
    RCD_DEVNUM=$(cat "/sys/class/block/$(basename "$ROOTDEV")/dev")
    mknod "$ROOTDEV" b "${RCD_DEVNUM%:*}" "${RCD_DEVNUM#*:}"
fi
mkdir "$WORK/root"
mount -o ro,noload "$ROOTDEV" "$WORK/root"
kernels=("$WORK/root"/boot/vmlinuz-*)
[ "${#kernels[@]}" -eq 1 ] || { echo 'expected exactly one guest kernel'; exit 1; }
RCD_VERSION=${kernels[0]##*/vmlinuz-}
mkdir "$OUT"
cp "${kernels[0]}" "$OUT/vmlinuz"
cp "$WORK/root/boot/initrd.img-$RCD_VERSION" "$OUT/initrd.img"
RCD_PARTUUID=$(blkid -s PARTUUID -o value "$ROOTDEV")
printf 'root=PARTUUID=%s ro console=tty0 console=ttyS0,115200 earlyprintk=ttyS0,115200 consoleblank=0\n' "$RCD_PARTUUID" > "$OUT/cmdline"
printf '%s\n' "$RCD_VERSION" > "$OUT/kernel-version"
sha256sum "$SOURCE" "$OUT/vmlinuz" "$OUT/initrd.img" "$OUT/cmdline"
