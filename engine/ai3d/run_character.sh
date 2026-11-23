#!/bin/bash
# AI 3D pipeline, character finish: Rodin GLB (T-pose) -> rigged, animated, game-ready GLB.
# usage: bash run_character.sh rodin.glb OUT_DIR HEIGHT_M [DECIMATE_RATIO=0.34] [TAIL="0,0,0,10,80,0"]
# needs: pip install bpy==5.3.0 ; npm i -g @gltf-transform/cli (or set GLTF_TRANSFORM)
# Rig and clips follow the Recon game contract (README.md). Steps 3 to 6 are the clean-up passes that fixed
# Recon v2 (one tail, clean cheer, no shoulder-strap stretch); re-check them on a new character's renders.
set -euo pipefail; D=$(cd "$(dirname "$0")" && pwd); C=$D/character; P=${PYTHON:-python3}; GT=${GLTF_TRANSFORM:-gltf-transform}
SRC=$1; OUT=$2; H=$3; R=${4:-0.34}; TAIL=${5:-0,0,0,10,80,0}; mkdir -p "$OUT"; cd "$OUT"
$P $C/prep_mesh.py -- "$SRC" mesh.blend "$H" "$R"           # 1 scale to height, feet at z=0, centre, decimate
$P $C/recon_rig.py -- mesh.blend rigged.blend               # 2 armature with game bone names + heat weights
$P $C/upperarm_islands.py -- rigged.blend w1.blend apply    # 3 keep upper-arm weights off the torso (sleeves kept)
$P $C/cut_hand_body.py -- w1.blend w2.blend                 # 4 cut faces that bridge hands to hips/legs
$P $C/fix_tail.py -- w2.blend w3.blend "$TAIL"              # 5 tail chain: one tail, tip does not curl back
$P $C/weights_smooth.py -- w3.blend rigged_final.blend      # 6 smooth upper-body weights, 4 influences max
$P $C/recon_anim.py -- rigged_final.blend anim.blend        # 7 clips: cheer idle interact point run sit walk
$P $C/export_glb.py -- anim.blend raw.glb                   # 8 GLB with all actions
$GT optimize raw.glb model.glb --compress meshopt --texture-compress webp --texture-size 1024
base64 -w0 model.glb > model.glb.txt
for a in cheer walk; do $P $D/anim_strip.py -- model.glb "preview_$a" $a 6 q 360 || true; done
echo "done: $OUT/model.glb ($(stat -c%s model.glb) bytes)"
