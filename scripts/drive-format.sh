#!/bin/bash
# Reformat one verified external drive as exFAT with small clusters (2026-11-28 spring cleaning).
#   sudo bash drive-format.sh ExtremePro      (label "Extreme Pro")
#   sudo bash drive-format.sh WD_BLACK        (label "WD_BLACK")
# IRREVERSIBLE: everything on that drive is erased. It refuses unless the copy in /home/bilal/drives/<name>
# passed verification (every indexed file present with the right size, and no content differences: only
# time-stamp-only entries are tolerated), and it asks you to type the drive's label before it does anything.
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "run with sudo"; exit 1; }
name="${1:-}"; D=/home/bilal/drives
case "$name" in ExtremePro) label="Extreme Pro";; WD_BLACK) label="WD_BLACK";; *) echo "usage: sudo bash drive-format.sh ExtremePro|WD_BLACK"; exit 1;; esac

# 1. the copy must have passed
read -r n missing wrong < "$D/$name.verify.index" || { echo "no index check result for $name"; exit 1; }
[[ $missing == 0 && $wrong == 0 ]] || { echo "REFUSING: index check shows missing=$missing size_mismatch=$wrong"; exit 1; }
[[ -f $D/$name.verify.diffs ]] || { echo "REFUSING: no content check for $name"; exit 1; }
real=$(grep -v -E '^\.d|^\.f\.\.t\.\.\.\.\.\.' "$D/$name.verify.diffs" | grep -c . || true)
[[ $real == 0 ]] || { echo "REFUSING: $real content differences in $D/$name.verify.diffs"; exit 1; }
[[ -d $D/$name ]] || { echo "REFUSING: copy folder $D/$name is missing"; exit 1; }

# 2. find the partition by label, never by sda/sdb (those names swap between boots)
dev=$(blkid -t LABEL="$label" -o device | head -1)
[[ -n $dev ]] || { echo "no partition labelled '$label' is plugged in"; exit 1; }
[[ $(blkid -t LABEL="$label" -o device | wc -l) == 1 ]] || { echo "REFUSING: more than one partition labelled '$label'"; exit 1; }
disk=/dev/$(lsblk -no PKNAME "$dev")
[[ $(lsblk -dno TRAN "$disk") == usb ]] || { echo "REFUSING: $disk is not a USB disk"; exit 1; }

echo "Copy verified: $n files in $D/$name ($(du -sh "$D/$name" | cut -f1))."
echo "About to ERASE and reformat:"
lsblk -o NAME,SIZE,LABEL,FSTYPE,MODEL,TRAN "$disk"
read -r -p "Type the drive label exactly ($label) to erase it, anything else to cancel: " answer
norm() { echo "$1" | tr -d "[:space:]_" | tr "[:upper:]" "[:lower:]"; }   # capitals, spaces and underscores do not matter
[[ $(norm "$answer") == "$(norm "$label")" ]] || { echo "cancelled, nothing changed (expected: $label)"; exit 1; }

# 3. unmount, format, remount, prove it is writable
umount "$dev" 2>/dev/null || true
mkfs.exfat -c 32K -L "$label" "$dev"
sync
mnt=$(mktemp -d); mount -o uid=1000,gid=1000 "$dev" "$mnt"
echo "formatted $(date '+%F %T') exFAT 32K clusters" > "$mnt/FORMATTED.txt"; sync
df -h "$mnt" | tail -1
dumpexfat "$dev" 2>/dev/null | grep -i "cluster size" || true
umount "$mnt"; rmdir "$mnt"
echo "done: '$label' is empty exFAT with 32K clusters. Unplug and replug it to mount it normally."
