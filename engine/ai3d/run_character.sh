#!/usr/bin/env bash
# Image-to-3D character -> game-ready rigged GLB (Recon Games rig). Usage:
#   run_character.sh source.glb out_dir height_m [decimate=0.34] [fix_tail=0,0,0,10,80,0]
# needs: pip install bpy==5.3.0 ; npm i -g @gltf-transform/cli (or set GLTF_TRANSFORM)
# v4 (2026-11-23): one rebuilt round tail, small belt pieces follow the hips, leg weights fade above the hip,
#   colour re-baked from the full-res source onto padded islands (no blocky smears), no metal map (dark-from-behind fix).
set -euo pipefail; D=$(cd "$(dirname "$0")" && pwd); C=$D/character; P=${PYTHON:-python3}; GT=${GLTF_TRANSFORM:-gltf-transform}
SRC=$(readlink -f "$1"); OUT=$2; H=$3; R=${4:-0.34}; TAIL=${5:-0,0,0,10,80,0}; mkdir -p "$OUT"; cd "$OUT"
$P $C/prep_mesh.py -- "$SRC" mesh.blend "$H" "$R"           # 1 scale to height, feet at z=0, centre, decimate
$P $C/recon_rig.py -- mesh.blend rigged.blend               # 2 armature with game bone names + heat weights
$P $C/upperarm_islands.py -- rigged.blend w1.blend apply    # 3 keep upper-arm weights off the torso (sleeves kept)
$P $C/cut_hand_body.py -- w1.blend w2.blend                 # 4 cut faces that bridge hands to hips/legs
$P $C/fix_tail.py -- w2.blend w3.blend "$TAIL"              # 5 tail chain weights
$P $C/rebuild_tail.py -- w3.blend w4.blend                  # 6 replace the AI tail pieces with one round ringed tail (curve in the script)
$P $C/weights_smooth.py -- w4.blend w5.blend                # 7 smooth upper-body weights, 4 influences max
$P $C/spatial_smooth.py -- w5.blend w6.blend 0.025 10       # 8 touching jacket pieces move together (no shoulder tears)
$P $C/fix_weights.py -- w6.blend w7.blend                   # 9 belt pouches rigid to hips; leg weights fade above the hip joint
$P $C/rebake.py -- w7.blend "$SRC" rigged_final.blend 2048  # 10 clean colour bake, matte, no metal/normal maps
$P $C/recon_anim.py -- rigged_final.blend anim.blend        # 11 clips: cheer idle interact point run sit walk
$P $C/stretch.py -- anim.blend | grep STRETCH | head -5     # 12 report the most stretched pieces across all moves
$P $C/export_glb.py -- anim.blend raw.glb                   # 13 GLB with all actions
$GT optimize raw.glb model.glb --compress meshopt --texture-compress webp --texture-size 2048
base64 -w0 model.glb > model.glb.txt
$P $C/look.py -- anim.blend preview_sit.jpg sit 0.5 front,side,back,bq 360 || true
echo "done: $OUT/model.glb ($(stat -c%s model.glb) bytes)"
