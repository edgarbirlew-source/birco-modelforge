#!/bin/bash
# Milo v6: numpy-only fix pass on milo_v5_final.glb (eyes, shoulders/arms, tank top). v5 stays untouched for rollback.
# Usage: tools/lifeucate/milo/v6/run_v6.sh  -> writes host/public/models/data/milo_v6.glb
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$H/../../../.." && pwd)
SRC=$ROOT/host/public/models/data/milo_v5_final.glb; OUT=$ROOT/host/public/models/data/milo_v6.glb
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
python3 "$H/pivot.py" "$SRC" "$T/1.glb" 0.121,0.813,0.004          # 1 shoulder joint moved inside the shoulder (was on the skin surface)
python3 "$H/eyes.py" "$T/1.glb" "$T/2.glb"                          # 2 socket refit to a round eyeball, right eyeball = mirrored left
python3 "$H/paint.py" "$T/2.glb" "$T/3.glb"                         # 3 old rim paint around the sockets repainted to skin
python3 "$H/armaxis.py" "$T/3.glb" "$T/4.glb"                       # 4 upper arm follows the arm bone, not 50/50 with the chest
FULL=1 IT=30 python3 "$H/shirt.py" "$T/4.glb" "$T/5.glb"           # 5 tank top weights from the body, smooth neckline/armhole edges
NB=32 ST=0.008 SA=1.5 SB=1.1 SC=1.1 TP=4 CAP=0.45 CUTX=0.02 python3 "$H/arm.py" "$T/5.glb" "$T/6.glb"   # 6 each upper arm rebuilt as one closed tube (was an open ragged half-shell)
KEEP=0 python3 "$H/shirtfix.py" "$T/6.glb" "$T/7.glb"              # 7 shirt does not follow the arm bones; loose armpit patch and hidden inner liner removed
TR=0.10 python3 "$H/torso.py" "$T/7.glb" "$OUT"                     # 8 skin under the shirt behind each armhole, so armholes show skin, not see-through
sha256sum "$OUT"
python3 - "$OUT" <<'PY'
import sys,json,struct
b=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',b[12:16])[0]; g=json.loads(b[20:20+n])
t=sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives'])
print('triangles',t); assert t<100000,'over the 100k LOD0 limit (R8)'
PY
