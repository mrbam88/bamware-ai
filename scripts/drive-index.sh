#!/bin/bash
# Index one mounted volume, read-only: type, size, date, path for every entry (2026-11-28 spring cleaning).
#   drive-index.sh "<mount point>" <name>
# Output: ~/Documents/<name>_index/files.tsv (+ errors.log, done marker). Same format as the first two drives.
src="$1"; name="$2"; out="$HOME/Documents/${name}_index"
mkdir -p "$out"; rm -f "$out/done"
cd "$src" || { echo "cannot enter $src" > "$out/errors.log"; exit 1; }
find . -printf '%y\t%s\t%TY-%Tm-%Td\t%p\n' > "$out/files.tsv.part" 2> "$out/errors.log"
rc=$?
mv "$out/files.tsv.part" "$out/files.tsv"
echo "$(date '+%F %T') exit=$rc entries=$(wc -l < "$out/files.tsv") errors=$(wc -l < "$out/errors.log")" > "$out/done"
