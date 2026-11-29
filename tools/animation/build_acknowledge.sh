#!/usr/bin/env bash
# Build the two Season 1 animation-only profiles with local Blender and ModelForge's GLB decoder.
set -euo pipefail

if [[ $# -ne 1 ]]; then
  printf 'Usage: bash tools/animation/build_acknowledge.sh OUTPUT_DIR\n' >&2
  exit 2
fi

root="$(cd "$(dirname "$0")/../.." && pwd)"
mkdir -p "$1"
output="$(cd "$1" && pwd)"
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT
"${MODEL_FORGE_BLENDER:-blender}" --version

for profile in cohen dumpy_v2; do
  node --input-type=module - "$root/host/edit-engine.mjs" \
    "$root/host/public/models/data/$profile.glb" "$temp/$profile.glb" <<'JS'
import { readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const [engine, input, output] = process.argv.slice(2);
const { readGLB, writeGLB } = await import(pathToFileURL(engine));
writeFileSync(output, writeGLB(await readGLB(readFileSync(input))));
JS

  "${MODEL_FORGE_BLENDER:-blender}" -b -t 2 --python-exit-code 2 \
    --python "$root/tools/animation/export_acknowledge.py" -- \
    "$root" "$temp/$profile.glb" "$output/$profile-acknowledge"
done
