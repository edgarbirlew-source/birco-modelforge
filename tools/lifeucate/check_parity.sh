#!/bin/bash
# Proof that run_character.sh still does exactly what Milo's own pipeline does.
# usage: check_parity.sh MILO_SRC.glb   (Drive Lifeucate/GLB Files/Milo Rigging/job-20261214T210458Z-df4d72.glb, sha256 c3eb21f1...)
# Runs milo/run.sh and run_character.sh milo on the same source and compares the output bytes. Re-run after any change in milo/.
set -e; H=$(cd "$(dirname "$0")" && pwd); SRC=$(realpath "$1"); T=$(mktemp -d)
MILO_WORK=$T/a bash $H/milo/run.sh $SRC $T/milo.glb >/dev/null
MILO_WORK=$T/b bash $H/run_character.sh milo $SRC $T/runner.glb >/dev/null
a=$(sha256sum < $T/milo.glb | cut -c1-64); b=$(sha256sum < $T/runner.glb | cut -c1-64)
[ "$a" = "$b" ] && echo "PARITY OK $a" || { echo "PARITY FAIL milo/run.sh $a vs run_character.sh $b"; exit 1; }
