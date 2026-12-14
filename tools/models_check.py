"""Check the AI 3D pipeline models listed on /models/ (host/public/models/library.json).

For every entry: the GLB exists and matches its sha256, no listed check is marked failed (false), and the file
passes its consumer contract again: characters = the Recon Games rig (bones, armature, mesh, clips, one tail), or the rig a character lists under "rig" (armature, bones, clips);
vehicles = car-game contract (body + four wheel_* nodes, paint_body material, no meshopt/Draco/quantization, 15 MB max);
a vehicle marked "use": "viewer" (a full-detail copy for /models/ only, up to 40 MB) may use KHR_mesh_quantization, EXT_meshopt_compression and KHR_materials_clearcoat and must say where the game copy stands.
kind "bike" (motorcycles and the trike, category vehicles) needs 2 or 3 wheel_* nodes, paint_body, car-game extensions only, 15 MB max and a "Game copy" line.
kind "boat" (car-game boats, category vehicles) needs a paint* material, no node named wheel, no required extension the game lacks, 15 MB max and a "Game copy" line.
A vehicle marked "use": "preview" (a draft shown on /models/ and in the vehicle viewer, e.g. the GT40 and the F-350) skips the
car-game contract but needs at least 4 wheel nodes, a paint* material (the viewer's paint colour works on it), 15 MB max
and a "Game copy" line that says where the game copy stands.
The deeper vehicle check that runs the game's own loader is engine/ai3d/vehicle/check_glb.mjs (needs the car-game repo).

    python tools/models_check.py
"""
import hashlib, json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb_quality_gate
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
LIB = os.path.join(ROOT, 'host', 'public', 'models')
BONES = ['hips', 'spine', 'chest', 'neck', 'head'] + [f'{p}.{s}' for p in ('upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot') for s in 'LR'] + ['tail1', 'tail2', 'tail3']
CLIPS = {'cheer', 'idle', 'interact', 'point', 'run', 'sit', 'walk'}
CAR_EXT_OK = {'KHR_materials_unlit', 'KHR_texture_transform', 'KHR_materials_emissive_strength', 'EXT_texture_webp', 'KHR_materials_specular', 'KHR_materials_ior'}

# characters that predate the quality gate: they get the triangle budget only. Anything not listed gets the full mesh gate.
LEGACY_CHARACTERS = {'recon_v7', 'chip_v3', 'doda', 'soy_v2', 'cohen', 'cohen_talk_v1', 'cohen_talk_v2', 'cohen_full13_talk_fixed', 'cohen_avatar_v6', 'cohen_layers_v1', 'dumpy_v2', 'elijah_v2'}
# heavy people avatars that are shown in the viewer only (not placed in a game); a new one needs `tri_waiver` in library.json instead
LEGACY_TRI_WAIVER = {'cohen_full13_talk_fixed': 'viewer-only avatar, not used in a game', 'cohen_avatar_v6': 'viewer-only avatar, not used in a game', 'cohen_layers_v1': 'viewer-only layered avatar, not used in a game'}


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
        if m['kind'] == 'character' and m.get('rig'):
            # other Season 1 characters (Chip, D.O.D.A., Soy, Cohen, Dumpy, Elijah) carry their own rig contract in library.json
            rig = m['rig']
            miss = [x for x in rig['bones'] if x not in names]
            if miss: fails.append(f"{m['id']}: missing bones {miss}")
            if rig['armature'] not in names: fails.append(f"{m['id']}: no armature {rig['armature']}")
            # layered people ("layers" listed) have one mesh per layer instead of geometry_0, checked below
            if not m.get('layers') and 'geometry_0' not in names and not any(x.get('name') == 'geometry_0' for x in j.get('meshes', [])): fails.append(f"{m['id']}: no mesh geometry_0")
            clips = {a.get('name') for a in j.get('animations', [])}
            if not set(rig['clips']) <= clips: fails.append(f"{m['id']}: missing moves {sorted(set(rig['clips']) - clips)}")
        elif m['kind'] == 'character' and m.get('fixed_copy_of'):
            # Edgar 2026-11-30: a fixed copy of an owner's upload keeps the upload's own build (one piece, face clips only);
            # it must name the upload it fixes and say it has no body rig
            fc = m['fixed_copy_of']
            if not fc.get('names') or not fc.get('sha256'): fails.append(f"{m['id']}: fixed_copy_of must name the upload (names and sha256)")
            if not any(c[1] is None and 'no body rig' in c[0] for c in m.get('checks', [])): fails.append(f"{m['id']}: a fixed upload copy must say it has no body rig")
        elif m['kind'] == 'character':
            miss = [x for x in BONES if x not in names]
            if miss: fails.append(f"{m['id']}: missing bones {miss}")
            if 'recon_rig' not in names: fails.append(f"{m['id']}: no armature recon_rig")
            if 'geometry_0' not in names and not any(x.get('name') == 'geometry_0' for x in j.get('meshes', [])): fails.append(f"{m['id']}: no mesh geometry_0")
            clips = {a.get('name') for a in j.get('animations', [])}
            if not CLIPS <= clips: fails.append(f"{m['id']}: missing moves {sorted(CLIPS - clips)}")
            if len([x for x in names if x and x.startswith('tail')]) != 3: fails.append(f"{m['id']}: tail chain is not exactly tail1-3")
        elif m['kind'] == 'bike':
            # motorcycles and the trike (car-game bike: true / 53_trike): 2 or 3 wheel_* nodes, paint_body, car-game extensions only
            wheels = [x for x in names if x and x.startswith('wheel')]
            if len(wheels) not in (2, 3): fails.append(f"{m['id']}: {len(wheels)} wheel nodes, want 2 (bike) or 3 (trike)")
            if any('wheel' in (x or '').lower() for x in names if x not in wheels): fails.append(f"{m['id']}: a non-wheel node is named wheel (the game would spin it)")
            if not any(x.get('name') == 'paint_body' for x in j.get('materials', [])): fails.append(f"{m['id']}: no paint_body material")
            bad = set(j.get('extensionsUsed', [])) - CAR_EXT_OK
            if bad: fails.append(f"{m['id']}: extensions the game does not load: {sorted(bad)}")
            if not any(c[1] is None and 'Game copy' in c[0] for c in m.get('checks', [])): fails.append(f"{m['id']}: bike must say where the game copy stands")
            if len(b) > 15 * 1024 * 1024: fails.append(f"{m['id']}: over 15 MB")
        elif m['kind'] == 'vehicle' and m.get('use') == 'preview':
            if len([x for x in names if x and x.startswith('wheel')]) < 4: fails.append(f"{m['id']}: fewer than 4 wheel nodes")
            if not any((x.get('name') or '').startswith('paint') for x in j.get('materials', [])): fails.append(f"{m['id']}: no paint material for the viewer")
            if not any(c[1] is None and 'Game copy' in c[0] for c in m.get('checks', [])): fails.append(f"{m['id']}: preview car must say where the game copy stands")
            if len(b) > 15 * 1024 * 1024: fails.append(f"{m['id']}: over 15 MB")
        elif m['kind'] == 'boat':
            # boats (car-game drive 'boat'): no wheels; the game spins any node named *wheel*, so none may carry it
            if any('wheel' in (x or '').lower() for x in names): fails.append(f"{m['id']}: a boat node is named wheel (the game would spin it)")
            if not any((x.get('name') or '').startswith('paint') for x in j.get('materials', [])): fails.append(f"{m['id']}: no paint material (the game repaints paint*)")
            bad = set(j.get('extensionsRequired', [])) - CAR_EXT_OK - {'KHR_mesh_quantization'}
            if bad: fails.append(f"{m['id']}: required extensions the game does not load: {sorted(bad)}")
            if not any(c[1] is None and 'Game copy' in c[0] for c in m.get('checks', [])): fails.append(f"{m['id']}: boat must say where the game copy stands")
            if len(b) > 15 * 1024 * 1024: fails.append(f"{m['id']}: over 15 MB")
        elif m['kind'] == 'vehicle':
            wheels = [x for x in names if x and x.startswith('wheel')]
            if len(wheels) != 4: fails.append(f"{m['id']}: {len(wheels)} wheel nodes, want 4")
            if not any(x.get('name') == 'paint_body' for x in j.get('materials', [])): fails.append(f"{m['id']}: no paint_body material")
            bad = set(j.get('extensionsUsed', [])) - CAR_EXT_OK - ({'KHR_mesh_quantization', 'KHR_materials_clearcoat', 'EXT_meshopt_compression'} if m.get('use') == 'viewer' else set())  # viewer copies may be quantized, meshopt-packed (all three viewers decode it) and clearcoated
            if bad: fails.append(f"{m['id']}: extensions the game does not load: {sorted(bad)}")
            if m.get('use') == 'viewer' and not any(c[1] is None and 'Game copy' in c[0] for c in m.get('checks', [])): fails.append(f"{m['id']}: viewer-only car must say where the game copy stands")
            # Edgar 2026-11-27: full-detail viewer cars need far more polygons for their curves and cuts (game copies stay light)
            lim = 40 if m.get('use') == 'viewer' else 15
            if len(b) > lim * 1024 * 1024: fails.append(f"{m['id']}: over {lim} MB")
        # a model may read meshes from a file already in the repo (cohen_talk_v1 reads the approved talking Cohen): it must be there, unchanged
        for bf in [x for x in j.get('buffers', []) if x.get('uri') and not x['uri'].startswith('data:')]:
            src = os.path.normpath(os.path.join(os.path.dirname(p), bf['uri']))
            if not src.startswith(os.path.normpath(os.path.join(LIB, '..')) + os.sep) or not os.path.isfile(src): fails.append(f"{m['id']}: buffer {bf.get('uri')} missing"); continue
            if hashlib.sha256(open(src, 'rb').read()).hexdigest() != (bf.get('extras') or {}).get('sha256'): fails.append(f"{m['id']}: {bf['uri']} changed since this model was built; rebuild it")
        print(('PASS ' if not [f for f in fails if f.startswith(m['id'] + ':')] else 'FAIL ') + m['id'], f'{len(b):,} bytes')
    # Edgar 2026-11-30: full-detail characters (use: viewer, e.g. the talking Cohen) get their own, higher triangle limit in
    # Perceptifx (character_viewer); they must be people/characters that say so in their checks
    for m in lib['models']:
        if m.get('kind') == 'character' and m.get('use') == 'viewer' and not any('Full-detail character' in c[0] for c in m.get('checks', [])):
            fails.append(f"{m['id']}: a full-detail (viewer) character must say so in its checks")
    # 2026-12-14 (MF-UCATE-20261214-CHIBI): triangle budget guard and quality gate. The first Workbench test character (Curly Haired Girl,
    # 300,000 triangles, noisy lumpy hair, holes, speckles, blank face) was too heavy for a phone and unreadable. A character that is not
    # viewer-only or preview must be under the character budget (60,000 triangles). Characters added after this date also pass the mesh
    # quality gate (non-manifold, speckle shells, noisy surface, holes; tools/glb_quality_gate.py). A waiver is a `tri_waiver` string in the
    # library entry (why it is allowed to be heavy) and is reviewed like any other change.
    for m in lib['models']:
        if m.get('kind') != 'character': continue
        if m.get('use') in ('viewer', 'preview'): continue
        waiver = m.get('tri_waiver') or LEGACY_TRI_WAIVER.get(m['id'])
        p = os.path.join(LIB, m['glb'])
        if not os.path.isfile(p): continue
        errs, info = glb_quality_gate.check(p, 'character', waiver=waiver)
        if m['id'] in LEGACY_CHARACTERS: errs = [e for e in errs if 'budget' in e]  # budget only for the 12 characters that predate the gate
        for e in errs: fails.append(f"{m['id']}: quality gate: {e}")
        print(('PASS ' if not errs else 'FAIL ') + f"gate {m['id']}: {info['tris']:,} triangles" + (' (waived: ' + waiver + ')' if waiver else ''))
    # categories: every library model sits in a known category
    cats = {c['id'] for c in lib.get('categories', [])}
    for m in lib['models']:
        if m.get('category') not in cats: fails.append(f"{m['id']}: category {m.get('category')!r} is not one of {sorted(cats)}")
        # Edgar 2026-11-28: avatars of real people sit in People, not Characters (cartoon/game characters)
        if (m.get('kind') == 'avatar' or '_avatar' in m['id']) and m.get('category') != 'people': fails.append(f"{m['id']}: a person avatar belongs in the People category")
    # Edgar 2026-11-28: person avatars are built in layers (hair, clothes, shoes swap). New People characters must list
    # their layers; every listed layer is a node with extras mf_layer, and the wardrobe file shares the avatar's rig.
    for m in lib['models']:
        if m.get('category') != 'people' or m.get('kind') != 'character' or m.get('fixed_copy_of'): continue
        if not m.get('layers'):
            if m.get('date', '') > '2026-11-28': fails.append(f"{m['id']}: person avatars are built in layers (list them under \"layers\")")
            continue
        b, j = gltf(os.path.join(LIB, m['glb']))
        have = {(x.get('extras') or {}).get('mf_layer') for x in j.get('nodes', [])}
        bones = {j['nodes'][i].get('name') for s in j.get('skins', []) for i in s['joints']}
        # Edgar 2026-11-29: a closet lists every hairstyle, top, bottom and shoe as its own GLB on the avatar's rig
        if m.get('closet'):
            cp = os.path.join(LIB, m['closet'])
            if not os.path.isfile(cp): fails.append(f"{m['id']}: closet {m['closet']} missing"); continue
            items = json.load(open(cp)).get('items', [])
            for L in {it.get('layer') for it in items}:
                if L not in m['layers']: fails.append(f"{m['id']}: closet layer {L} is not listed in layers")
            for L in m['layers']:
                if L not in have and not any(it.get('layer') == L and it.get('default') for it in items):
                    fails.append(f"{m['id']}: layer {L} has no default closet item")
            for it in items:
                if it.get('none'): continue   # e.g. bald: nothing worn, no file
                ip = os.path.join(os.path.dirname(cp), it.get('file', ''))
                if not os.path.isfile(ip): fails.append(f"{m['id']}: closet item {it.get('file')} missing"); continue
                _, w = gltf(ip)
                ex = [(x.get('extras') or {}) for x in w.get('nodes', []) if (x.get('extras') or {}).get('mf_option')]
                if not any(e.get('mf_layer') == it.get('layer') and e.get('mf_option') == it.get('id') for e in ex):
                    fails.append(f"{m['id']}: closet item {it.get('file')} has no node tagged {it.get('layer')}/{it.get('id')}")
                wb = {w['nodes'][i].get('name') for s in w.get('skins', []) for i in s['joints']} - {'neutral_bone'}
                if wb - bones: fails.append(f"{m['id']}: closet item {it.get('id')} uses bones the avatar lacks: {sorted(wb - bones)[:5]}")
            have |= {it.get('layer') for it in items}
        for L in m['layers']:
            if L not in have: fails.append(f"{m['id']}: layer {L} has no node with mf_layer")
        if m.get('wardrobe'):
            wp = os.path.join(LIB, m['wardrobe'])
            if not os.path.isfile(wp): fails.append(f"{m['id']}: wardrobe {m['wardrobe']} missing"); continue
            _, w = gltf(wp)
            opts = [(x.get('extras') or {}) for x in w.get('nodes', []) if (x.get('extras') or {}).get('mf_option')]
            if not opts: fails.append(f"{m['id']}: wardrobe has no options")
            for o in opts:
                if o.get('mf_layer') not in m['layers']: fails.append(f"{m['id']}: wardrobe option {o.get('mf_option')} is on unknown layer {o.get('mf_layer')}")
            wb = {w['nodes'][i].get('name') for s in w.get('skins', []) for i in s['joints']} - {'neutral_bone'}
            if wb - bones: fails.append(f"{m['id']}: wardrobe uses bones the avatar lacks: {sorted(wb - bones)[:5]}")
    # archive: hidden list of old models; every file is kept, none is also in the library or back in the workbench picker
    arch = json.load(open(os.path.join(LIB, 'archive.json')))['models']
    pub = os.path.join(ROOT, 'host', 'public')
    picker = open(os.path.join(pub, 'workbench', 'index.html')).read()
    for a in arch:
        if not os.path.isfile(os.path.join(pub, a['glb'].lstrip('/'))): fails.append(f"archive {a['id']}: {a['glb']} missing (archived files are kept, not deleted)")
        if a.get('category') not in cats: fails.append(f"archive {a['id']}: unknown category {a.get('category')!r}")
        if a['id'] in {m['id'] for m in lib['models']}: fails.append(f"archive {a['id']}: also in the library")
        if a['id'].startswith('wb_') and f'<option value="{a["id"][3:]}">' in picker: fails.append(f"archive {a['id']}: still listed in the workbench picker")
    print(f'{len(arch)} archived models, all files kept')
    for f in fails: print('BLOCK', f)
    print(f"{len(lib['models'])} models, {len(fails)} blocking problems")
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
