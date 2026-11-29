"""Build tree library GLBs.  python3 build.py <species> [<species> ...] [--out DIR] [--seed N] [--form landscape|forest]
                                   [--season summer|bloom|fruit|winter] [--atlas 1024] [--no-billboard]
Writes <out>/tree_<species>_v1.glb : one tree, lod0..lod2 meshes + lod3 billboard (if bake.py output exists or is made).
Textures: bark albedo + normal (JPEG, repeat), foliage atlas (PNG with alpha, MASK) + normal.
"""
import hashlib, io, json, math, os, struct, subprocess, sys
from types import SimpleNamespace
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'landscape'))
import texart, treegen
from glbx import vertex_tangents


def enc(img, fmt):
    b = io.BytesIO()
    if fmt == 'jpeg': Image.fromarray(img).convert('RGB').save(b, 'JPEG', quality=90)
    else: Image.fromarray(img).save(b, 'PNG', optimize=True)
    return b.getvalue()


def write_glb(path, tree_id, lods, mats, extras):
    """lods: list of {part: Mesh or arrays}; mats: name -> dict(color=bytes,mime,normal=bytes,nmime,rough,mask,double,wrap)"""
    bin_ = bytearray(); bviews, accs = [], []

    def view(data, target=None):
        while len(bin_) % 4: bin_.append(0)
        off = len(bin_); bin_.extend(data); bv = dict(buffer=0, byteOffset=off, byteLength=len(data))
        if target: bv['target'] = target
        bviews.append(bv); return len(bviews) - 1

    def acc(arr, typ, comp=5126, target=34962, mm=False):
        arr = np.ascontiguousarray(arr); a = dict(bufferView=view(arr.tobytes(), target), componentType=comp, count=int(arr.shape[0]), type=typ)
        if mm: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1

    images, textures, samplers, materials, mi = [], [], [dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497),
                                                         dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], [], {}

    def tex(data, mime, wrap):
        images.append(dict(bufferView=view(data), mimeType=mime)); textures.append(dict(source=len(images) - 1, sampler=0 if wrap else 1))
        return len(textures) - 1
    for k, m in mats.items():
        pbr = dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0.0, roughnessFactor=m['rough'],
                   baseColorTexture=dict(index=tex(m['color'], m['mime'], m['wrap'])))
        md = dict(name=k, pbrMetallicRoughness=pbr)
        if m.get('normal'): md['normalTexture'] = dict(index=tex(m['normal'], 'image/jpeg', m['wrap']), scale=m.get('nscale', 1.0))
        if m.get('mask'): md['alphaMode'] = 'MASK'; md['alphaCutoff'] = m.get('cutoff', .45)
        if m.get('double'): md['doubleSided'] = True
        mi[k] = len(materials); materials.append(md)
    nodes, meshes, kids = [], [], []
    for li, parts in enumerate(lods):
        for pname, msh in parts.items():
            a = msh.arrays() if hasattr(msh, 'arrays') else msh
            if not len(a['I']): continue
            attrs = dict(POSITION=acc(a['P'], 'VEC3', mm=True), NORMAL=acc(a['N'], 'VEC3'),
                         COLOR_0=acc(np.hstack([a['C'], np.ones((len(a['C']), 1), np.float32)]).astype(np.float32), 'VEC4'),
                         TEXCOORD_0=acc(a['U'], 'VEC2'))
            if 'A' in a:
                attrs.update(_WIND_A=acc(a['A'], 'VEC4'), _WIND_B=acc(a['B'], 'VEC4'), _WIND_C=acc(a['W'], 'VEC4'))
            mat = a.get('mat') or {'bark': 'bark', 'leaves': 'leaves', 'bloom': 'leaves', 'billboard': 'billboard'}[pname]
            name = f'{tree_id}__lod{li}__{pname}'
            if mats[mat].get('normal'):
                tangent_mesh = SimpleNamespace(name=name, P=a['P'], N=a['N'], UV=a['U'], I=a['I'])
                attrs['TANGENT'] = acc(vertex_tangents(tangent_mesh), 'VEC4')
            meshes.append(dict(name=name, primitives=[dict(attributes=attrs, indices=acc(a['I'], 'SCALAR', 5125, 34963), material=mi[mat])]))
            nodes.append(dict(name=name, mesh=len(meshes) - 1, translation=[0, 0, 0]))
            kids.append(len(nodes) - 1)
    nodes.append(dict(name=tree_id, children=kids, extras=extras)); top = len(nodes) - 1
    J = dict(asset=dict(version='2.0', generator='BIRCO ModelForge tree library (recon/trees)'), scene=0, scenes=[dict(nodes=[top])],
             nodes=nodes, meshes=meshes, materials=materials, accessors=accs, bufferViews=bviews, buffers=[dict(byteLength=0)],
             images=images, textures=textures, samplers=samplers)
    while len(bin_) % 4: bin_.append(0)
    J['buffers'][0]['byteLength'] = len(bin_)
    js = json.dumps(J, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    out = struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(bin_)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bin_), 0x004E4942) + bytes(bin_)
    open(path, 'wb').write(out); return len(out)


def textures(sid, atlas=1024, seed=3):
    sp = treegen.SPECIES[sid]; b = sp['bark']
    bark_seed = int.from_bytes(hashlib.sha256(sid.encode()).digest()[:4], 'little')
    alb, nb = texart.bark(b['kind'], 1024, seed=bark_seed, col=dict(b, stops=[(s[0], tuple(s[1])) for s in b['stops']]), moss=b.get('moss', 0))
    rgba, nl = texart.leaf_atlas(sp, atlas // 2, seed)
    return dict(bark=dict(color=enc(alb, 'jpeg'), mime='image/jpeg', normal=enc(nb, 'jpeg'), rough=.92, wrap=True, nscale=1.0),
                leaves=dict(color=enc(rgba, 'png'), mime='image/png', normal=enc(nl, 'jpeg'), rough=sp.get('roughness', .6), mask=True, double=True, wrap=False, cutoff=.45)), (alb, rgba)


def billboard_mesh(tree, card_w, card_h, y0):
    """Two crossed double-sided cards with one atlas tile per view."""
    m = treegen.Mesh(); w = card_w / 2
    for ax, u0 in ((np.array([1.0, 0, 0]), 0.0), (np.array([0, 0, 1.0]), .5)):
        n = np.cross(ax, [0, 1, 0])
        pts = [-ax * w + [0, y0, 0], ax * w + [0, y0, 0], ax * w + [0, y0 + card_h, 0], -ax * w + [0, y0 + card_h, 0]]
        pad = .5 / 1024
        uvs = [(u0 + pad, 1 - pad), (u0 + .5 - pad, 1 - pad), (u0 + .5 - pad, pad), (u0 + pad, pad)]
        # The canopy cards use a reduced bend to keep the coarse silhouette stable.
        ids = [m.v(np.array(p, float), nrm_up(n), (1, 1, 1), uv,
                   wb=(0, 0, 0, -1), wc=(0, 1, .33 * np.clip(p[1] / tree.H, 0, 1), 1)) for p, uv in zip(pts, uvs)]
        m.quad(*ids)
    return m


def nrm_up(n):
    return treegen.nrm(np.asarray(n, float) * .5 + np.array([0, .8, 0]))


def main():
    A = sys.argv[1:]
    opt = lambda k, d: ([a.split('=', 1)[1] for a in A if a.startswith('--' + k + '=')] or [d])[0]
    ids = [a for a in A if not a.startswith('--')]
    out = opt('out', os.path.join(HERE, 'out')); os.makedirs(out, exist_ok=True)
    seed = int(opt('seed', '1')); form = opt('form', 'landscape'); season = opt('season', 'summer')
    for sid in ids:
        tree = treegen.build_tree(sid, seed, dict(form=form, season=season))
        lods = [tree.lod(k) for k in range(3)]
        mats, (alb, rgba) = textures(sid, int(opt('atlas', '1024')))
        tid = f'tree_{sid}'
        ext = dict(species=sid, name=tree.sp['name'], latin=tree.sp['latin'], height_m=round(tree.H, 2), spread_m=round(tree.spread, 2),
                   dbh_m=round(tree.dbh, 3), form=form, season=season, seed=seed,
                   tris={f'lod{k}': sum(m.tris for m in l.values()) for k, l in enumerate(lods)})
        bb = os.path.join(out, f'{tid}_billboard.png')
        if '--no-billboard' not in A:
            pre = os.path.join(out, f'{tid}_pre.glb')
            write_glb(pre, tid, lods[:1], mats, ext)
            subprocess.run(['blender', '-b', '-t', '2', '--python-exit-code', '1',
                            '--python', os.path.join(HERE, 'bake.py'), '--', 'billboard', pre, bb], check=True)
            os.remove(pre)
        if '--no-billboard' not in A:
            meta = json.load(open(bb + '.json'))
            mats['billboard'] = dict(color=open(bb, 'rb').read(), mime='image/png', rough=.8, mask=True, double=True, wrap=False, cutoff=.5)
            lods.append({'billboard': billboard_mesh(tree, meta['w'], meta['h'], meta['y0'])})
            ext['tris']['lod3'] = lods[-1]['billboard'].tris
        if '--separate-lods' in A:
            size = 0
            for level, parts in enumerate(lods):
                suffix = '' if level == 0 else f'_lod{level}'
                path = os.path.join(out, f'{tid}{suffix}_v1.glb')
                selected = {'billboard': mats['billboard']} if level == 3 else {k: v for k, v in mats.items() if k != 'billboard'}
                counts = {k: v for k, v in ext['tris'].items() if level == 3 or k != 'lod3'}
                size += write_glb(path, tid, [{}] * level + [parts], selected, dict(ext, tris=counts, lod=level))
        else:
            path = os.path.join(out, f'{tid}_v1.glb')
            size = write_glb(path, tid, lods, mats, ext)
        print(json.dumps(dict(id=tid, bytes=size, **ext)))


if __name__ == '__main__':
    main()
