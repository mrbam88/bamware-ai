#!/bin/bash
# Bilal 2026-11-30: "put all my personal photos & media that are locally on this machine on that empty drive"
# (the old 2009 WD), "don't worry about the music". Formats the zeroed WD as exFAT "Photos", COPIES the personal
# photo and home-video folders from ~/drives onto it, then compares checksums. Nothing is removed from ~/drives.
D=$HOME/drives; L=$D/photos.copy.log; : > "$L"; rm -f "$D/photos.copy.result"
say() { echo "$(date '+%F %T') $*" >> "$L"; }
disk=$(lsblk -dno NAME,SERIAL | awk '$2=="WD-WMAV52265416"{print "/dev/"$1}')
[[ -n $disk && $(lsblk -dno MODEL "$disk") == *WD10EADS* ]] || { say "old WD not found"; echo "FAIL no drive" > "$D/photos.copy.result"; exit 1; }
if ! lsblk -lno LABEL "$disk" | grep -qx Photos; then
  [[ -z $(lsblk -lno FSTYPE "$disk" | tr -d '[:space:]') ]] || { say "REFUSING: $disk is not blank"; echo "FAIL drive not blank" > "$D/photos.copy.result"; exit 1; }
  obj=/org/freedesktop/UDisks2/block_devices/$(basename "$disk")
  gdbus call --system --dest org.freedesktop.UDisks2 --object-path "$obj" --method org.freedesktop.UDisks2.Block.Format --timeout 300 gpt "{}" >> "$L" 2>&1
  gdbus call --system --dest org.freedesktop.UDisks2 --object-path "$obj" --method org.freedesktop.UDisks2.PartitionTable.CreatePartitionAndFormat --timeout 900 \
    0 0 "" "Photos" "{}" exfat "{'label': <'Photos'>}" >> "$L" 2>&1
  sleep 3
fi
part=$(lsblk -lno NAME,LABEL "$disk" | awk '$2=="Photos"{print "/dev/"$1}')
udisksctl mount -b "$part" >> "$L" 2>&1
T=/run/media/$USER/Photos; [[ -d $T ]] || { say "mount failed"; echo "FAIL mount" > "$D/photos.copy.result"; exit 1; }
say "formatted and mounted at $T"
MEDIA=(--include='*/' --include='*.[jJ][pP][gG]' --include='*.[jJ][pP][eE][gG]' --include='*.[hH][eE][iI][cC]' --include='*.[pP][nN][gG]' --include='*.[mM][oO][vV]' --include='*.[mM][pP]4' --include='*.[mM]4[vV]' --include='*.[aA][vV][iI]' --include='*.[tT][iI][fF]' --include='*.[cC][rR]2' --include='*.[nN][eE][fF]' --exclude='*')
: > "$D/photos.pairs"
cp_all()   { mkdir -p "$T/$2"; say "all   $1 -> $2"; rsync -rt --modify-window=2 "$D/$1"/ "$T/$2"/ >> "$L" 2>&1; printf '%s\t%s\tall\n' "$1" "$2" >> "$D/photos.pairs"; }
cp_media() { mkdir -p "$T/$2"; say "media $1 -> $2 ($3)"; rsync -rt --modify-window=2 --prune-empty-dirs $3 "${MEDIA[@]}" "$D/$1"/ "$T/$2"/ >> "$L" 2>&1; printf '%s\t%s\tmedia\t%s\n' "$1" "$2" "$3" >> "$D/photos.pairs"; }
F=BackupHD/FatimaDellNYC
cp_all   "$F/Wedding"                                          "2019 Wedding"
cp_all   "$F/BackupDesktopCOVID/COVID_Backup/Walima"           "2019 Walima (picked)"
cp_all   "$F/DownloadsBackup/aafilmstudios-842acb"             "2019 Walima (photographer full set)"
cp_media "$F/PICTURES"                                         "Dell laptop/PICTURES"
cp_media "$F/BackupDesktopCOVID"                               "Dell laptop/Desktop" "--exclude=/COVID_Backup/Walima/"
cp_media "$F/DownloadsBackup"                                  "Dell laptop/Downloads (top level only)" "--exclude=/*/"
cp_media "BackupHD/pics"                                       "Dell laptop/pics"
cp_all   "SeagateMac/Pictures"                                 "2013-2015 Mac/Pictures"
cp_all   "SeagateMac/backup ipad mini black"                   "2013-2015 Mac/iPad backup"
cp_all   "SeagateMac/bunny desk/grad photos"                   "2013-2015 Mac/grad photos 2014"
cp_media "SeagateMac/bunnytwo"                                 "2013-2015 Mac/bunnytwo"
cp_media "SeagateMac/buny download"                            "2013-2015 Mac/buny download"
cp_media "SeagateMac/bunny pic"                                "2013-2015 Mac/bunny pic"
cp_media "SeagateMac/bunny desk"                               "2013-2015 Mac/bunny desk" "--exclude=/grad photos/"
cp_all   "BilalHD/Pictures"                                    "2008-2010 Family/Pictures"
cp_all   "BilalHD/Photo"                                       "2008-2010 Family/Photo"
cp_all   "BilalHD/Media/Home Made"                             "2008-2010 Family/Home Made videos"
cp_media "BilalHD/College Backup"                              "2008-2010 Family/College Backup"
cp_media "WD_BLACK/old-pics"                                   "Scans and misc/old-pics"
mkdir -p "$T/Headshot 2026"; cp -p "$HOME"/Pictures/headshot/*.jpg "$T/Headshot 2026/" 2>> "$L"
# media inside the backup zips on the WD_BLACK copy
Z="$T/From backup zips"; mkdir -p "$Z"
for z in backupPic26 backupDesk backDownloads backupDownloads26 backupDocs26; do
  [[ -f $D/WD_BLACK/$z.zip ]] || continue; say "unzip media from $z.zip"
  unzip -n -q "$D/WD_BLACK/$z.zip" '*.jpg' '*.JPG' '*.jpeg' '*.JPEG' '*.heic' '*.HEIC' '*.mov' '*.MOV' '*.mp4' '*.MP4' -x '__MACOSX/*' '*/node_modules/*' '*.app/*' '*.xcappdata/*' '*/Pods/*' -d "$Z/$z" >> "$L" 2>&1
done
sync; say "copy done, verifying"
bad=0
while IFS=$'\t' read -r s d kind extra; do
  if [[ $kind == all ]]; then n=$(rsync -rtc --dry-run --itemize-changes --modify-window=2 "$D/$s"/ "$T/$d"/ 2>> "$L" | grep -v -E '^\.d|^\.f\.\.t|^cd' | grep -c .)
  else n=$(rsync -rtc --dry-run --itemize-changes --modify-window=2 --prune-empty-dirs $extra "${MEDIA[@]}" "$D/$s"/ "$T/$d"/ 2>> "$L" | grep -v -E '^\.d|^\.f\.\.t|^cd' | grep -c .); fi
  [[ $n == 0 ]] || { say "DIFF $n in $d"; bad=$((bad+n)); }
done < "$D/photos.pairs"
files=$(find "$T" -type f | wc -l); size=$(du -sh "$T" | cut -f1)
[[ $bad == 0 ]] && r=PASS || r=FAIL
echo "$r differences=$bad files=$files size=$size" > "$D/photos.copy.result"; say "result: $(cat "$D/photos.copy.result")"
