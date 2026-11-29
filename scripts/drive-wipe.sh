#!/bin/bash
# Erase one of the two OLD drives after its contents were copied to ~/drives and verified (2026-11-29).
#   sudo bash drive-wipe.sh Seagate   repartition the Seagate Backup Plus Slim as ONE empty exFAT volume "Seagate"
#                                     (for reuse, e.g. iCloud photo backups). Takes seconds.
#   sudo bash drive-wipe.sh OldWD     overwrite the whole 2009 WD disk with zeros so nothing can be recovered
#                                     before it is thrown away. Takes about 3 hours. The disk is left blank.
# IRREVERSIBLE. Finds the disk by its serial number, never by sda/sdb, and makes you type a word to confirm.
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "run with sudo"; exit 1; }
case "${1:-}" in
  Seagate) serial=NA780VCV;          word=SEAGATE; copies="SeagateMac BackupHD";;
  OldWD)   serial=WD-WMAV52265416;   word=OLDWD;   copies="BilalHD";;
  *) echo "usage: sudo bash drive-wipe.sh Seagate|OldWD"; exit 1;;
esac
D=/home/bilal/drives
for c in $copies; do [[ -d $D/$c ]] || { echo "REFUSING: copy folder $D/$c is missing"; exit 1; }; done
disk=$(lsblk -dno NAME,SERIAL | awk -v s="$serial" '$2==s{print "/dev/"$1}')
[[ -n $disk ]] || { echo "the drive with serial $serial is not plugged in"; exit 1; }
[[ $(lsblk -dno TRAN "$disk") == usb ]] || { echo "REFUSING: $disk is not a USB disk"; exit 1; }
echo "Copies on this laptop: $(for c in $copies; do printf '%s (%s)  ' "$c" "$(du -sh "$D/$c" | cut -f1)"; done)"
echo "About to ERASE this whole disk:"
lsblk -o NAME,SIZE,LABEL,FSTYPE,MODEL,SERIAL "$disk"
read -r -p "Type $word to erase it, anything else to cancel: " answer
[[ $answer == "$word" ]] || { echo "cancelled, nothing changed"; exit 1; }
for p in $(lsblk -lno NAME "$disk" | tail -n +2); do umount "/dev/$p" 2>/dev/null || true; done

if [[ $1 == Seagate ]]; then
  wipefs -a "$disk" >/dev/null
  echo 'type=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7, name=Seagate' | sfdisk --quiet --label gpt "$disk"
  partprobe "$disk"; sleep 2
  mkfs.exfat -L Seagate "${disk}1"
  sync; lsblk -o NAME,SIZE,LABEL,FSTYPE "$disk"
  echo "done: one empty exFAT volume 'Seagate'. Unplug and replug to mount it. Works on Mac, Windows and Linux."
else
  echo "overwriting $(lsblk -dno SIZE "$disk") with zeros; this takes hours. Do not unplug."
  dd if=/dev/zero of="$disk" bs=4M status=progress conv=fsync || true   # ends with 'no space left' when the disk is full: expected
  sync
  echo "done: the disk is blank end to end. Safe to dispose of."
fi
