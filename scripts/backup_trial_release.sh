#!/usr/bin/env bash
# Backup trial raw (results/trial/exp1, results/trial/exp1_spe) to private Release, verify, then delete
# local untracked copies (git-tracked files kept). Usage: scripts/backup_trial_release.sh <workdir>
set -euo pipefail
cd "$(dirname "$0")/.."
TAG=backup-2026-11-14-trial
REPO=odixe06/reactive-cyber-deception
W=$1; mkdir -p "$W/parts" "$W/meta"
gh release view $TAG --repo $REPO >/dev/null 2>&1 || \
  gh release create $TAG --repo $REPO --title "$TAG" --notes "Trial raw exp1/exp1_spe; see docs/operation/backup-20261114-trial" >/dev/null
for d in results/trial/exp1/* results/trial/exp1_spe/*; do
  [ -d "$d" ] || continue
  n=$(echo "$d" | sed 's|results/trial/||; s|/|__|g')
  [ -f "$W/meta/$n.done" ] && continue
  find "$d" -type f -print0 | sort -z | xargs -0 sha256sum > "$W/meta/$n.files.sha256"
  rm -f "$W/parts/"*
  tar -cf - "$d" | zstd -3 -T0 -q | split -b 1900M -d -a 3 - "$W/parts/$n.tar.zst."
  for p in "$W/parts/"*; do
    s=$(sha256sum "$p" | cut -d' ' -f1); echo "$s  $(basename "$p")" >> "$W/meta/SHA256SUMS"
    gh release upload $TAG "$p" --repo $REPO --clobber
    r=$(gh api repos/$REPO/releases/tags/$TAG -q ".assets[]|select(.name==\"$(basename "$p")\")|.digest")
    [ "$r" = "sha256:$s" ] || { echo "DIGEST_MISMATCH $p $r $s"; exit 2; }
    rm -f "$p"
  done
  touch "$W/meta/$n.done"; echo "DONE $d $(date +%T)"
done
tar -C "$W/meta" -czf "$W/manifests.tar.gz" --exclude='*.done' .
gh release upload $TAG "$W/manifests.tar.gz" "$W/meta/SHA256SUMS" --repo $REPO --clobber
echo ALL_UPLOADED_VERIFIED
# delete local untracked files that are in the manifests and unchanged since hashing
git ls-files results/trial/exp1 results/trial/exp1_spe | sort > "$W/tracked.txt"
cat "$W/meta/"*.files.sha256 | sha256sum -c --quiet - || { echo "LOCAL_CHANGED_ABORT"; exit 3; }
cat "$W/meta/"*.files.sha256 | sed 's/^[0-9a-f]*  //' | sort | comm -23 - "$W/tracked.txt" | tr '\n' '\0' | xargs -0 rm -f
find results/trial/exp1 results/trial/exp1_spe -type d -empty -delete
df -h / | tail -1
echo BACKUP_DELETE_COMPLETE
