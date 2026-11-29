# photo build -> game draft for the three exotics (scratch paths). usage: bash run_all.sh
cd /tmp/claude-0/ph; D=/home/claude/birco-modelforge/host/public/models/data; F=/tmp/claude-0/fit
mkdir -p c8w; cp -n /tmp/claude-0/c8w/model_parts.glb c8w/
run(){ c=$1; L=$2; W=$3; H=$4; WB=$5; TF=$6; TR=$7; KIT=$8; python3 -I $F/stage1p.py $c/model_parts.glb $c/parts.npz $L $W $H > $c/wheels.json && timeout 900 python3 $F/stage2.py $c/parts.npz $c/wheels.json $KIT $c/game.glb --wb=$WB --tyre_f=$TF --tyre_r=$TR --body_tris=160000 --root=${c}_photo --smooth=6 2>&1 | grep "TRIS\|rror" | grep -v "Draco\|MeshOpt"; echo $c scale $(python3 -c "import json;print(json.load(open('$c/wheels.json'))['scale'])"); }
run f40 4.358 1.970 1.124 2.450 0.314,0.245 0.333,0.335 $D/exo_f40_v3.glb &
run f458 4.527 1.937 1.213 2.650 0.336,0.235 0.357,0.295 $D/exo_f458_v3.glb &
run c8w 4.630 1.933 1.234 2.723 0.327,0.245 0.3455,0.305 $D/exo_c8_v3.glb &
wait
