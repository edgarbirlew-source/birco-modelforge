#!/bin/bash
# AI 3D pipeline, vehicle finish: Rodin GLB -> Cross Country Chaos car GLB (separate wheels, paint class, budgets).
# usage: bash run_vehicle.sh rodin.glb out.glb LENGTH_M Y_FRONT Y_REAR Z_AXLE WHEEL_R [BODY_TRIS=58000] [WHEEL_TRIS=6500] [X_IN=0.24]
# Axle positions and wheel radius are in the raw model's units. First guess without renders (2026-11-26):
#   python3 vehicle/find_wheels.py rodin.glb  -> y_front, y_rear, z_axle, r (positions within ~1-7 cm on the game cars;
#   radius can read up to ~20 % large, so check it on a views_any.py side render before the finish).
# needs: pip install bpy==5.3.0 ; bun (for the game-loader check, with a car-game checkout in $CAR_GAME)
set -euo pipefail; D=$(cd "$(dirname "$0")" && pwd); P=${PYTHON:-python3}
$P $D/vehicle/car_fit.py -- "$1" "$2" "$3" "$4" "$5" "$6" "$7" "${8:-58000}" "${9:-6500}" "${10:-0.24}"
$P $D/vehicle/car_matviz.py -- "$2" "$(dirname "$(realpath "$2")")/matviz.png"
[ -n "${CAR_GAME:-}" ] && bun $D/vehicle/check_glb.mjs "$CAR_GAME" "$2"
echo "done: $2 ($(stat -c%s "$2") bytes; must stay under 3.4 MB to push through the Composio proxy, 15 MB game limit)"
