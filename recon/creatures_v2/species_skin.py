"""Species materials pass for a finished, rigged animal (Master Animal Asset Library, lane 5).

  python3 species_skin.py in.glb out.glb --species=black_bear [--res=4096] [--game=2048] [--cine=DIR] [--recolor]
                          [--depth=1] [--seed=3] [--preview=DIR]

The species (recon/creatures_v2/species_surfaces.json) picks the surface family (fur, scales, leathery, feathers,
aquatic, shell, amphibian, soft) and its settings: coat length, undercoat, tips, manes, scale size, belly plates,
crack size, feather size, wetness. matkit.py builds the surface in 3D on the animal and writes:

  out.glb (game-ready)  the same GLB, rig, moves, mouth and face controls copied byte for byte; the body material gets
                        albedo (the build's own colours kept unless --recolor), a normal map, an ORM map (occlusion,
                        roughness, metallic), sheen for fur and feathers, clear coat for wet skin and shells, and for
                        fur a fur length + comb direction texture (extras.mf_fur) that the Workbench cinematic style
                        grows shell fur from. Textures are at most --game pixels (default 2048).
  DIR (cinematic set)   full-size PNG maps: albedo, normal, roughness, metallic, ao, height (16-bit), opacity,
                        subsurface, fur length, fur flow; plus <species>_cinematic.glb with the full-size maps and
                        manifest.json.

--recolor paints the species' real colours and markings (stripes, rosettes, spots, patches, masks, tail bands) from
the registry instead of keeping the build's colours; the build's own light/dark detail stays under the new colour.
For approved animals leave it off, so the look Edgar approved keeps its colours.
No photos or third-party pixels: every value is computed here.
"""
import sys, os, json, time, numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glbio import Glb, jpg, png
import matkit as mk

A = sys.argv[1:]; IN, OUT = A[0], A[1]
opt = lambda k, d: ([a.split('=', 1)[1] for a in A if a.startswith('--' + k + '=')] or [d])[-1]
flag = lambda k: ('--' + k) in A
SPECIES = opt('species', ''); RES = int(opt('res', '0')); GAME = int(opt('game', '2048')); CINE = opt('cine', ''); PREV = opt('preview', '')
SEED = int(opt('seed', '3')); t0 = time.time(); rep = {'species': SPECIES}

REG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'species_surfaces.json')))
def profile(name):
    sp = REG['species'].get(name)
    if sp is None: raise SystemExit('unknown species %r (see species_surfaces.json)' % name)
    fam = sp['family']; prof = dict(REG['families'][fam]); prof.update({k: v for k, v in sp.items() if k != 'family'}); prof['family'] = fam
    for k in ('depth',):
        if opt(k, ''): prof[k] = float(opt(k, '1'))
    return prof
prof = profile(SPECIES); fam = prof['family']; rep['family'] = fam

g = Glb(IN); body = mk.Body(g); mat = body.mat; pbr = mat.setdefault('pbrMetallicRoughness', {})
src = g.tex_image(pbr['baseColorTexture']['index']).convert('RGB') if 'baseColorTexture' in pbr else Image.new('RGB', (1024, 1024), tuple(int(255 * c) for c in pbr.get('baseColorFactor', [.6, .6, .6])[:3]))
W0 = src.size[0]; R = RES or max(W0, 2048); rep['src_px'] = W0; rep['res'] = R
tx = mk.Texels(body, R, R); n = len(tx.P); rep['texels'] = n; rep['texel_mm'] = round(tx.texel * 1000, 3)
print('texels', n, 'texel mm', rep['texel_mm'], round(time.time() - t0, 1), 's', flush=True)

base = np.asarray(src.resize((R, R), Image.BICUBIC)).astype(np.float32) / 255
old_n = None
if 'normalTexture' in mat:
    old_n = np.asarray(g.tex_image(mat['normalTexture']['index']).convert('RGB').resize((R, R), Image.BICUBIC)).astype(np.float32) / 255 * 2 - 1

# ---------- per-texel surface, in chunks ----------
keys = ['h', 'cav', 'tip', 'rough', 'metal', 'sss', 'opacity', 'sheen', 'coat', 'furlen']
O = {k: np.zeros(n, np.float32) for k in keys}; mkA = np.zeros(n, np.float32); mkB = np.zeros(n, np.float32)
recolor = flag('recolor') and 'colours' in prof
col_lin = np.zeros((n, 3), np.float32) if recolor else None
CH = 1_500_000
for s in range(0, n, CH):
    e = min(n, s + CH); P, N, FL, Rg = tx.P[s:e], tx.N[s:e], tx.flow[s:e], tx.R[s:e]
    M = mk.masks(tx, body, P, N, Rg, prof)
    if fam == 'fur': o = mk.fam_fur(P, N, FL, M, prof, tx.texel, SEED)
    elif fam == 'scales': o = mk.fam_scales(P, N, FL, M, prof, tx.texel, SEED, body.fwd, body.side)
    elif fam == 'leathery': o = mk.fam_leathery(P, N, FL, M, prof, tx.texel, SEED, body.fwd, body.side)
    elif fam == 'feathers': o = mk.fam_feathers(P, N, FL, M, prof, tx.texel, SEED)
    elif fam == 'aquatic': o = mk.fam_aquatic(P, N, FL, M, prof, tx.texel, SEED, body.fwd)
    elif fam == 'shell': o = mk.fam_shell(P, N, FL, M, prof, tx.texel, SEED, Rg)
    elif fam == 'amphibian': o = mk.fam_amphibian(P, N, FL, M, prof, tx.texel, SEED)
    else: o = mk.fam_soft(P, N, FL, M, prof, tx.texel, SEED)
    for k in keys: O[k][s:e] = o[k]
    if recolor:
        col_lin[s:e] = mk.region_colour(P, N, M, body, prof)
        a, b = mk.markings(P, N, M, body, prof, SEED); mkA[s:e] = a; mkB[s:e] = b
    print('chunk', e, '/', n, round(time.time() - t0, 1), 's', flush=True)

# ---------- albedo ----------
bt = mk.srgb2lin(base[tx.ty, tx.tx])
if recolor:
    # keep the build's own light and dark detail (shading ratio to a blurred copy, inside UV islands only)
    Lm = base.mean(2); Lb = ndimage.gaussian_filter(Lm, 6 * R / 2048); det = np.clip((Lm / (Lb + 1e-3))[tx.ty, tx.tx], .7, 1.3)
    det = np.where(tx.inner[tx.ty, tx.tx], det, 1)
    c = col_lin
    if mkA.any(): c = c * (1 - mkA[:, None]) + mk.srgb2lin(mk.hexrgb(prof.get('mark_colour', '#1a1612')))[None] * mkA[:, None]
    if mkB.any(): c = c * (1 - mkB[:, None]) + mk.srgb2lin(mk.hexrgb(prof.get('pale_colour', '#efe6d6')))[None] * mkB[:, None]
    c = c * (.94 + .12 * mk.fbm(tx.P, 1 / max(.05, float(np.ptp(body.V, 0).max()) * .04), SEED + 31, 3))[:, None]
    bt = c * det[:, None]
cav = O['cav'] / max(float(np.mean(O['cav'])), 1e-3)          # keep the overall tone the build (or the palette) had
col = bt * cav[:, None]
if O['tip'].any():
    tipc = mk.srgb2lin(mk.hexrgb(prof['tip_colour']))[None] if 'tip_colour' in prof else np.clip(bt * 1.8 + .04, 0, 1)
    col = col * (1 - O['tip'][:, None]) + tipc * O['tip'][:, None]
alb = mk.lin2srgb(np.clip(col, 0, 1))
# ---------- maps ----------
H = O['h'] * float(opt('depth', '1'))
nm = tx.normal_map(H, 1.0)
if old_n is not None:   # add onto the normal map the animal already has (Pteranodon wing fibres)
    nm[..., 0] += old_n[..., 0] / np.maximum(old_n[..., 2], .2); nm[..., 1] += old_n[..., 1] / np.maximum(old_n[..., 2], .2)
    nm /= np.linalg.norm(nm, axis=2, keepdims=True)
hc = H - ndimage.gaussian_filter(tx.image(H), 2)[tx.ty, tx.tx]
cavity = np.clip(1 + hc / (np.percentile(np.abs(hc), 98) + 1e-9) * .35, .55, 1)
AO = np.clip(tx.ao * cavity, 0, 1)
img = lambda v: tx.image(v)
albI = img(alb); nmI = nm; aoI = img(AO); rI = img(np.clip(O['rough'], .05, 1)); mI = img(np.clip(O['metal'], 0, 1))
hI = img(H); oI = img(np.clip(O['opacity'], 0, 1)); sI = img(np.clip(O['sss'], 0, 1)); cI = img(np.clip(O['coat'], 0, 1))
fmax = float(O['furlen'].max()) if fam == 'fur' else 0.
# fur comb direction in texture space: flow = a*dP/dcol + b*dP/drow (least squares per texel)
if fam == 'fur':
    a11 = (tx.dPdc * tx.dPdc).sum(1); a12 = (tx.dPdc * tx.dPdr).sum(1); a22 = (tx.dPdr * tx.dPdr).sum(1)
    b1 = (tx.dPdc * tx.flow).sum(1); b2 = (tx.dPdr * tx.flow).sum(1); dt = a11 * a22 - a12 * a12; dt[np.abs(dt) < 1e-20] = 1e-20
    fu = (a22 * b1 - a12 * b2) / dt; fv = (a11 * b2 - a12 * b1) / dt; l = np.hypot(fu, fv) + 1e-12
    flI = img(np.c_[fu / l, fv / l]); lenI = img(O['furlen'] / (fmax + 1e-9))

to8 = lambda a: Image.fromarray(np.clip(a * 255 + .5, 0, 255).astype(np.uint8))
nm8 = to8(nmI * .5 + .5); orm8 = to8(np.dstack([aoI, rI, mI]))
maps = {'albedo': to8(albI), 'normal': nm8, 'roughness': to8(rI), 'metallic': to8(mI), 'ao': to8(aoI),
        'opacity': to8(oI), 'subsurface': to8(sI), 'clearcoat': to8(cI)}
hn = (hI - hI.min()) / (np.ptp(hI) + 1e-12)
if fam == 'fur': maps['furlength'] = to8(lenI); maps['furflow'] = to8(np.dstack([flI[..., 0] * .5 + .5, flI[..., 1] * .5 + .5, np.zeros_like(lenI)]))
rep['height_range_mm'] = round(float(np.ptp(hI)) * 1000, 3)

# ---------- material settings ----------
mean_alb = mk.srgb2lin(np.median(albI[tx.ty, tx.tx], 0))
coat = float(np.percentile(O['coat'], 90)); sheen = float(np.mean(O['sheen'])); sss = float(np.mean(O['sss']))
opaque = float(O['opacity'].min()) > .98
def setup(gg, size, tag):
    """write the maps (at `size` px) into gg's body material"""
    J = gg.J; m = J['materials'][body.mi]; p = m.setdefault('pbrMetallicRoughness', {})
    rs = lambda im, mode=Image.LANCZOS: im if im.size[0] == size else im.resize((size, size), mode)
    if size < R:   # normal maps are filtered as vectors
        nn = np.asarray(nm8.resize((size, size), Image.BOX)).astype(np.float32) / 255 * 2 - 1; nn /= np.linalg.norm(nn, axis=2, keepdims=True) + 1e-9
        nmi = to8(nn * .5 + .5)
    else: nmi = nm8
    alb_bytes = jpg(rs(maps['albedo']), 92) if tag == 'game' else png(rs(maps['albedo']))
    ti = p['baseColorTexture']['index'] if 'baseColorTexture' in p else None
    if ti is None: p['baseColorTexture'] = {'index': gg.add_image(alb_bytes, 'image/jpeg' if tag == 'game' else 'image/png', 'albedo')}
    else: gg.set_image(J['textures'][ti]['source'], alb_bytes, 'image/jpeg' if tag == 'game' else 'image/png')
    p['baseColorFactor'] = [1, 1, 1, 1]
    nb = jpg(nmi, 93) if tag == 'game' else png(nmi)
    if 'normalTexture' in m: gg.set_image(J['textures'][m['normalTexture']['index']]['source'], nb, 'image/jpeg' if tag == 'game' else 'image/png')
    else: m['normalTexture'] = {'index': gg.add_image(nb, 'image/jpeg' if tag == 'game' else 'image/png', 'normal')}
    m['normalTexture']['scale'] = 1.0
    oi = gg.add_image(jpg(rs(orm8), 92) if tag == 'game' else png(rs(orm8)), 'image/jpeg' if tag == 'game' else 'image/png', 'orm')
    p['metallicRoughnessTexture'] = {'index': oi}; p['roughnessFactor'] = 1.0; p['metallicFactor'] = 1.0
    m['occlusionTexture'] = {'index': oi, 'strength': 1.0}
    ext = m.setdefault('extensions', {})
    if sheen > .05:
        tint = np.clip(mk.lin2srgb(mean_alb) * 1.25 + .06, 0, 1)
        ext['KHR_materials_sheen'] = {'sheenColorFactor': [round(float(c) * sheen, 3) for c in mk.srgb2lin(tint)], 'sheenRoughnessFactor': .55 if fam == 'fur' else .4}
        gg.use_ext('KHR_materials_sheen')
    if coat > .05:
        ci = gg.add_image(jpg(rs(maps['clearcoat'], Image.BILINEAR).resize((min(size, 1024),) * 2), 88), 'image/jpeg', 'clearcoat')
        ext['KHR_materials_clearcoat'] = {'clearcoatFactor': 1.0, 'clearcoatTexture': {'index': ci}, 'clearcoatRoughnessFactor': float(prof.get('coat_rough', .18))}
        gg.use_ext('KHR_materials_clearcoat')
    if prof.get('iridescence'):
        ext['KHR_materials_iridescence'] = {'iridescenceFactor': float(prof['iridescence']), 'iridescenceIor': 1.4, 'iridescenceThicknessMinimum': 200, 'iridescenceThicknessMaximum': 500}
        gg.use_ext('KHR_materials_iridescence')
    if not opaque:
        a_im = np.dstack([np.asarray(rs(maps['albedo'])), np.asarray(rs(maps['opacity']))])
        gg.set_image(J['textures'][p['baseColorTexture']['index']]['source'], png(Image.fromarray(a_im, 'RGBA')), 'image/png'); m['alphaMode'] = 'BLEND'
    if not ext: m.pop('extensions', None)
    ex = m.setdefault('extras', {})
    ex['mf_surface'] = {'format': 'modelforge-surface/1', 'species': SPECIES, 'family': fam, 'set': tag, 'px': size,
                        'subsurface': round(sss, 3), 'subsurface_colour': prof.get('sss_colour', '#c0504a'),
                        'maps': ['albedo', 'normal', 'orm'] + (['clearcoat'] if coat > .05 else []) + (['furlength', 'furflow'] if fam == 'fur' else [])}
    if fam == 'fur':
        fs = min(size, 1024)
        li = gg.add_image(png(maps['furlength'].resize((fs, fs), Image.BILINEAR).convert('L')), 'image/png', 'fur_length')
        fi = gg.add_image(png(maps['furflow'].resize((fs, fs), Image.BILINEAR)), 'image/png', 'fur_flow')
        ex['mf_fur'] = {'lengthTexture': li, 'flowTexture': fi, 'maxLength_m': round(fmax, 4), 'density': float(prof.get('density', 1.)),
                        'comb': float(prof.get('comb', .5)), 'undercoat': float(prof.get('undercoat', .6)), 'hair_mm': float(prof.get('hair_mm', .5))}

def add_furdir(gg):
    """per-point comb direction (mesh space) as a custom attribute _FURDIR on every primitive that uses the body
    material: the cinematic shell fur leans the hair this way (back along the body, down the legs, with gravity)"""
    if fam != 'fur': return
    d = body.flow_v - .35 * body.up[None]; d -= body.VN * (d * body.VN).sum(1, keepdims=True)
    d = mk.unit(d).astype(np.float32); data = d.tobytes()
    J = gg.J; J['bufferViews'].append({'buffer': 0, 'byteLength': len(data), 'target': 34962}); bi = len(J['bufferViews']) - 1; gg.new[bi] = data
    J['accessors'].append({'bufferView': bi, 'componentType': 5126, 'count': len(d), 'type': 'VEC3'}); ai = len(J['accessors']) - 1
    for p_ in gg.prims(body.mi):
        if J['accessors'][p_['attributes']['POSITION']]['count'] == len(d): p_['attributes']['_FURDIR'] = ai

add_furdir(g); setup(g, min(GAME, R), 'game'); rep['out_bytes'] = g.save(OUT)
if CINE:
    os.makedirs(CINE, exist_ok=True)
    for k, im in maps.items(): im.save(os.path.join(CINE, '%s_%s.png' % (SPECIES, k)))
    Image.fromarray((hn * 65535 + .5).astype(np.uint16)).save(os.path.join(CINE, '%s_height16.png' % SPECIES))
    gc = Glb(IN); add_furdir(gc); setup(gc, R, 'cinematic'); rep['cine_bytes'] = gc.save(os.path.join(CINE, '%s_cinematic.glb' % SPECIES))
    json.dump({'species': SPECIES, 'family': fam, 'px': R, 'texel_mm': rep['texel_mm'], 'height_range_mm': rep['height_range_mm'],
               'maps': sorted(list(maps) + ['height16']), 'profile': prof, 'source': os.path.basename(IN),
               'made_by': 'recon/creatures_v2/species_skin.py (computed, no photo pixels)'}, open(os.path.join(CINE, 'manifest.json'), 'w'), indent=1)
if PREV:
    os.makedirs(PREV, exist_ok=True); k = 1024
    tiles = [maps['albedo'], nm8, maps['roughness'], maps['ao']] + ([maps['furlength'], maps['furflow']] if fam == 'fur' else [maps['subsurface'], maps['clearcoat']])
    sheet = Image.new('RGB', (k * 3, k * 2))
    for i, t in enumerate(tiles): sheet.paste(t.convert('RGB').resize((k, k)), ((i % 3) * k, (i // 3) * k))
    sheet.resize((k * 3 // 2, k)).save(os.path.join(PREV, SPECIES + '_maps.jpg'), quality=88)
rep['seconds'] = round(time.time() - t0, 1)
print(json.dumps(rep))
