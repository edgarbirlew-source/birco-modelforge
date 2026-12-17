#!/bin/bash
# Milo v5 fix pipeline: SRC = Rig-it rigged Milo v5 (Drive Lifeucate/GLB Files/Milo Rigging/job-20261214T210458Z-df4d72.glb,
# sha256 c3eb21f1f0fcf39cbe9ce442f23981cf604e20caaec63987053a559e5c534cfb). Needs node, python3 (numpy scipy pillow opencv pyfqmr)
# and Blender as the bpy module in a Python 3.11 venv:  uv venv -p 3.11 $BPY && VIRTUAL_ENV=$BPY uv pip install bpy==4.5.3 scipy
set -e
SRC=$1; OUT=${2:-milo_v5_rigged.glb}; H=$(cd "$(dirname "$0")" && pwd)
export MILO_WORK=${MILO_WORK:-/tmp/milo}; W=$MILO_WORK; mkdir -p $W/closet; BPY=${BPY:-/tmp/bpyenv}
SHEET_H=1.28                                         # Milo master profile sheet height in metres
python3 $H/vcol.py $SRC                              # 0 vertex colours from the texture
node $H/head_weights.mjs $SRC $W/s1.glb 0.31 0.40    # 1 head and neck weights (PR #757)
$BPY/bin/python $H/heat_weights.py -- $W/s1.glb $W/heat.npz     # 2 bone-heat weights, bone tails fixed first
python3 $H/apply_arm_weights.py $W/s1.glb $W/heat.npz $W/s2.glb # 3 use them for arms, shoulders, elbows only
python3 $H/forelock.py $W/s2.glb $W/s3.glb           # 4 remove the forehead hair clump, inpaint the forehead
python3 $H/split_parts.py $W/s3.glb $W/s4.glb        # 5 layers: body, hair, top, bottoms
python3 $H/closet.py $W/s4.glb $W/closet             # 6 closet: bald scalp, bare chest
S=$(python3 -c "import sys;sys.path.insert(0,'$H');from load import *;g,B,P,*_=load('$W/s4.glb');print($SHEET_H/(P[:,1].max()-P[:,1].min()))")
DY=$(python3 -c "import sys;sys.path.insert(0,'$H');from load import *;g,B,P,*_=load('$W/s4.glb');print(-$S*P[:,1].min())")
python3 $H/scale.py $W/s4.glb $OUT $S $DY            # 7 scale the rig root to the sheet height, feet on the ground (y=0)
python3 $H/clip_twist.py $OUT $W/s8.glb 20       # 8 cap arm twist in every move (Cheer wrung the shoulders)
python3 $H/facerig.py $W/s8.glb $OUT                # 9 face controls (look, jaw, smile, frown, brows; FACE_LIDS=1 adds blink) + eye.L/eye.R anchors for glasses
python3 $H/arm_rig.py $OUT $W/s10.glb                # 10 shoulder (collarbone) bones; Wave and Cheer re-authored (palms forward, elbows bend)
python3 $H/armpit_paint.py $W/s10.glb $W/s11.glb      # 11 lift the armpit shadow baked into the texture (shows once the arms go up)
python3 $H/garment.py $W/s11.glb $W/s12.glb          # 11b clean tank top: plain colour, smoothed edges with a rolled binding, skin liner, shirt print off the skin
python3 $H/climb.py $W/s12.glb $W/s13.glb            # 11c Climb move (hand over hand, other knee up)
python3 $H/shoulders.py $W/s13.glb $W/s13b.glb         # 11c2 shoulders keep their shape with the arms up: tank top armhole rides up with the arm, harmonic shoulder weights, hidden skin shards dropped
python3 $H/eyeballs.py $W/s13b.glb $OUT              # 11d real eyes: carve the painted eyes, round eyeballs that turn, lids (EYE_BLINK=1 adds blink)
python3 $H/../speech/visemes.py $OUT $W/s14.glb && mv $W/s14.glb $OUT   # 11e speech mouth shapes (funnel, pucker, stretch, press, lip roll + 15 viseme_* shapes); last step on the body
for f in hair__bald top__bare; do python3 $H/scale.py $W/closet/$f.glb $W/closet/${f}_scaled.glb $S $DY; done
python3 $H/arm_rig.py $W/closet/top__bare_scaled.glb $W/closet/top__bare_arms.glb   # closet top follows the shoulder bones too
python3 $H/pose_check.py $OUT $SHEET_H --json $W/pose_check.json   # 12 GATE: height, shoulders, elbows, palms, lift, twist, eye anchors, face, forehead
python3 $H/measure.py $W/s1.glb $W/s2.glb            # deformation numbers (torso drift, collapsed/stretched triangles)
sha256sum $OUT
