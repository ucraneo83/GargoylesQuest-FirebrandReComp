#!/bin/bash
# the choosing of files, on the computer: run.sh ROM DX.ips DX.gbc
. ~/android/env.sh; H=$(dirname "$(realpath "$0")"); T=$(mktemp -d); J=$H/../app/src/main/java/io/github/firebrandrecomp/gargoylesquest
javac -d "$T" "$J/Chosen.java" "$H/ChosenTest.java" && java -cp "$T" io.github.firebrandrecomp.gargoylesquest.ChosenTest "$@"; r=$?; rm -rf "$T"; exit $r
