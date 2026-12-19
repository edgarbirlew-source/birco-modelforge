#!/bin/bash
# Lifeucate character fix pipeline (Milo v5 steps for any character).
# usage: run_character.sh ID SRC.glb OUT.glb
#   ID  = a character id in characters.json (height); optional settings in characters/ID.env
#   SRC = the Rig-it rigged Rodin build of that character (same recipe as Milo v5)
# Steps and scripts are Milo's (milo/README.md). Thresholds are applied in "Milo frame" (milo/frame.py),
# the head band comes from the character's own neck and head joints, and the forehead-clump repair runs only
# when characters/ID.env sets LOCK_COMPONENTS (it is a fix for one model's defect, not a general step).
set -e
ID=$1; SRC=$(realpath "$2"); OUT=$(realpath -m "$3"); H=$(cd "$(dirname "$0")" && pwd); M=$H/milo
export MILO_WORK=${MILO_WORK:-/tmp/lifeucate/$ID}; W=$MILO_WORK; mkdir -p $W/closet; BPY=${BPY:-/tmp/bpyenv}
[ -f $H/characters/$ID.env ] && source $H/characters/$ID.env
SHEET_H=$(python3 -c "import json;c=[c for c in json.load(open('$H/characters.json'))['characters'] if c['id']=='$ID'][0];print(c['height_cm']/100)")
read LO HI <<<"${BAND:-$(cd $M && python3 -c "from load import *;from frame import Frame;g,B,P,*_=load('$SRC');print(*Frame(g,P).band())")}"
[ -n "$HI" ] || { echo "could not read the neck and head joints of $SRC"; exit 1; }
echo "$ID: sheet height $SHEET_H m, head band $LO to $HI"
python3 $M/vcol.py $SRC
node $M/head_weights.mjs $SRC $W/s1.glb $LO $HI
$BPY/bin/python $M/heat_weights.py -- $W/s1.glb $W/heat.npz
python3 $M/apply_arm_weights.py $W/s1.glb $W/heat.npz $W/s2.glb
if [ -n "$LOCK_COMPONENTS" ]; then python3 $M/forelock.py $W/s2.glb $W/s3.glb; else cp $W/s2.glb $W/s3.glb; fi
python3 $M/split_parts.py $W/s3.glb $W/s4.glb
python3 $M/closet.py $W/s4.glb $W/closet
S=$(python3 -c "import sys;sys.path.insert(0,'$M');from load import *;g,B,P,*_=load('$W/s4.glb');print($SHEET_H/(P[:,1].max()-P[:,1].min()))")
DY=$(python3 -c "import sys;sys.path.insert(0,'$M');from load import *;g,B,P,*_=load('$W/s4.glb');print(-$S*P[:,1].min())")
python3 $M/scale.py $W/s4.glb $W/s7.glb $S $DY          # scale to the sheet height, feet on y=0
python3 $M/clip_twist.py $W/s7.glb $W/s8.glb ${TWIST:-20}  # cap arm twist in every move (Cheer wrung Milo's shoulders)
if ! python3 $M/facerig.py $W/s8.glb $W/s9.glb; then      # face shapes + eye.L/eye.R anchors (needs painted eyes and mouth)
  echo "NOTE $ID: facerig could not find painted eyes or mouth; no face controls on this build"; cp $W/s8.glb $W/s9.glb; fi
python3 $M/arm_rig.py $W/s9.glb $W/s10.glb                  # shoulder bones; Wave and Cheer re-authored (palms forward, elbows bend)
python3 $M/armpit_paint.py $W/s10.glb $OUT                 # lift the arms-down armpit shadow baked into the texture
for f in hair__bald top__bare; do python3 $M/scale.py $W/closet/$f.glb $W/closet/${f}_scaled.glb $S $DY; done
python3 $M/arm_rig.py $W/closet/top__bare_scaled.glb $W/closet/top__bare_arms.glb
python3 $M/measure.py $W/s1.glb $W/s2.glb
sha256sum $OUT
# GATE (milo/pose_check.py, LESSONS.md): a character that fails stops here, before any review render or upload
if ! python3 $M/pose_check.py $OUT $SHEET_H --json $W/pose_check.json; then
  echo "STOP $ID: pose_check failed, see $W/pose_check.json; do not render or send for review"; exit 1; fi
echo "PASS $ID: pose_check passed"
