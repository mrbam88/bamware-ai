#!/bin/bash
# After both Seagate copies: add the symbolic links the first pass skipped on the Mac volume, then verify both
# volumes byte for byte. Read-only on the drive. (2026-11-29)
D=$HOME/drives
until ! systemctl --user -q is-active drive-copy-seagate; do sleep 30; done
echo "$(date '+%F %T') symlink pass start" >> "$D/SeagateMac.copy.log"
rsync -rtl --modify-window=2 --info=stats2 "/run/media/bilal/Seagate Backup Plus Drive"/ "$D/SeagateMac"/ >> "$D/SeagateMac.links.log" 2>&1
echo "$?" > "$D/SeagateMac.links.exit"
"$HOME/.local/bin/drive-verify-content.sh" "/run/media/bilal/Seagate Backup Plus Drive" SeagateMac
"$HOME/.local/bin/drive-verify-content.sh" /run/media/bilal/BackupHD BackupHD
