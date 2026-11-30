#!/bin/bash
# Copy everything in ~/drives onto the freshly formatted SanDisk, then compare byte for byte (2026-11-29).
# Source (the laptop copies) is only read. Honours ~/drives/SANDISK-EXCLUDES.txt. exFAT cannot hold symbolic
# links, so the 54k links in SeagateMac stay on the laptop copy only (logged as "skipping non-regular file").
D=$HOME/drives; T="/run/media/$USER/Extreme Pro"; L=$D/sandisk.copy.log
[[ -d $T ]] || { echo "SanDisk not mounted" >> "$L"; echo 1 > "$D/sandisk.copy.exit"; exit 1; }
rm -f "$D/sandisk.copy.exit" "$D/sandisk.verify.result"
echo "$(date '+%F %T') copy start" >> "$L"
rc=0
for n in ExtremePro WD_BLACK BilalHD SeagateMac BackupHD; do
  echo "$(date '+%F %T') $n" >> "$L"
  rsync -rt --modify-window=2 --info=stats2 --exclude-from=<(grep -v '^#' "$D/SANDISK-EXCLUDES.txt" | sed -n "s|^$n/|/|p") "$D/$n"/ "$T/$n"/ >> "$L" 2>&1 || rc=$?
done
echo "$rc" > "$D/sandisk.copy.exit"; echo "$(date '+%F %T') copy finished exit=$rc" >> "$L"; sync
: > "$D/sandisk.verify.diffs"
for n in ExtremePro WD_BLACK BilalHD SeagateMac BackupHD; do
  rsync -rtc --dry-run --modify-window=2 --itemize-changes --exclude-from=<(grep -v '^#' "$D/SANDISK-EXCLUDES.txt" | sed -n "s|^$n/|/|p") "$D/$n"/ "$T/$n"/ 2>> "$L" | sed "s|^|$n: |" >> "$D/sandisk.verify.diffs"
done
real=$(grep -v -E ': \.d|: \.f\.\.t\.\.\.\.\.\.|: cd' "$D/sandisk.verify.diffs" | grep -c . || true)
[[ $real == 0 ]] && r=PASS || r=FAIL
echo "$r differences=$real" > "$D/sandisk.verify.result"
echo "$(date '+%F %T') verify: $(cat "$D/sandisk.verify.result")" >> "$L"
