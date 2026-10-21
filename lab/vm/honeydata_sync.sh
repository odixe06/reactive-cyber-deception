#!/bin/sh
# Clone boot: if a HONEYDATA disk is attached, the sensitive files of the image are replaced by the
# LLM-generated honeydata before any service starts (paper §3.2 step 4, "clone without sensitive
# information"). The victim itself boots without that disk and keeps its files.
DEV=/dev/disk/by-label/HONEYDATA
i=0
while [ ! -e "$DEV" ] && [ $i -lt 20 ]; do sleep 0.1; i=$((i + 1)); done
[ -e "$DEV" ] || exit 0
mkdir -p /mnt/hd
mount -o ro "$DEV" /mnt/hd || exit 1
if [ -f /mnt/hd/MANIFEST ]; then
    find /srv/corp -mindepth 1 -delete
    cp -a /mnt/hd/files/. /srv/corp/
fi
umount /mnt/hd
