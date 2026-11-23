"""Check the AI 3D pipeline models listed on /models/ (host/public/models/library.json).

For every entry: the GLB exists and matches its sha256, no listed check is marked failed (false), and the file
passes its consumer contract again: characters = the Recon Games rig (bones, armature, mesh, clips, one tail);
vehicles = car-game contract (body + four wheel_* nodes, paint_body material, no meshopt/Draco/quantization, 15 MB max).
The deeper vehicle check that runs the game's own loader is engine/ai3d/vehicle/check_glb.mjs (needs the car-game repo).

    python tools/models_check.py
"""
import hashlib, json, os, struct, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
LIB = os.path.join(ROOT, 'host', 'public', 'models')
BONES = ['hips', 'spine', 'chest', 'neck', 'head'] + [f'{p}.{s}' for p in ('upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot') for s in 'LR'] + ['tail1', 'tail2', 'tail3']
CLIPS = {'cheer', 'idle', 'interact', 'point', 'run', 'sit', 'walk'}
CAR_EXT_OK = {'KHR_materials_unlit', 'KHR_texture_transform', 'KHR_materials_emissive_strength', 'EXT_texture_webp', 'KHR_materials_specular', 'KHR_materials_ior'}


def gltf(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
    return b, json.loads(b[20:20 + n])


def main():
    lib = json.load(open(os.path.join(LIB, 'library.json')))
    fails = []
    for m in lib['models']:
        p = os.path.join(LIB, m['glb'])
        if not os.path.isfile(p): fails.append(f"{m['id']}: {m['glb']} missing"); continue
        b, j = gltf(p)
        if hashlib.sha256(b).hexdigest() != m['sha256']: fails.append(f"{m['id']}: sha256 differs from library.json")
        for name, ok in m.get('checks', []):
            if ok is False: fails.append(f"{m['id']}: check failed: {name}")
        names = [x.get('name') for x in j.get('nodes', [])]
        if m['kind'] == 'character':
            miss = [x for x in BONES if x not in names]
            if miss: fails.append(f"{m['id']}: missing bones {miss}")
            if 'recon_rig' not in names: fails.append(f"{m['id']}: no armature recon_rig")
            if 'geometry_0' not in names and not any(x.get('name') == 'geometry_0' for x in j.get('meshes', [])): fails.append(f"{m['id']}: no mesh geometry_0")
            clips = {a.get('name') for a in j.get('animations', [])}
            if not CLIPS <= clips: fails.append(f"{m['id']}: missing moves {sorted(CLIPS - clips)}")
            if len([x for x in names if x and x.startswith('tail')]) != 3: fails.append(f"{m['id']}: tail chain is not exactly tail1-3")
        elif m['kind'] == 'vehicle':
            wheels = [x for x in names if x and x.startswith('wheel')]
            if len(wheels) != 4: fails.append(f"{m['id']}: {len(wheels)} wheel nodes, want 4")
            if not any(x.get('name') == 'paint_body' for x in j.get('materials', [])): fails.append(f"{m['id']}: no paint_body material")
            bad = set(j.get('extensionsUsed', [])) - CAR_EXT_OK
            if bad: fails.append(f"{m['id']}: extensions the game does not load: {sorted(bad)}")
            if len(b) > 15 * 1024 * 1024: fails.append(f"{m['id']}: over 15 MB")
        print(('PASS ' if not [f for f in fails if f.startswith(m['id'] + ':')] else 'FAIL ') + m['id'], f'{len(b):,} bytes')
    for f in fails: print('BLOCK', f)
    print(f"{len(lib['models'])} models, {len(fails)} blocking problems")
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
