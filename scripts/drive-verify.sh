#!/bin/bash
# After the copies: prove ~/drives/<name> matches the external drive before anything is formatted (2026-11-28).
#   drive-verify.sh "<mount point>" <name> <index dir> <copy unit>
# Waits for the copy unit to finish, then:
#   1. index check  : every file in the saved index exists in the copy with the same size
#   2. content check: rsync re-reads BOTH sides and compares checksums (dry run, changes nothing); must list nothing
# Result: ~/drives/<name>.verify.result = PASS or FAIL (one line + counts). Log: ~/drives/<name>.verify.log
src="$1"; name="$2"; idx="$3"; dst="$HOME/drives/$name"; log="$HOME/drives/$name.verify.log"; res="$HOME/drives/$name.verify.result"
rm -f "$res"
echo "$(date '+%F %T') waiting for copy of $name" >> "$log"
until [[ -f $HOME/drives/$name.copy.exit ]] && ! systemctl --user -q is-active "$4" ; do sleep 30; done
rc=$(cat "$HOME/drives/$name.copy.exit")
echo "$(date '+%F %T') copy exit=$rc" >> "$log"
[[ $rc == 0 ]] || { echo "FAIL copy exit=$rc (see $name.copy.log)" > "$res"; exit 1; }

echo "$(date '+%F %T') index check" >> "$log"
python3 -I - "$idx/files.tsv" "$dst" >> "$log" 2>&1 <<'EOF'
import os, sys
idx, dst = sys.argv[1], sys.argv[2]
n = missing = wrong = 0
bad = []
with open(idx, errors="surrogateescape") as f:
    for line in f:
        p = line.rstrip("\n").split("\t", 3)
        if len(p) < 4 or p[0] != "f": continue
        n += 1
        path = os.path.join(dst, p[3][2:] if p[3].startswith("./") else p[3])
        try:
            if os.lstat(path).st_size != int(p[1]):
                wrong += 1; bad.append("SIZE    " + p[3])
        except OSError:
            missing += 1; bad.append("MISSING " + p[3])
print(f"index files={n} missing={missing} size_mismatch={wrong}")
for b in bad[:200]: print(b.encode("utf-8", "replace").decode())
open(os.path.join(os.path.dirname(dst), os.path.basename(dst) + ".verify.index"), "w").write(f"{n} {missing} {wrong}\n")
EOF
read -r n missing wrong < "$HOME/drives/$name.verify.index"

echo "$(date '+%F %T') content check (reads both sides fully)" >> "$log"
diffs="$HOME/drives/$name.verify.diffs"
rsync -rtc --dry-run --modify-window=2 --itemize-changes "$src"/ "$dst"/ > "$diffs" 2>> "$log"; rrc=$?
# Directory time stamps differ harmlessly; anything else is a real difference.
real=$(grep -v -E '^\.d' "$diffs" | grep -c . || true)
echo "$(date '+%F %T') content check rsync exit=$rrc differing entries=$real" >> "$log"
if [[ $rrc == 0 && $real == 0 ]]; then
  echo "PASS files_in_index=$n missing_vs_index=$missing size_mismatch_vs_index=$wrong content_differences=0" > "$res"
else
  echo "FAIL rsync_exit=$rrc content_differences=$real missing_vs_index=$missing size_mismatch_vs_index=$wrong" > "$res"
fi
echo "$(date '+%F %T') result: $(cat "$res")" >> "$log"
