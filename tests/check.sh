#!/bin/bash
# save states, refused files, (reduced flashing: play/whole.py; the glibc limit is checked by tools/pack.py). usage: check.sh PROGRAM ROM [OLD_PROGRAM]
set -u; P=$(realpath "$1"); R=$(realpath "$2"); T=$(mktemp -d); H=$(dirname "$(realpath "$0")"); f=0
ok(){ if [ "$2" = "$3" ]; then echo "ok    $1"; else echo "FAIL  $1: $2 / $3"; f=1; fi; }
run(){ printf "$1" | "$P" --script - --rom "$R" --data-dir "$T"; }
o=$(run "RUN 700\nRUN 5 start\nRUN 400 a\nSAVE $T/a.state\nRUN 300 right\nHASH\nLOAD $T/a.state\nRUN 300 right\nHASH\n")
ok "a state goes on exactly" "$(echo "$o"|grep hash|sed -n 1p)" "$(echo "$o"|grep hash|sed -n 2p)"
o2=$(run "LOAD $T/a.state\nRUN 300 right\nHASH\n"); ok "a state in a new run of the program" "$(echo "$o"|grep hash|sed -n 1p)" "$(echo "$o2"|grep hash)"
head -c 5000 "$T/a.state" >"$T/cut.state"; ok "a cut state is refused" "$(run "RUN 10\nLOAD $T/cut.state\n")" "load 0"
cp "$T/a.state" "$T/bad.state"; printf 'X' | dd of="$T/bad.state" bs=1 seek=9000 conv=notrunc 2>/dev/null; ok "a damaged state is refused" "$(run "RUN 10\nLOAD $T/bad.state\n")" "load 0"
head -c 131072 /dev/zero >"$T/zero.gb"; "$P" --script /dev/null --rom "$T/zero.gb" --data-dir "$T" 2>/dev/null; ok "another file is not taken for the ROM" "$?" 2
S="BOOT\nWARP 0 0 0\nRUN 200\nHASH\n"
[ "$(run "$S" | grep hash)" != "$(printf "$S" | "$P" --script - --rom "$R" --data-dir "$T" --no-dx 2>/dev/null | grep hash)" ]; ok "the DX pictures are there, and not without them" $? 0
if [ $# -ge 3 ]; then O=$(realpath "$3")
  printf "RUN 900\nSAVE $T/old.state\nRUN 60\nHASH\n" | "$O" --script - --rom "$R" --data-dir "$T" 2>/dev/null >"$T/o"
  ok "a save of the build before still loads" "$(run "LOAD $T/old.state\nRUN 60\nHASH\n" | sed 's/^hash [^ ]*/memory/')" "load 1
$(grep hash "$T/o" | sed 's/^hash [^ ]*/memory/')"      # the picture may have changed, the game not
fi
rm -rf "$T"; [ $f = 0 ] && echo "ALL OK" || { echo "SOMETHING FAILED"; exit 1; }
