#!/bin/bash
# Milo v7: put back the v5_speech head (face, painted eyes, 40 talking/face shapes) that was close to the sheet,
# on the v6 shoulder rig, arms and tank top that fixed the arms-up tearing. Hair is its own material ("hair") for recolour.
# numpy + scipy + Pillow only, CPU, no outside tools. v5_speech and v6 stay untouched for rollback.
# Usage: tools/lifeucate/milo/v7/run_v7.sh  -> writes host/public/models/data/milo_v7.glb
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$H/../../../.." && pwd)
D=$ROOT/host/public/models/data
T=$(mktemp --suffix=.glb); trap 'rm -f "$T"' EXIT
CUT=0.9 python3 "$H/merge.py" "$D/milo_v5_speech.glb" "$D/milo_v6.glb" "$T"
# armpits: underarm skin follows the raised arm; the skin patch inside each armhole gets one even shade (no fan streaks)
MK=9 MF=5 INS=0 NX=0.6 NY=-0.8 python3 "$H/armpit.py" "$T" "$D/milo_v7.glb"
sha256sum "$D/milo_v7.glb"
python3 - "$D/milo_v7.glb" <<'PY'
import sys,json,struct
b=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',b[12:16])[0]; g=json.loads(b[20:20+n])
t=sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives'])
print('triangles',t); assert t<100000,'over the 100k LOD0 limit (R8)'
PY
