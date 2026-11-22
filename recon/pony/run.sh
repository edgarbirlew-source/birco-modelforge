#!/bin/bash
# usage: bash recon/pony/run.sh <car> <outdir> [views] [samples]   (from the repo root; needs bpy, scikit-image, pyfqmr)
set -e; car=$1; out=$2; views=${3:-photo_$1,side,front,r34}; mkdir -p $out
python3 -m recon.pony.make_body $car $out/$car.npz ${STEP:-0.009} | tail -1
python3 -m recon.pony.assemble $car $out/$car.npz $out/$car.glb 2>&1 | grep -E "Error|wrote" || true
python3 -m recon.pony.render $out/$car.glb $out/$car "$views" ${4:-16} 2>&1 | grep -E "^size|Error" || true
python3 -m recon.pony.sheet $car $out/$car $out/${car}_sheet.jpg $(echo $views | tr ',' '\n' | grep -v photo_ | cut -d: -f1 | tr '\n' ' ')
