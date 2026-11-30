#!/bin/bash
# Overwrite the whole 2009 WD disk (serial WD-WMAV52265416) with zeros through UDisks, no sudo, before disposal.
# About 3 hours. Log: ~/drives/oldwd.wipe.log ; result: ~/drives/oldwd.wipe.exit (2026-11-29)
L=$HOME/drives/oldwd.wipe.log; rm -f "$HOME/drives/oldwd.wipe.exit"
disk=$(lsblk -dno NAME,SERIAL | awk '$2=="WD-WMAV52265416"{print "/dev/"$1}')
[[ -n $disk ]] || { echo "old WD not plugged in" >> "$L"; echo 1 > "$HOME/drives/oldwd.wipe.exit"; exit 1; }
[[ $(lsblk -dno TRAN "$disk") == usb && $(lsblk -dno MODEL "$disk") == *WD10EADS* ]] || { echo "REFUSING: not the old WD" >> "$L"; exit 1; }
[[ -d $HOME/drives/BilalHD ]] && grep -q '^PASS' "$HOME/drives/BilalHD.verify.result" || { echo "REFUSING: BilalHD copy not verified" >> "$L"; exit 1; }
echo "$(date '+%F %T') zero-fill start on $disk" >> "$L"
for p in $(lsblk -lno NAME "$disk" | tail -n +2); do udisksctl unmount -b "/dev/$p" >> "$L" 2>&1; done
gdbus call --system --dest org.freedesktop.UDisks2 --object-path "/org/freedesktop/UDisks2/block_devices/$(basename "$disk")" \
  --method org.freedesktop.UDisks2.Block.Format --timeout 86400 empty "{'erase': <'zero'>}" >> "$L" 2>&1
rc=$?
echo "$rc" > "$HOME/drives/oldwd.wipe.exit"
echo "$(date '+%F %T') zero-fill finished exit=$rc" >> "$L"
