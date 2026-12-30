#!/bin/bash
# save states, refused files and patches, (reduced flashing: play/whole.py; the glibc limit is checked by tools/pack.py). usage: check.sh PROGRAM ROM [DX.ips DX.gbc OLD_PROGRAM]
set -u; P=$(realpath "$1"); R=$(realpath "$2"); T=$(mktemp -d); H=$(dirname "$(realpath "$0")"); f=0
ok(){ if [ "$2" = "$3" ]; then echo "ok    $1"; else echo "FAIL  $1: $2 / $3"; f=1; fi; }
run(){ printf "$1" | "$P" --script - --rom "$R" --data-dir "$T"; }
o=$(run "RUN 700\nRUN 5 start\nRUN 400 a\nSAVE $T/a.state\nRUN 300 right\nHASH\nLOAD $T/a.state\nRUN 300 right\nHASH\n")
ok "a state goes on exactly" "$(echo "$o"|grep hash|sed -n 1p)" "$(echo "$o"|grep hash|sed -n 2p)"
o2=$(run "LOAD $T/a.state\nRUN 300 right\nHASH\n"); ok "a state in a new run of the program" "$(echo "$o"|grep hash|sed -n 1p)" "$(echo "$o2"|grep hash)"
head -c 5000 "$T/a.state" >"$T/cut.state"; ok "a cut state is refused" "$(run "RUN 10\nLOAD $T/cut.state\n")" "load 0"
cp "$T/a.state" "$T/bad.state"; printf 'X' | dd of="$T/bad.state" bs=1 seek=9000 conv=notrunc 2>/dev/null; ok "a damaged state is refused" "$(run "RUN 10\nLOAD $T/bad.state\n")" "load 0"
head -c 131072 /dev/zero >"$T/zero.gb"; "$P" --script /dev/null --rom "$T/zero.gb" --data-dir "$T" 2>/dev/null; ok "another file is not taken for the ROM" "$?" 2
if [ $# -ge 5 ]; then
  D=$(realpath "$3"); C=$(realpath "$4"); O=$(realpath "$5"); S="BOOT\nWARP 0 0 0\nRUN 200\nHASH\n"
  dx(){ printf "$S" | "$P" --script - --rom "$R" --data-dir "$T" --dx "$1" 2>"$T/err" | grep hash; }
  h=$(dx "$D"); ok "the patch and the finished DX file give the same picture" "$h" "$(dx "$C")"
  ok "and the built-in pictures too" "$h" "$(run "$S" | grep hash)"
  [ "$h" != "$(printf "$S" | "$P" --script - --rom "$R" --data-dir "$T" --no-dx 2>/dev/null | grep hash)" ]; ok "and it is not the picture without them" $? 0
  head -c 9000 "$D" >"$T/cut.ips"; dx "$T/cut.ips" >/dev/null; ok "a cut patch is refused" "$(cat "$T/err")" "not the DX patch"
  cp "$D" "$T/bad.ips"; printf 'X' | dd of="$T/bad.ips" bs=1 seek=9000 conv=notrunc 2>/dev/null; dx "$T/bad.ips" >/dev/null; ok "a damaged patch is refused" "$(cat "$T/err")" "not the DX patch"
  dx "$R" >/dev/null; ok "the ROM is not taken for the patch" "$(cat "$T/err")" "not the DX patch"
  printf "RUN 900\nSAVE $T/old.state\nRUN 60\nHASH\n" | "$O" --script - --rom "$R" --data-dir "$T" 2>/dev/null >"$T/o"
  ok "a save of the build before still loads" "$(run "LOAD $T/old.state\nRUN 60\nHASH\n")" "load 1
$(grep hash "$T/o")"
fi
rm -rf "$T"; [ $f = 0 ] && echo "ALL OK" || { echo "SOMETHING FAILED"; exit 1; }
