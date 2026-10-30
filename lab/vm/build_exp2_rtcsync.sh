#!/bin/bash
# P4 trial image (2026-10-30, outside the paper): Exp2 no-honeydata image + rcd-rtcsync.service.
# A restored clone resumes with the guest clock of the snapshot (kvmclock), while the emulated RTC
# follows the host. The service steps the system clock from the RTC whenever they differ by > 2 s.
# Source image stays unchanged. Run inside privileged rcd-lab, with no VMs running.
set -euo pipefail
# RTCSYNC_SOURCE=golden builds the restore variant of the honeydata-capable golden image, adding
# rcd-hdwatch: a HONEYDATA2 disk hot-plugged after resume replaces /srv/corp (P4 + honeydata).
# RCD_IDWATCH=1 (with golden) adds rcd-idwatch: an RCDID disk hot-plugged after resume gives the clone
# its own mgmt MAC/IP and a fresh RNG seed (per-clone identity, several restored clones at once).
if [ "${RTCSYNC_SOURCE:-}" = golden ]; then
    SOURCE=/work/lab/images/victim-golden.qcow2
    OUT=/work/lab/images/victim-golden-restore${RCD_IDWATCH:+-id}.qcow2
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
if [ "${RCD_IDWATCH:-}" = 1 ]; then
cat > "$WORK/root/usr/local/sbin/rcd-idwatch" <<'SH'
#!/bin/sh
# Per-clone identity after snapshot resume: mgmt NIC takes the RCDID disk's MAC/IP; the seed is mixed
# into the input pool and the CRNG reseeded at once (RNDRESEEDCRNG), so clones of one snapshot stop
# sharing RNG output. 16 urandom bytes before/after go to /run/rcd-idwatch.log for the trial.
DEV=/dev/disk/by-label/RCDID
while true; do
    if [ -e "$DEV" ] && [ ! -e /run/rcd-idwatch.done ]; then
        before=$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n')
        mkdir -p /mnt/rcdid && mount -o ro "$DEV" /mnt/rcdid && read mac ip < /mnt/rcdid/mgmt &&
            cat /mnt/rcdid/seed > /dev/urandom &&
            python3 -c 'import fcntl, os; fcntl.ioctl(os.open("/dev/random", os.O_WRONLY), 0x5207)' &&
            for d in /sys/class/net/*; do
                case "$(cat "$d/address")" in 52:54:00:99:00:*)
                    n=$(basename "$d"); ip link set "$n" down; ip link set "$n" address "$mac"
                    ip addr flush dev "$n"; ip addr add "$ip/24" dev "$n"; ip link set "$n" up;;
                esac
            done &&
            umount /mnt/rcdid &&
            echo "before=$before after=$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n') ip=$ip" > /run/rcd-idwatch.log &&
            touch /run/rcd-idwatch.done
    fi
    sleep 0.05
done
SH
chmod 0755 "$WORK/root/usr/local/sbin/rcd-idwatch"
cat > "$WORK/root/etc/systemd/system/rcd-idwatch.service" <<'UNIT'
[Unit]
Description=RCD trial: per-clone mgmt identity and RNG reseed after snapshot resume
[Service]
ExecStart=/usr/local/sbin/rcd-idwatch
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
ln -sf /etc/systemd/system/rcd-idwatch.service "$WORK/root/etc/systemd/system/multi-user.target.wants/rcd-idwatch.service"
fi
sync
umount "$WORK/root"
losetup -d "$RCD_LOOP"
RCD_LOOP=
qemu-img convert -f raw -O qcow2 "$WORK/disk.raw" "$OUT"
echo "Trial image: $OUT"
sha256sum "$SOURCE" "$OUT"
