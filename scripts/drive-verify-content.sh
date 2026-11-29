#!/bin/bash
# Content-only verification of a copy: rsync re-reads both sides and compares checksums (dry run, changes nothing).
#   drive-verify-content.sh "<mount point>" <name> [extra rsync args, e.g. --exclude=...]
# Output: ~/drives/<name>.verify.diffs (every differing entry) and ~/drives/<name>.verify.result
# Entries that differ only in time stamp (.f..t......) or are directories (.d) are harmless and not counted.
src="$1"; name="$2"; shift 2
D=$HOME/drives; rm -f "$D/$name.verify.result"
echo "$(date '+%F %T') content check start" >> "$D/$name.verify.log"
rsync -rtlc --dry-run --modify-window=2 --itemize-changes "$@" "$src"/ "$D/$name"/ > "$D/$name.verify.diffs" 2>> "$D/$name.verify.log"; rc=$?
real=$(grep -v -E '^\.d|^\.f\.\.t\.\.\.\.\.\.|^cd' "$D/$name.verify.diffs" | grep -c . || true)
tonly=$(grep -c -E '^\.f\.\.t\.\.\.\.\.\.' "$D/$name.verify.diffs" || true)
if [[ $real == 0 ]]; then r=PASS; else r=FAIL; fi
echo "$r rsync_exit=$rc content_or_missing_differences=$real timestamp_only=$tonly" > "$D/$name.verify.result"
echo "$(date '+%F %T') result: $(cat "$D/$name.verify.result")" >> "$D/$name.verify.log"
