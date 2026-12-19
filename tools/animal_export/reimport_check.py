"""Read every exported file back into a clean Blender scene and prove nothing was lost.

    python3 tools/animal_export/reimport_check.py <export dir>      (needs manifest.json from export_pack.py)

For each file: component names (meshes), triangle counts, skeleton (bone names + parents), clip names + lengths,
materials + base colour textures, morph targets (shape keys), size, and the DEFORMED shape: the same clip at the same
time is played in the master and in the reimport and the two skins are compared point by point (order-free nearest
distance), so a broken skin weight, a lost bone or a scrambled clip shows up as distance, not as a passing name check.
Writes <export dir>/reimport.json.
"""
import os, sys, json, math, argparse
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mfa
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

POSE_AT = {'Walk': 0.25, 'Run': 0.5, 'Roar': 0.5, 'Eat': 0.4, 'Lay': 1.0, 'Sit': 1.0, 'Idle': 0.5, 'Browse': 0.5,
           'Flap': 0.25, 'Glide': 0.5}
SAMPLE = 6000


def posed_clouds(clips_wanted, seconds, from_action_start=True):
    """{clip: {mesh: (points, triangles)}} with the skin deformed by Blender at a fixed fraction of each clip.
    Times are absolute (fraction x the MASTER's clip length from frame 0), so a file that trims held keys at the start
    or end of a clip (USD does) is still compared at the same moment."""
    clips = mfa.all_clips()
    sc = bpy.context.scene
    out = {}
    for name in clips_wanted:
        if name == '_rest':
            mfa.rest_pose()
        elif name in clips:
            f0, _ = mfa.set_clip(clips[name])
            f = (f0 if from_action_start else 0.0) + seconds[name] * mfa.FPS * POSE_AT.get(name, 0.5)
            sc.frame_set(int(math.floor(f)), subframe=f - math.floor(f))
        else:
            continue
        out[name] = {mfa.norm_name(o.name): (mfa.world_verts(o), mfa.tris(o)) for o in mfa.meshes()}
    mfa.rest_pose()
    return out


def subsample(P, n=SAMPLE, seed=0):
    if len(P) <= n:
        return P
    return P[np.random.default_rng(seed).choice(len(P), n, replace=False)]


def _to_surface(P, V, T):
    bvh = BVHTree.FromPolygons([Vector(v) for v in V], T.tolist())
    return np.array([(bvh.find_nearest(Vector(p))[3] or 0.0) for p in P])


def cloud_dist(A, B):
    """Symmetric point-to-SURFACE distance between two skins (vertices of each against the triangles of the other):
    (95th percentile, max) in metres. Vertex-to-vertex distance would report a coarser LOD as 'moved' just because its
    vertices are further apart."""
    (VA, TA), (VB, TB) = A, B
    da = _to_surface(subsample(VA), VB, TB) if len(TB) else cKDTree(VB).query(subsample(VA))[0]
    db = _to_surface(subsample(VB, seed=1), VA, TA) if len(TA) else cKDTree(VA).query(subsample(VB, seed=1))[0]
    d = np.concatenate([da, db])
    return float(np.percentile(d, 95)), float(d.max())


def compare(ref, got, ref_pose, got_pose, kind, size):
    issues, notes = [], []
    rm, gm = set(ref['meshes']), set(got['meshes'])
    if rm - gm:
        issues.append(f'missing components {sorted(rm - gm)}')
    if gm - rm:
        notes.append(f'extra objects {sorted(gm - rm)}')
    for n in sorted(rm & gm):
        if ref['meshes'][n]['tris'] != got['meshes'][n]['tris']:
            issues.append(f'{n}: tris {ref["meshes"][n]["tris"]} -> {got["meshes"][n]["tris"]}')
        if kind not in ('obj',) and ref['meshes'][n]['materials'] != got['meshes'][n]['materials']:
            issues.append(f'{n}: materials {ref["meshes"][n]["materials"]} -> {got["meshes"][n]["materials"]}')
        if ref['meshes'][n]['uv'] and not got['meshes'][n]['uv']:
            issues.append(f'{n}: UVs lost')
    if kind != 'obj':
        if ref['bones'] and set(ref['bones']) != set(got['bones']):
            issues.append(f'bones differ: missing {sorted(set(ref["bones"]) - set(got["bones"]))} extra {sorted(set(got["bones"]) - set(ref["bones"]))}')
        else:
            bad = [b for b in ref['bones'] if ref['bone_parents'].get(b) != got['bone_parents'].get(b)]
            if bad:
                issues.append(f'bone parents differ for {bad}')
        for n in sorted(rm & gm):
            if ref['meshes'][n]['skinned'] and not got['meshes'][n]['skinned']:
                issues.append(f'{n}: skin lost')
        rmo = {k: sorted(v) for k, v in ref['morphs'].items()}
        gmo = {k: sorted(v) for k, v in got['morphs'].items()}
        if rmo != gmo:
            issues.append(f'morph targets differ: {rmo} -> {gmo}')
    # textures: every material that had a base colour image still has one (OBJ: via the .mtl)
    for mname, maps in ref['materials'].items():
        gmaps = got['materials'].get(mname)
        if gmaps is None:
            if kind != 'obj':
                issues.append(f'material {mname} missing')
            continue
        for slot in maps:
            if slot not in gmaps and not (kind == 'obj' and slot not in ('baseColor', 'normal')):
                issues.append(f'material {mname}: {slot} texture lost')
    sz = np.array(got['size_m'])
    if np.abs(sz - np.array(ref['size_m'])).max() > 0.002 * size + 1e-4:
        issues.append(f'size {ref["size_m"]} -> {got["size_m"]}')
    # deformed skin, clip by clip
    shape = {}
    for clip, meshes_ in ref_pose.items():
        if clip not in got_pose:
            continue
        worst = (0.0, 0.0, '')
        for n, P in meshes_.items():
            if n not in got_pose[clip]:
                continue
            p95, mx = cloud_dist(P, got_pose[clip][n])
            if mx > worst[1]:
                worst = (p95, mx, n)
        shape[clip] = {'p95_rel': round(worst[0] / size, 6), 'max_rel': round(worst[1] / size, 6), 'mesh': worst[2]}
        if worst[1] / size > 0.01:
            issues.append(f'{clip}: skin differs from master by {worst[1] / size:.2%} of body size ({worst[2]})')
    return issues, notes, shape


def usd_seconds(path):
    try:
        from pxr import Usd
        st = Usd.Stage.Open(path)
        return (st.GetEndTimeCode() - st.GetStartTimeCode()) / (st.GetTimeCodesPerSecond() or mfa.FPS)
    except Exception:
        return None


def check_clips(ref, got, expect, path=None):
    issues = []
    if path and path.endswith(('.usdc', '.usdz', '.usd')) and len(expect) == 1 and expect[0] in got['clips']:
        sec = usd_seconds(path)
        if sec is not None:  # USD keeps a clip's length on the stage; held samples at either end are not written
            got = dict(got, clips=dict(got['clips'], **{expect[0]: dict(got['clips'][expect[0]], seconds=round(sec, 3))}))
    for c in expect:
        if c not in got['clips']:
            issues.append(f'clip {c} missing')
        elif abs(got['clips'][c]['seconds'] - ref['clips'][c]['seconds']) > 1.5 / mfa.FPS:
            issues.append(f'clip {c}: {ref["clips"][c]["seconds"]} s -> {got["clips"][c]["seconds"]} s')
    return issues


def run(exp_dir, log=print):
    man = json.load(open(os.path.join(exp_dir, 'manifest.json')))
    aid = man['animal']
    master = os.path.join(exp_dir, 'master', f'{aid}.glb')
    mfa.import_any(master)
    ref = mfa.summary()
    size = max(ref['size_m'])
    all_clips = sorted(ref['clips'])
    secs = {k: v['seconds'] for k, v in ref['clips'].items()}
    ref_pose = posed_clouds(['_rest'] + all_clips, secs)
    results = {}
    lod_files = {L['file']: L for L in man.get('lods', [])}
    for rel, f in sorted(man['files'].items()):
        kind = f['kind']
        path = os.path.join(exp_dir, rel)
        if kind in ('gltf_part',) and not rel.endswith('.gltf'):
            continue
        if kind in ('obj_part',) and not rel.endswith('.obj'):
            continue
        if kind in ('texture_zip', 'texture_manifest', 'clip_list', 'collision_capsules', 'usd_texture', 'master_glb'):
            continue
        fmt = {'gltf_part': 'gltf', 'obj_part': 'obj'}.get(kind, kind)
        r = {'kind': fmt, 'file': rel}
        try:
            mfa.import_any(path)
            got = mfa.summary()
        except Exception as e:
            results[rel] = dict(r, ok=False, issues=[f'import failed: {e}'])
            continue
        issues, notes = [], []
        if fmt in ('glb', 'gltf', 'fbx', 'blend', 'usd', 'usdz'):
            expect = all_clips if fmt in ('glb', 'gltf', 'fbx', 'blend') else [f.get('clip')] if f.get('clip') else []
            issues += check_clips(ref, got, expect, path)
            want = ['_rest'] + expect
            i2, n2, shape = compare(ref, got, {k: v for k, v in ref_pose.items() if k in want}, posed_clouds(want, secs, not path.endswith(('.usdc', '.usdz'))), fmt, size)
            issues += i2
            notes += n2
            r['shape'] = shape
        elif fmt == 'usd_clip':
            issues += check_clips(ref, got, [f['clip']], path)
            i2, n2, shape = compare(ref, got, {f['clip']: ref_pose[f['clip']]}, posed_clouds([f['clip']], secs, False), 'usd', size)
            issues += i2
            r['shape'] = shape
        elif fmt == 'obj':
            i2, n2, shape = compare(ref, got, {'_rest': ref_pose['_rest']}, posed_clouds(['_rest'], secs), 'obj', size)
            issues += i2
            notes += n2
            r['shape'] = shape
        elif fmt in ('anim_glb', 'anim_fbx'):
            issues += check_clips(ref, got, all_clips)
            if set(got['bones']) != set(ref['bones']):
                issues.append('skeleton differs from master')
            if got['meshes']:
                notes.append(f'meshes in animation pack: {sorted(got["meshes"])}')
        elif fmt in ('lod_glb', 'lod_fbx'):
            L = lod_files.get(rel.replace('.fbx', '.glb'), {})
            issues += check_clips(ref, got, all_clips)
            if set(got['bones']) != set(ref['bones']):
                issues.append('skeleton differs from master')
            missing = sorted(set(ref['meshes']) - set(got['meshes']))
            if missing:
                issues.append(f'components lost in LOD: {missing}')
            if L and got['tris'] > L['target_tris'] * 1.02:
                issues.append(f'{got["tris"]} tris over the {L["target_tris"]} target')
            # a reduced skin must still sit on the master's skin in every pose (anatomy kept)
            shape = {}
            gp = posed_clouds(['_rest'] + all_clips, secs)
            for clip in ['_rest'] + all_clips:
                if clip not in gp:
                    continue
                worst = (0, 0, '')
                for n, P in ref_pose[clip].items():
                    if n in gp[clip]:
                        p95, mx = cloud_dist(P, gp[clip][n])
                        if p95 > worst[0]:
                            worst = (p95, mx, n)
                shape[clip] = {'p95_rel': round(worst[0] / size, 6), 'max_rel': round(worst[1] / size, 6), 'mesh': worst[2]}
                if worst[0] / size > 0.01:
                    issues.append(f'{clip}: LOD skin strays {worst[0] / size:.2%} of body size from the master ({worst[2]})')
            r['shape'] = shape
            r['morphs'] = got['morphs']
            if ref['morphs'] and got['morphs'] != ref['morphs']:
                issues.append('morph targets lost in LOD')
        elif fmt in ('collision_glb', 'collision_fbx'):
            hulls = [o for o in bpy.context.scene.objects if o.type == 'MESH']
            r['hulls'] = len(hulls)
            if not hulls:
                issues.append('no collision hulls')
            unparented = [o.name for o in hulls if not o.parent]
            if unparented and fmt == 'collision_glb':
                issues.append(f'hulls not attached to the skeleton: {unparented[:4]}')
        r['ok'] = not issues
        r['issues'] = issues
        r['notes'] = notes
        r['tris'] = got['tris']
        r['bones'] = len(got['bones'])
        r['clips'] = sorted(got['clips'])
        r['morphs'] = got['morphs']
        results[rel] = r
        log(f'[{aid}] reimport {rel}: {"OK" if r["ok"] else "FAIL " + "; ".join(issues[:3])}')
    out = {'animal': aid, 'blender': bpy.app.version_string, 'files': results,
           'passed': sum(1 for r in results.values() if r['ok']), 'checked': len(results)}
    mfa.write_json(os.path.join(exp_dir, 'reimport.json'), out)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('exp_dir')
    a = ap.parse_args()
    run(a.exp_dir)
