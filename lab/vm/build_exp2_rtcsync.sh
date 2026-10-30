#!/bin/bash
# P4 trial image (2026-10-30, outside the paper): Exp2 no-honeydata image + rcd-rtcsync.service.
# A restored clone resumes with the guest clock of the snapshot (kvmclock), while the emulated RTC
# follows the host. The service steps the system clock from the RTC whenever they differ by > 2 s.
# Source image stays unchanged. Run inside privileged rcd-lab, with no VMs running.
set -euo pipefail
# RTCSYNC_SOURCE=golden builds the restore variant of the honeydata-capable golden image, adding
# rcd-hdwatch: a HONEYDATA2 disk hot-plugged after resume replaces /srv/corp (P4 + honeydata).
if [ "${RTCSYNC_SOURCE:-}" = golden ]; then
    SOURCE=/work/lab/images/victim-golden.qcow2
    OUT=/work/lab/images/victim-golden-restore.qcow2
else
    SOURCE=/work/lab/images/victim-no-honeydata.qcow2
    OUT=/work/lab/images/victim-no-honeydata-rtcsync${RTCSYNC_VERSION:+-$RTCSYNC_VERSION}.qcow2
fi
mkdir -p /var/lib/rcd-vms
WORK=$(mktemp -d /var/lib/rcd-vms/rtcsync-image.XXXXXX)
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
test -x "$WORK/root/usr/sbin/hwclock" || test -x "$WORK/root/sbin/hwclock"
cat > "$WORK/root/usr/local/sbin/rcd-rtcsync" <<'SH'
#!/bin/sh
# Step the clock from the RTC when it drifts > 2 s (a resumed snapshot keeps its old kvmclock time).
# Detection reads sysfs (instant); v1 used `hwclock --get`, which waits ~1 s for the RTC second edge.
while true; do
    rtc=$(cat /sys/class/rtc/rtc0/since_epoch 2>/dev/null) && now=$(date +%s) &&
        [ $(( rtc > now ? rtc - now : now - rtc )) -gt 2 ] && hwclock --hctosys
    sleep 0.2
done
SH
chmod 0755 "$WORK/root/usr/local/sbin/rcd-rtcsync"
cat > "$WORK/root/etc/systemd/system/rcd-rtcsync.service" <<'UNIT'
[Unit]
Description=RCD trial: step clock from RTC after snapshot resume
[Service]
ExecStart=/usr/local/sbin/rcd-rtcsync
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
ln -sf /etc/systemd/system/rcd-rtcsync.service "$WORK/root/etc/systemd/system/multi-user.target.wants/rcd-rtcsync.service"
if [ "${RTCSYNC_SOURCE:-}" = golden ]; then
cat > "$WORK/root/usr/local/sbin/rcd-hdwatch" <<'SH'
#!/bin/sh
# Hot-plugged honeydata after snapshot resume: replace /srv/corp once per HONEYDATA2 disk.
DEV=/dev/disk/by-label/HONEYDATA2
while true; do
    if [ -e "$DEV" ] && [ ! -e /run/rcd-hdwatch.done ]; then
        mkdir -p /mnt/hd2 && mount -o ro "$DEV" /mnt/hd2 && [ -f /mnt/hd2/MANIFEST ] &&
            find /srv/corp -mindepth 1 -delete && cp -a /mnt/hd2/files/. /srv/corp/ &&
            umount /mnt/hd2 && touch /run/rcd-hdwatch.done
    fi
    sleep 0.1
done
SH
chmod 0755 "$WORK/root/usr/local/sbin/rcd-hdwatch"
cat > "$WORK/root/etc/systemd/system/rcd-hdwatch.service" <<'UNIT'
[Unit]
Description=RCD trial: apply honeydata hot-plugged after snapshot resume
[Service]
ExecStart=/usr/local/sbin/rcd-hdwatch
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
ln -sf /etc/systemd/system/rcd-hdwatch.service "$WORK/root/etc/systemd/system/multi-user.target.wants/rcd-hdwatch.service"
fi
sync
umount "$WORK/root"
losetup -d "$RCD_LOOP"
RCD_LOOP=
qemu-img convert -f raw -O qcow2 "$WORK/disk.raw" "$OUT"
echo "Trial image: $OUT"
sha256sum "$SOURCE" "$OUT"
