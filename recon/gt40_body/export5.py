"""G5 GLB: every part its own mesh with a physically based material; lamps that can be switched on.

  paint        body atlas (paint + decals) + normal + ORM under a clear coat (KHR_materials_clearcoat) whose own normal
               map is a fine orange-peel ripple (clearcoatNormalTexture, tiled with KHR_texture_transform), so
               reflections waver slightly like a real sprayed clear coat instead of a moulded-plastic mirror. Painted
               faces are the skin, the rolled lips and the panel edges inside the openings (the edges catch the light).
  openings     pocket walls / floors and panel-gap grooves dark, lamp buckets bright metal, wheel wells black liner,
               cabin trim dark vinyl, floor pan dark metal
  glass        KHR_materials_transmission + ior 1.5 (windscreen / side / rear: grey-green tint; lamp covers: clear)
  lamps        lenses (clear head / driving, red tail, amber turn), bulbs and chrome reflectors. Lamp materials carry
               extras {"lamp": <circuit>, "glow": [r, g, b]} and KHR_materials_emissive_strength; emissive is off in
               the file (a game or viewer turns circuits on): head (headlamps + driving lamps), tail, brake (the red
               lenses, brighter), turn (the amber halves, blinking), gauges (dial faces at night).
  mesh         black wire mesh as an alpha-masked texture on a thin plate set back in each intake
Units: metres, glTF Y-up (GL), from inches in the model frame.
"""
import io, json, struct
import numpy as np, trimesh
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from . import export as E1, build5 as B5, build
from ..parts import running as RN

IN, GL = E1.IN, E1.GL
_lin = E1._lin

#  name: (sRGB colour, metallic, roughness)
FLAT = {
    'cavity': ((13, 13, 14), 0.0, 0.85), 'lamp_bucket': ((205, 207, 212), 1.0, 0.18), 'wheelhouse': ((12, 12, 13), 0.0, 0.92),
    'interior_trim': ((52, 52, 55), 0.0, 0.75), 'floor_pan': ((40, 40, 42), 0.4, 0.7), 'mirror': ((228, 230, 234), 1.0, 0.07),
    'mirror_glass': ((210, 214, 220), 1.0, 0.02), 'seal': ((13, 13, 14), 0.0, 0.85), 'chrome': ((230, 232, 236), 1.0, 0.07),
    'reflector': ((235, 236, 240), 1.0, 0.1), 'slats': ((22, 22, 24), 0.0, 0.6), 'exhaust': ((205, 205, 208), 1.0, 0.2),
    'caliper': ((170, 26, 22), 0.0, 0.35), 'upright': ((70, 70, 74), 0.8, 0.5), 'wishbones': ((24, 24, 26), 0.3, 0.45),
    'shock': ((190, 192, 196), 1.0, 0.25), 'spring': ((200, 150, 20), 0.0, 0.35), 'halfshaft': ((60, 60, 64), 0.8, 0.45),
    'cabin_seats': ((42, 42, 45), 0.0, 0.55), 'cabin_dash': ((18, 18, 20), 0.0, 0.85), 'cabin_steering': ((24, 22, 20), 0.0, 0.5),
    'cabin_shifter': ((20, 20, 22), 0.0, 0.7), 'cabin_shifter_lever': ((230, 232, 236), 1.0, 0.08), 'cabin_rollbar': ((32, 32, 34), 0.5, 0.45),
    'transaxle': ((125, 125, 128), 0.7, 0.55), 'exhaust_under': ((88, 82, 76), 0.8, 0.45),
    'wheel_alloy': ((196, 198, 202), 1.0, 0.28), 'wheel_chrome': ((230, 232, 236), 1.0, 0.07), 'wheel_tread': ((20, 20, 21), 0.0, 0.93),
    'wheel_spokes': ((232, 92, 14), 0.0, 0.4), 'brake_disc': ((92, 90, 88), 1.0, 0.42),
}
#  lamp materials: (sRGB colour, transmission, roughness, circuit, glow colour (linear), glow strength when on)
LAMPS = {
    'lamp_head_lens':  ((235, 238, 240), 0.9, 0.05, 'head', (1.0, 0.96, 0.88), 1.5),
    'lamp_drive_lens': ((240, 236, 214), 0.85, 0.05, 'head', (1.0, 0.93, 0.75), 1.5),
    'lamp_head_bulb':  ((250, 250, 245), 0.0, 0.1, 'head', (1.0, 0.96, 0.88), 30.0),
    'lamp_tail_lens':  ((170, 10, 12), 0.55, 0.08, 'tail', (1.0, 0.02, 0.01), 3.0),
    'lamp_turn_lens':  ((255, 128, 10), 0.55, 0.08, 'turn', (1.0, 0.35, 0.0), 8.0),
    'lamp_tail_bulb':  ((250, 250, 245), 0.0, 0.1, 'tail', (1.0, 0.1, 0.05), 20.0),
    'gauge_dial':      ((255, 255, 255), 0.0, 0.35, 'gauges', (1.0, 0.85, 0.6), 1.5),
}
KIND_MAT = {'lamp_head_lens': 'lamp_head_lens', 'lamp_drive': 'lamp_drive_lens', 'bulb_head': 'lamp_head_bulb', 'lamp_tail': 'lamp_tail_lens',
            'lamp_turn_rear': 'lamp_turn_lens', 'bulb_tail': 'lamp_tail_bulb', 'reflector': 'reflector', 'seal': 'seal', 'chrome': 'chrome',
            'slats': 'slats', 'exhaust': 'exhaust', 'caliper': 'caliper', 'upright': 'upright', 'wishbones': 'wishbones',
            'halfshaft': 'halfshaft', 'transaxle': 'transaxle', 'exhaust_under': 'exhaust_under'}
BODY_MAT = {'paint': 'paint', 'lip': 'paint', 'edge': 'paint', 'pocket': 'cavity', 'pocket_floor': 'cavity', 'gap': 'cavity',
            'cabin_trim': 'interior_trim', 'wheelhouse': 'wheelhouse', 'floor_pan': 'floor_pan', 'mirror': 'mirror',
            'mirror_glass': 'mirror_glass', 'lamp_bucket': 'lamp_bucket'}
WHEEL_MAT = {0: 'wheel_alloy', 5: 'wheel_alloy', 1: 'wheel_chrome', 7: 'wheel_chrome', 2: 'tyre', 4: 'tyre', 3: 'wheel_tread',
             6: 'wheel_spokes', 8: 'brake_disc'}
GLASS_TINT = ((222, 234, 228), 0.95)     # transmission colour: a light grey-green (the colour multiplies light at each glass surface)
COVER = ((240, 242, 244), 0.97)
PEEL_TILE_IN = 1.6          # one orange-peel tile spans 1.6 in of paint
MESH_TILE_IN = 0.6          # wire mesh pitch


def _pbr(name, col, met, rough, tex=None, nrm=None, orm=None, alpha=1.0, double=False, mode=None, emissive_tex=None):
    kw = dict(name=name, baseColorFactor=list(_lin(col)) + [alpha] if tex is None else [1, 1, 1, alpha],
              metallicFactor=met, roughnessFactor=rough, doubleSided=double)
    if tex is not None: kw['baseColorTexture'] = tex
    if nrm is not None: kw['normalTexture'] = nrm
    if orm is not None: kw['metallicRoughnessTexture'] = orm; kw['occlusionTexture'] = orm
    if mode: kw['alphaMode'] = mode
    if mode == 'MASK': kw['alphaCutoff'] = 0.5
    if emissive_tex is not None: kw['emissiveTexture'] = emissive_tex; kw['emissiveFactor'] = [0.0, 0.0, 0.0]
    return trimesh.visual.material.PBRMaterial(**kw)


# ---- procedural textures ---------------------------------------------------------------------------------------------
def orange_peel(size=512, sigma=5.0, strength=2.2, seed=11):
    """Tileable fine ripple normal map (clear-coat orange peel)."""
    r = np.random.default_rng(seed).standard_normal((size, size))
    h = gaussian_filter(r, sigma, mode='wrap'); h = (h - h.mean()) / h.std()
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    n = np.dstack([-gx * strength / sigma, -gy * strength / sigma, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return Image.fromarray(np.clip((n * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8))


def wire_mesh(size=128, wire=0.13):
    """Diamond wire mesh tile: black wire (opaque), holes transparent."""
    y, x = np.mgrid[0:size, 0:size] / size
    a = np.abs(np.mod(x + y, 1.0) - 0.5); b = np.abs(np.mod(x - y, 1.0) - 0.5)
    w = (0.5 - a < wire / 2) | (0.5 - b < wire / 2)
    img = np.zeros((size, size, 4), np.uint8); img[..., :3] = 26; img[..., 3] = np.where(w, 255, 0)
    return Image.fromarray(img, 'RGBA')


def gauge_dial(size=512):
    im = Image.new('RGB', (size, size), (8, 8, 9)); d = ImageDraw.Draw(im); c = size / 2; R = size * 0.47
    d.ellipse([c - R, c - R, c + R, c + R], fill=(12, 12, 13), outline=(200, 200, 200), width=6)
    for k in range(41):
        a = np.radians(225 - 270 * k / 40); r0 = R * (0.78 if k % 5 == 0 else 0.86)
        d.line([c + r0 * np.cos(a), c - r0 * np.sin(a), c + R * 0.93 * np.cos(a), c - R * 0.93 * np.sin(a)], fill=(235, 235, 230), width=7 if k % 5 == 0 else 3)
    a = np.radians(225 - 270 * 0.3); d.line([c, c, c + R * 0.8 * np.cos(a), c - R * 0.8 * np.sin(a)], fill=(255, 120, 20), width=9)
    d.ellipse([c - 22, c - 22, c + 22, c + 22], fill=(40, 40, 42))
    return im


# ---- geometry helpers ------------------------------------------------------------------------------------------------
def _sub(mesh, faces):
    used = np.unique(mesh.faces[faces]); remap = -np.ones(len(mesh.vertices), int); remap[used] = np.arange(len(used))
    return used, remap[mesh.faces[faces]]


def _gl(V, F, n=None):
    g = trimesh.Trimesh((V * IN) @ GL.T, F, process=False)
    if n is not None: g = trimesh.Trimesh(g.vertices, F, vertex_normals=n @ GL.T, process=False)
    _ = g.vertex_normals             # cached -> exported (three.js shades a mesh without NORMAL black)
    return g


def _smooth(V, F, crease_deg=40.0):
    """Split vertices across sharp edges (> crease) and return smooth normals elsewhere: hard pocket corners stay hard."""
    m = trimesh.Trimesh(V, F, process=False); m.merge_vertices()
    s = trimesh.graph.smooth_shade(m, angle=np.radians(crease_deg))
    return s.vertices, s.faces, s.vertex_normals


def body_meshes(body_mesh, labels, props, b, layout, dense_V, dense_ST):
    """Split the body by material; paint gets atlas UVs (surface parameters; cut faces take the nearest skin point's)."""
    out = []; V = body_mesh.vertices; F = body_mesh.faces
    st = props.copy() if props is not None else -np.ones((len(V), 2))
    bad = ~((st[:, 0] >= 0) & (st[:, 1] >= 0) & (st[:, 0] <= 1) & (st[:, 1] <= 1))
    if bad.any():
        _, j = cKDTree(dense_V).query(V[bad]); st[bad] = dense_ST[j]
    names = np.array([BODY_MAT[B5.LABELS5[l]] if l < len(B5.LABELS5) else 'cavity' for l in labels])
    for mname in sorted(set(names)):
        f = np.nonzero(names == mname)[0]
        if mname == 'paint':
            used, Fs = _sub(body_mesh, f); Vs = V[used]; sts = st[used]
            m = trimesh.Trimesh(Vs, Fs, process=False); n = m.vertex_normals.copy()
            ok = ~bad[used]
            if ok.any():
                na = build.surface_normals(b, sts[ok, 0], sts[ok, 1]); good = np.isfinite(na).all(1)
                na[good] *= np.sign((na[good] * n[ok][good]).sum(1))[:, None]
                nn = n[ok]; nn[good] = na[good]; n[ok] = nn
            src, Fu, uv = layout.mesh_uv(Vs, Fs, sts)
            out.append(('paint', 'paint', Vs[src], Fu, n[src], uv))
        else:
            used, Fs = _sub(body_mesh, f); Vs, Fs, n = _smooth(V[used], Fs)
            out.append((mname, mname, Vs, Fs, n, None))
    return out


def scene(b, parts, maps, tyre, layout, dense_V, dense_ST, warp=None):
    """maps: dict(base, normal, orm) PIL atlas images; tyre: (base, normal, orm) PIL images. Returns (scene, ext)."""
    sc = trimesh.Scene(); ext = {}; mats = {}
    wf = warp if (warp is not None and not getattr(warp, 'identity', False)) else None

    def mat(name):
        if name in mats: return mats[name]
        if name == 'paint':
            m = _pbr('paint', (255, 255, 255), 0.0, 1.0, maps['base'], maps['normal'], maps['orm']); ext['paint'] = dict(t='paint')
        elif name in ('glass', 'glass_cover'):
            col, tr = GLASS_TINT if name == 'glass' else COVER
            m = _pbr(name, col, 0.0, 0.02, double=True); ext[name] = dict(t='glass', transmission=tr)
        elif name in LAMPS:
            col, tr, rough, circ, glow, st_ = LAMPS[name]
            m = _pbr(name, col, 0.0, rough, emissive_tex=maps['dial'] if name == 'gauge_dial' else None,
                     tex=maps['dial'] if name == 'gauge_dial' else None)
            ext[name] = dict(t='lamp', transmission=tr, circuit=circ, glow=list(glow), strength=st_)
        elif name == 'mesh':
            m = _pbr('mesh', (255, 255, 255), 0.6, 0.55, maps['wire'], double=True, mode='MASK')
        elif name == 'tyre':
            m = _pbr('tyre', (255, 255, 255), 0.0, 1.0, *tyre)
        else:
            col, met, rough = FLAT[name]; m = _pbr(name, col, met, rough)
            if name == 'wheel_spokes': ext[name] = dict(t='clearcoat')
        mats[name] = m; return m

    def add(node, mname, V, F, n=None, uv=None):
        if wf is not None:
            V, n = wf(V, n) if n is not None else (wf(V), None)
        g = _gl(V, F, n)
        g.visual = trimesh.visual.TextureVisuals(uv=uv if uv is not None else np.zeros((len(V), 2)), material=mat(mname))
        sc.add_geometry(g, node_name=node, geom_name=node)

    for pname, p in parts.items():
        mesh = p['mesh']; kind = p['kind']; lab = p.get('labels')
        if pname == 'body':
            for mname, _, V, F, n, uv in body_meshes(mesh, lab, p.get('props'), b, layout, dense_V, dense_ST):
                add(f'body_{mname}', mname, V, F, n, uv)
            continue
        if kind == 'wheel':
            sp = p['spec']
            for l in np.unique(lab):
                mname = WHEEL_MAT.get(int(l), 'wheel_alloy'); f = np.nonzero(lab == l)[0]; used, Fs = _sub(mesh, f); Vw = mesh.vertices[used]
                if mname == 'tyre':
                    d = Vw - sp['center']; od = sp['od'] + 0.4
                    uv = np.c_[0.5 - sp['outward'] * d[:, 0] / od, 0.5 + d[:, 2] / od]; Vs, Fz, n = Vw, Fs, trimesh.Trimesh(Vw, Fs, process=False).vertex_normals
                else:
                    Vs, Fz, n = _smooth(Vw, Fs); uv = None
                add(f'{pname}_{mname}_{int(l)}', mname, Vs, Fz, n, uv)
            continue
        if kind == 'coilover':
            for l, mname in ((0, 'shock'), (1, 'spring')):
                f = np.nonzero(lab == l)[0]
                if len(f): used, Fs = _sub(mesh, f); Vs, Fz, n = _smooth(mesh.vertices[used], Fs); add(f'{pname}_{mname}', mname, Vs, Fz, n)
            continue
        V, F = mesh.vertices, mesh.faces
        if kind == 'glass':
            mname = 'glass_cover' if pname.startswith('headlamp_cover') else 'glass'
            Vs, Fz, n = _smooth(V, F, 60.0); add(pname, mname, Vs, Fz, n); continue
        if kind == 'mesh':
            c = V.mean(0); _, _, vt = np.linalg.svd(V - c, full_matrices=False); e1, e2 = vt[0], vt[1]
            Vs, Fz, n = _smooth(V, F); uv = np.c_[(Vs - c) @ e1, (Vs - c) @ e2] / MESH_TILE_IN
            add(pname, 'mesh', Vs, Fz, n, uv); continue
        if kind == 'cabin_gauges':
            m = trimesh.Trimesh(V, F, process=False); m.merge_vertices()
            Vs, Fz, n = _smooth(m.vertices, m.faces, 50.0)
            cc = trimesh.graph.connected_component_labels(trimesh.Trimesh(Vs, Fz, process=False).face_adjacency, node_count=len(Fz))
            uv = np.zeros((len(Vs), 2))
            for k in np.unique(cc):
                vi = np.unique(Fz[cc == k]); q = Vs[vi]; ctr = q.mean(0); r = np.hypot(q[:, 1] - ctr[1], q[:, 2] - ctr[2]).max() + 1e-6
                uv[vi] = np.c_[0.5 - (q[:, 1] - ctr[1]) / (2 * r), 0.5 + (q[:, 2] - ctr[2]) / (2 * r)]
            add(pname, 'gauge_dial', Vs, Fz, n, uv); continue
        mname = KIND_MAT.get(kind, kind if kind in FLAT else 'chrome')
        Vs, Fz, n = _smooth(V, F)
        add(pname, mname, Vs, Fz, n)
    return sc, ext


# ---- post-export: extensions, extras, extra images -------------------------------------------------------------------
def _png(im):
    bio = io.BytesIO(); im.save(bio, 'PNG'); return bio.getvalue()


def patch(path, ext, peel_img):
    """Write clear coat (+ orange-peel clear-coat normal), transmission / ior, emissive strength and lamp extras into
    the GLB's materials, appending the orange-peel image to the binary chunk."""
    data = open(path, 'rb').read()
    magic, ver, total = struct.unpack('<III', data[:12]); jl, jt = struct.unpack('<II', data[12:20])
    js = json.loads(data[20:20 + jl]); bl, bt = struct.unpack('<II', data[20 + jl:28 + jl]); binc = bytearray(data[28 + jl:28 + jl + bl])
    used = set(js.get('extensionsUsed', []))
    # append the orange-peel image
    png = _png(peel_img); off = len(binc); binc += png; binc += b'\0' * ((4 - len(binc) % 4) % 4)
    js.setdefault('bufferViews', []).append({'buffer': 0, 'byteOffset': off, 'byteLength': len(png)})
    js.setdefault('images', []).append({'bufferView': len(js['bufferViews']) - 1, 'mimeType': 'image/png', 'name': 'orange_peel'})
    js.setdefault('samplers', []).append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497})
    js.setdefault('textures', []).append({'source': len(js['images']) - 1, 'sampler': len(js['samplers']) - 1, 'name': 'orange_peel'})
    peel_tex = len(js['textures']) - 1
    js['buffers'][0]['byteLength'] = len(binc)
    # the atlas spans ~ N * texel inches: tile the ripple at PEEL_TILE_IN
    for m in js.get('materials', []):
        e = ext.get(m.get('name'))
        if not e: continue
        X = m.setdefault('extensions', {})
        if e['t'] in ('paint', 'clearcoat'):
            cc = {'clearcoatFactor': 1.0, 'clearcoatRoughnessFactor': 0.04}
            if e['t'] == 'paint':
                cc['clearcoatNormalTexture'] = {'index': peel_tex, 'scale': 0.35, 'texCoord': 0,
                                                'extensions': {'KHR_texture_transform': {'scale': [e['tiles'], e['tiles']]}}}
                used.add('KHR_texture_transform')
            X['KHR_materials_clearcoat'] = cc; used.add('KHR_materials_clearcoat')
        elif e['t'] == 'glass':
            X.update({'KHR_materials_transmission': {'transmissionFactor': e['transmission']}, 'KHR_materials_ior': {'ior': 1.5}})
            m.pop('alphaMode', None); used |= {'KHR_materials_transmission', 'KHR_materials_ior'}
        elif e['t'] == 'lamp':
            if e['transmission'] > 0:
                X.update({'KHR_materials_transmission': {'transmissionFactor': e['transmission']}, 'KHR_materials_ior': {'ior': 1.5}})
                used |= {'KHR_materials_transmission', 'KHR_materials_ior'}
            X['KHR_materials_emissive_strength'] = {'emissiveStrength': 1.0}; used.add('KHR_materials_emissive_strength')
            X['KHR_materials_clearcoat'] = {'clearcoatFactor': 1.0, 'clearcoatRoughnessFactor': 0.02}; used.add('KHR_materials_clearcoat')
            m['emissiveFactor'] = [0.0, 0.0, 0.0]
            m['extras'] = {'lamp': e['circuit'], 'glow': e['glow'], 'strength_on': e['strength']}
            if e['circuit'] == 'tail': m['extras']['brake_strength'] = e['strength'] * 4
    js['extensionsUsed'] = sorted(used)
    jb = json.dumps(js, separators=(',', ':')).encode(); jb += b' ' * ((4 - len(jb) % 4) % 4)
    out = struct.pack('<III', magic, ver, 12 + 8 + len(jb) + 8 + len(binc)) + struct.pack('<II', len(jb), jt) + jb + struct.pack('<II', len(binc), bt) + bytes(binc)
    open(path, 'wb').write(out)
    return sorted(used)


def export(path, b, parts, maps, tyre, layout, dense_V, dense_ST, warp=None):
    maps = dict(maps); maps.setdefault('wire', wire_mesh()); maps.setdefault('dial', gauge_dial())
    sc, ext = scene(b, parts, maps, tyre, layout, dense_V, dense_ST, warp)
    span_in = layout.N * layout.t                 # inches across one UV unit (even layout: square texels)
    ext['paint']['tiles'] = float(round(span_in / PEEL_TILE_IN))
    sc.export(path)
    return patch(path, ext, orange_peel())
