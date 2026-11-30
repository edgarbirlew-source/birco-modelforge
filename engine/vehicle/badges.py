"""Badge layer for ModelForge vehicles.

Badges, emblems, logos, brand script, grille badges and license-plate text live on
their own nodes, named ``badge__<kind>__<original>``. The workbench shows that
layer and can hide it. A game export (``--game``) removes it, and the game-export
gate fails if any of it is still in the file.

The body geometry buffer is not rewritten when nodes are only renamed. Baked
texture marks are painted out of the body image and copied onto a separate
``badge__decal`` card; the body's vertex positions stay as they were.

  python -m engine.vehicle.badges --game IN.glb OUT.glb
  python -m engine.vehicle.badges --audit PATH.glb
  python -m engine.vehicle.badges --separate-baked IN.glb OUT.glb
"""
import hashlib, json, os, struct, sys
import numpy as np

KINDS = ('emblem', 'logo', 'script', 'grille', 'plate_text', 'decal', 'badge')
PREFIX = 'badge__'

# Words that are a badge layer. Matched on '_' boundaries so "endplate",
# "skid_plate", "starboard" and "lettering" are not badges.
_BADGE_WORD = ('badge', 'badges', 'emblem', 'logo', 'crest', 'marque')
# plate blanks, pockets and brackets stay. Only the characters are a layer.
_PLATE_TEXT = ('plate_text', 'plate_char', 'plate_letter', 'plate_digit', 'plate_glyph', 'licplate_text', 'license_text')


def bare_name(name):
    """Name with one badge-layer prefix removed, so gates still see kit_livery_star."""
    n = name or ''
    if not n.lower().startswith(PREFIX):
        return n
    rest = n[len(PREFIX):]
    kind, sep, original = rest.partition('__')
    if sep and kind in KINDS:
        return original
    return rest


def layer_name(name, kind):
    """``badge__<kind>__<original>``. Already-prefixed names are left as they are."""
    if not name or name.lower().startswith(PREFIX):
        return name
    if kind not in KINDS:
        kind = 'badge'
    return f'{PREFIX}{kind}__{name}'


def _tokens(name):
    return [t for t in (name or '').lower().replace('-', '_').split('_') if t]


def badge_kind(name, extra=None):
    """Kind of badge this node is, or None when it is ordinary vehicle geometry.

    ``extra`` is an optional {exact name: kind} map for parts whose names do not
    say "badge" (the F-350 grille oval and SUPER DUTY letters are ``grille_4``).
    """
    if not name:
        return None
    if extra and name in extra:
        return extra[name]
    low = name.lower()
    if low.startswith(PREFIX):
        rest = low[len(PREFIX):]
        kind, sep, _ = rest.partition('__')
        if sep and kind in KINDS:
            return kind
        return badge_kind(bare_name(name)) or 'badge'
    if 'decal_boss' in low or low.startswith('decal_boss'):
        return 'script'
    if 'livery_star' in low:
        return 'emblem'
    if any(k in low for k in _PLATE_TEXT):
        return 'plate_text'
    toks = set(_tokens(bare_name(name) if low.startswith(PREFIX) else name))
    if 'script' in toks:
        return 'script'
    if toks & {'emblem', 'crest', 'logo', 'marque'}:
        return 'logo' if toks & {'logo', 'marque'} else 'emblem'
    if toks & {'badge', 'badges'}:
        if 'letters' in toks or 'script' in toks:
            return 'script'
        if 'fender' in toks:
            return 'script'
        if 'door' in toks:
            return 'emblem'
        if 'grille' in toks:
            return 'grille'
        return 'badge'
    return None


def f350_grille_script(names):
    """SUPER DUTY letters and the Ford oval on the C15 grille are brand script and a grille badge.
    They keep grille indices, so this only applies when the C15 fender badges are in the same file."""
    if not any('badges_c15' in (n or '') for n in names):
        return {}
    return {'grille_4': 'script', 'grille_5': 'emblem', 'grille_6': 'emblem', 'grille_7': 'script'}


def is_badge_node(name, extra=None):
    return badge_kind(name, extra) is not None


# ---------------------------------------------------------------- glTF bytes
def read_glb(path):
    data = open(path, 'rb').read()
    if data[:4] != b'glTF':
        raise ValueError(f'{path}: not a GLB')
    jlen, jtype = struct.unpack_from('<II', data, 12)
    if jtype != 0x4E4F534A:
        raise ValueError(f'{path}: first chunk is not JSON')
    gltf = json.loads(data[20:20 + jlen])
    off = 20 + jlen
    blob, btype = b'', 0x004E4942
    if off + 8 <= len(data):
        blen, btype = struct.unpack_from('<II', data, off)
        blob = data[off + 8:off + 8 + blen]
    return gltf, blob, btype


def write_glb(path, gltf, blob, btype=0x004E4942):
    js = json.dumps(gltf, separators=(',', ':')).encode()
    js += b' ' * ((4 - len(js) % 4) % 4)
    body = struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), btype) + blob
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 12 + len(body)) + body)


def node_names(gltf):
    return [n.get('name', '') for n in gltf.get('nodes', [])]


def _mesh_names(gltf):
    return [m.get('name', '') for m in gltf.get('meshes', [])]


# ---------------------------------------------------------------- retag and strip
def _retag_node(node, meshes, extra):
    """Rename one node (and its mesh, when the mesh is named the same) onto the badge layer."""
    name = node.get('name', '')
    kind = badge_kind(name, extra)
    if not kind or name.lower().startswith(PREFIX):
        # mesh may still carry a legacy name
        if 'mesh' in node:
            mn = meshes[node['mesh']].get('name', '')
            mk = badge_kind(mn, extra)
            if mk and not mn.lower().startswith(PREFIX):
                meshes[node['mesh']]['name'] = layer_name(mn, mk)
                node.setdefault('extras', {})['mf_layer'] = 'badge'
                node['extras']['mf_badge'] = mk
                return True
        return False
    new = layer_name(name, kind)
    node['name'] = new
    node.setdefault('extras', {})['mf_layer'] = 'badge'
    node['extras']['mf_badge'] = kind
    if 'mesh' in node:
        mn = meshes[node['mesh']].get('name', '')
        if mn == name or badge_kind(mn, extra):
            meshes[node['mesh']]['name'] = new
    return True


def retag_gltf(gltf):
    """Move badge geometry onto ``badge__`` names. Returns the list of renames. Geometry bytes are untouched."""
    extra = f350_grille_script(node_names(gltf) + _mesh_names(gltf))
    meshes = gltf.get('meshes', [])
    renamed = []
    for node in gltf.get('nodes', []):
        old = node.get('name', '')
        if _retag_node(node, meshes, extra) and node.get('name') != old:
            renamed.append({'from': old, 'to': node.get('name'), 'kind': node.get('extras', {}).get('mf_badge')})
    return renamed


def _remap_dropped(gltf, drop):
    """Delete node indices in ``drop`` and fix children, scene roots, skins and animation channels."""
    nodes = gltf.get('nodes', [])
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[c] = i
    for i in list(drop):
        kids = [c for c in nodes[i].get('children', []) if c not in drop]
        p = parent.get(i)
        if p is not None and p not in drop:
            ch = [c for c in nodes[p].get('children', []) if c != i]
            nodes[p]['children'] = ch + kids
        else:
            for sc in gltf.get('scenes', []):
                if i in sc.get('nodes', []):
                    sc['nodes'] = [c for c in sc['nodes'] if c != i] + kids
    keep = [i for i in range(len(nodes)) if i not in drop]
    mp = {old: new for new, old in enumerate(keep)}
    new_nodes = []
    for i in keep:
        n = nodes[i]
        if 'children' in n:
            n['children'] = [mp[c] for c in n['children'] if c in mp]
            if not n['children']:
                del n['children']
        new_nodes.append(n)
    gltf['nodes'] = new_nodes
    for sc in gltf.get('scenes', []):
        sc['nodes'] = [mp[i] for i in sc.get('nodes', []) if i in mp]
    for sk in gltf.get('skins', []):
        if 'skeleton' in sk:
            sk['skeleton'] = mp.get(sk['skeleton'], sk['skeleton'])
        if 'joints' in sk:
            sk['joints'] = [mp[j] for j in sk['joints'] if j in mp]
    for anim in gltf.get('animations', []):
        kept = []
        for ch in anim.get('channels', []):
            tgt = ch.get('target', {})
            if 'node' in tgt:
                if tgt['node'] not in mp:
                    continue
                tgt['node'] = mp[tgt['node']]
            kept.append(ch)
        anim['channels'] = kept
    return len(drop)


def strip_gltf(gltf):
    """Remove the badge layer. Returns how many nodes were removed."""
    extra = f350_grille_script(node_names(gltf) + _mesh_names(gltf))
    drop = {i for i, n in enumerate(gltf.get('nodes', [])) if is_badge_node(n.get('name', ''), extra)}
    if not drop:
        return 0
    return _remap_dropped(gltf, drop)


def audit(path):
    """What badge geometry a file has, and whether it is already on the badge layer."""
    gltf, blob, _ = read_glb(path)
    extra = f350_grille_script(node_names(gltf) + _mesh_names(gltf))
    rows = []
    for n in gltf.get('nodes', []):
        name = n.get('name', '')
        kind = badge_kind(name, extra)
        if not kind and 'mesh' in n:
            kind = badge_kind(gltf['meshes'][n['mesh']].get('name', ''), extra)
        if not kind:
            continue
        rows.append({'name': name, 'kind': kind, 'layered': name.lower().startswith(PREFIX),
                     'mesh': n.get('mesh')})
    baked = baked_marks(gltf, blob)
    return {'file': path, 'badges': rows, 'layered': sum(1 for r in rows if r['layered']),
            'untagged': sum(1 for r in rows if not r['layered']), 'baked_marks': baked}


def game_problems(path):
    """Names that must not be in a game file: the badge layer, or badge geometry that was never separated."""
    gltf, _, _ = read_glb(path)
    extra = f350_grille_script(node_names(gltf) + _mesh_names(gltf))
    bad = []
    for n in gltf.get('nodes', []):
        name = n.get('name', '')
        if name.lower().startswith(PREFIX) or is_badge_node(name, extra):
            bad.append(name)
        if 'mesh' in n:
            mn = gltf['meshes'][n['mesh']].get('name', '')
            if mn.lower().startswith(PREFIX) or is_badge_node(mn, extra):
                if mn not in bad:
                    bad.append(mn)
    return bad


def assert_game_clean(path):
    """Game-export gate. Raises SystemExit when a badge layer is still in the file."""
    bad = game_problems(path)
    if bad:
        raise SystemExit(f'{path}: game export still has a badge layer: {bad[:12]}')
    return True


def retag_file(src, dst=None):
    gltf, blob, btype = read_glb(src)
    renamed = retag_gltf(gltf)
    if renamed and dst:
        write_glb(dst, gltf, blob, btype)
    return renamed


def strip_file(src, dst):
    """Write ``dst`` with the badge layer removed. Returns the number of nodes removed.
    When nothing is a badge, ``dst`` is a byte copy of ``src`` so an unchanged car stays unchanged."""
    gltf, blob, btype = read_glb(src)
    n = strip_gltf(gltf)
    if n == 0:
        if os.path.abspath(src) != os.path.abspath(dst):
            open(dst, 'wb').write(open(src, 'rb').read())
        return 0
    write_glb(dst, gltf, blob, btype)
    return n


def prepare_game(src):
    """Path to feed a game export: a temp file when badges had to be removed, otherwise ``src``."""
    import tempfile
    gltf, blob, btype = read_glb(src)
    n = strip_gltf(gltf)
    if n == 0:
        return src, 0
    fd, tmp = tempfile.mkstemp(suffix='.glb', prefix='mf-nobadge-')
    os.close(fd)
    write_glb(tmp, gltf, blob, btype)
    return tmp, n


# ---------------------------------------------------------------- baked texture marks
def _image_bytes(gltf, blob, index):
    im = gltf['images'][index]
    if 'bufferView' not in im:
        return None, im.get('mimeType', 'image/png')
    bv = gltf['bufferViews'][im['bufferView']]
    start = bv.get('byteOffset', 0)
    return bytes(blob[start:start + bv['byteLength']]), im.get('mimeType', 'image/png')


def _paint_materials(gltf):
    """Materials whose base-colour image is body paint, not a lamp, glass or tyre."""
    out = []
    for i, m in enumerate(gltf.get('materials', [])):
        name = (m.get('name') or '').lower()
        if any(k in name for k in ('lamp', 'light', 'glass', 'tyre', 'tire', 'wheel', 'rubber')):
            continue
        if not any(k in name for k in ('paint', 'body', 'misc')):
            continue
        tex = (m.get('pbrMetallicRoughness') or {}).get('baseColorTexture')
        if not tex:
            continue
        src = gltf['textures'][tex['index']].get('source')
        if src is None:
            continue
        out.append((i, src))
    return out


def _marks_in_image(im):
    """Compact high-contrast islands. A stripe, a lamp wash or a whole livery panel is not a badge."""
    a = np.asarray(im.convert('RGB'), np.float32)
    h, w, _ = a.shape
    if h < 16 or w < 16:
        return []
    # wide box blur as the local paint colour. Colour distance, not luminance:
    # a red emblem on blue paint can have the same brightness.
    k = max(12, min(h, w) // 6)          # wider than a badge, so the mark does not become its own background

    def blur(img):
        pad = np.pad(img, k, mode='edge')
        ii = np.pad(pad, ((1, 0), (1, 0)), mode='constant').cumsum(0).cumsum(1)
        s = 2 * k + 1
        return (ii[s:, s:] - ii[:-s, s:] - ii[s:, :-s] + ii[:-s, :-s]) / (s * s)

    bg = np.dstack([blur(a[:, :, c]) for c in range(3)])
    diff = np.linalg.norm(a - bg, axis=2)
    mask = diff > 48
    # drop a 2 px border: image edges are panel cuts, not emblems
    mask[:2, :] = mask[-2:, :] = mask[:, :2] = mask[:, -2:] = False
    seen = np.zeros(mask.shape, bool)
    area_img = h * w
    found = []
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if seen[y0, x0]:
            continue
        stack = [(y0, x0)]
        seen[y0, x0] = True
        cells = []
        while stack:
            y, x = stack.pop()
            cells.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        if len(cells) < 12:
            continue
        yy = np.array([c[0] for c in cells]); xx = np.array([c[1] for c in cells])
        yA, yB, xA, xB = int(yy.min()), int(yy.max()) + 1, int(xx.min()), int(xx.max()) + 1
        bw, bh = xB - xA, yB - yA
        area = len(cells)
        if not (0.0015 * area_img <= area <= 0.06 * area_img):
            continue
        aspect = bw / max(bh, 1)
        if not (0.35 <= aspect <= 2.8):
            continue
        if area / max(bw * bh, 1) < 0.28:
            continue
        found.append({'box': (xA, yA, xB, yB), 'pixels': area})
        if len(found) > 8:
            return []          # a livery, not a handful of badges
    return found


def baked_marks(gltf, blob):
    """How many badge-sized marks sit in body-paint images. Does not change the file."""
    try:
        from PIL import Image
        import io
    except ImportError:
        return {'skipped': 'no PIL'}
    n = 0
    notes = []
    for _mi, src in _paint_materials(gltf):
        raw, _mime = _image_bytes(gltf, blob, src)
        if not raw:
            continue
        try:
            im = Image.open(io.BytesIO(raw))
        except Exception as e:
            notes.append(str(e)); continue
        marks = _marks_in_image(im)
        n += len(marks)
    return {'count': n, 'notes': notes}


def _acc(gltf, blob, i):
    a = gltf['accessors'][i]
    bv = gltf['bufferViews'][a['bufferView']]
    nc = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a['componentType']]
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    d = np.frombuffer(blob, dt, a['count'] * nc, start).reshape(a['count'], nc).astype(np.float64)
    return d


def _bary(uv, p):
    A = np.array([uv[1] - uv[0], uv[2] - uv[0]], float).T
    try:
        w = np.linalg.solve(A, np.asarray(p, float) - uv[0])
    except np.linalg.LinAlgError:
        return None
    b = np.array([1 - w[0] - w[1], w[0], w[1]])
    if (b >= -1e-4).all():
        return b
    return None


def _decal_card(pos, uv, box, wh):
    """A quad in the badge's plane covering the texture box, or None when no triangle covers it."""
    x0, y0, x1, y1 = box
    W, H = wh
    samples = [(u, v) for u in np.linspace((x0 + 0.5) / W, (x1 - 0.5) / W, 5)
               for v in np.linspace(1 - (y1 - 0.5) / H, 1 - (y0 + 0.5) / H, 5)]
    pts = []
    for i in range(0, len(pos), 3):
        tri_p = pos[i:i + 3]; tri_uv = uv[i:i + 3]
        for u, v in samples:
            b = _bary(tri_uv, (u, v))
            if b is not None:
                pts.append(b @ tri_p)
    if len(pts) < 3:
        return None
    P = np.vstack(pts)
    c = P.mean(0)
    _, _, vt = np.linalg.svd(P - c, full_matrices=False)
    t0, t1 = vt[0], vt[1]
    nrm = np.cross(t0, t1)
    ln = np.linalg.norm(nrm)
    if ln < 1e-9:
        return None
    nrm = nrm / ln
    local = np.c_[(P - c) @ t0, (P - c) @ t1]
    mn, mx = local.min(0), local.max(0)
    corners = []
    uvs = []
    for su, sv, uu, vv in ((0, 0, x0 / W, 1 - y1 / H), (1, 0, x1 / W, 1 - y1 / H),
                           (1, 1, x1 / W, 1 - y0 / H), (0, 1, x0 / W, 1 - y0 / H)):
        corners.append(c + t0 * (mn[0] + su * (mx[0] - mn[0])) + t1 * (mn[1] + sv * (mx[1] - mn[1])) + nrm * 0.0012)
        uvs.append((uu, vv))
    # two triangles, facing along the normal
    idx = np.array([0, 1, 2, 0, 2, 3], np.uint32)
    return np.vstack(corners).astype(np.float32), np.array(uvs, np.float32), idx, nrm.astype(np.float32)


def _append_view(gltf, blob, raw):
    raw = raw + b'\0' * ((4 - len(raw) % 4) % 4)
    start = len(blob)
    blob = blob + raw
    gltf.setdefault('bufferViews', []).append({'buffer': 0, 'byteOffset': start, 'byteLength': len(raw)})
    gltf['buffers'][0]['byteLength'] = len(blob)
    return blob, len(gltf['bufferViews']) - 1


def _append_accessor(gltf, blob, arr, typ, comp, target=None):
    arr = np.ascontiguousarray(arr)
    blob, view = _append_view(gltf, blob, arr.tobytes())
    acc = {'bufferView': view, 'componentType': comp, 'count': len(arr), 'type': typ}
    if typ == 'VEC3':
        acc['min'] = arr.min(0).tolist(); acc['max'] = arr.max(0).tolist()
    if target:
        gltf['bufferViews'][view]['target'] = target
    gltf.setdefault('accessors', []).append(acc)
    return blob, len(gltf['accessors']) - 1


def separate_baked(src, dst, boxes=None):
    """Paint badge-sized marks out of body paint and put them on ``badge__decal`` cards.

    ``boxes`` is an optional list of (x0, y0, x1, y1) on the body-paint image.
    Without it, compact high-contrast marks are detected. Body vertex positions
    are not moved. When no mark is found the file is left untouched and ``dst``
    is not written. Returns a short report.
    """
    from PIL import Image
    import io
    gltf, blob, btype = read_glb(src)
    paints = _paint_materials(gltf)
    if not paints:
        return {'separated': 0, 'why': 'no textured body paint'}
    # group paint materials by image
    by_image = {}
    for mi, src_i in paints:
        by_image.setdefault(src_i, []).append(mi)
    cards = []
    painted = {}          # image index -> new png bytes
    for src_i, mats in by_image.items():
        raw, mime = _image_bytes(gltf, blob, src_i)
        if not raw:
            continue
        im = Image.open(io.BytesIO(raw)).convert('RGB')
        if boxes:
            marks = [{'box': tuple(b), 'pixels': (b[2] - b[0]) * (b[3] - b[1])} for b in boxes]
        else:
            marks = _marks_in_image(im)
        if not marks:
            continue
        a = np.asarray(im, np.float32)
        # which triangles see each mark
        for node in gltf.get('nodes', []):
            if 'mesh' not in node or is_badge_node(node.get('name', '')):
                continue
            mesh = gltf['meshes'][node['mesh']]
            for prim in mesh.get('primitives', []):
                if prim.get('material') not in mats or 'TEXCOORD_0' not in prim.get('attributes', {}):
                    continue
                pos = _acc(gltf, blob, prim['attributes']['POSITION'])
                uv = _acc(gltf, blob, prim['attributes']['TEXCOORD_0'])
                idx = _acc(gltf, blob, prim['indices']).astype(np.int64).reshape(-1) if 'indices' in prim else np.arange(len(pos))
                tri_p = pos[idx].reshape(-1, 3, 3)
                tri_uv = uv[idx].reshape(-1, 3, 2)
                for mk in marks:
                    card = _decal_card(tri_p.reshape(-1, 3), tri_uv.reshape(-1, 2), mk['box'], im.size)
                    if card is None:
                        continue
                    cards.append(card)
                    x0, y0, x1, y1 = mk['box']
                    # paint the mark out of the body image, row-wise, same idea as paintout.fill_box
                    k = 2
                    x0c, y0c = max(x0, k), max(y0, k)
                    x1c, y1c = min(x1, a.shape[1] - k), min(y1, a.shape[0] - k)
                    if x1c <= x0c or y1c <= y0c:
                        continue
                    L = a[y0c:y1c, x0c - k:x0c].mean(1)
                    R = a[y0c:y1c, x1c:x1c + k].mean(1)
                    nx = x1c - x0c
                    tx = ((np.arange(nx) + 0.5) / nx)[None, :, None]
                    a[y0c:y1c, x0c:x1c] = L[:, None, :] * (1 - tx) + R[:, None, :] * tx
        if cards:
            buf = io.BytesIO(); Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(buf, 'PNG')
            painted[src_i] = buf.getvalue()
    if not cards:
        return {'separated': 0, 'why': 'no badge-sized mark on body paint'}
    # point body materials at the painted image; the decal keeps the original
    for src_i, png in painted.items():
        blob, view = _append_view(gltf, blob, png)
        gltf.setdefault('images', []).append({'bufferView': view, 'mimeType': 'image/png', 'name': 'badge_paint_cleared'})
        new_img = len(gltf['images']) - 1
        gltf.setdefault('textures', []).append({'source': new_img})
        new_tex = len(gltf['textures']) - 1
        for mi in by_image[src_i]:
            gltf['materials'][mi]['pbrMetallicRoughness']['baseColorTexture'] = {'index': new_tex}
    # one material for the decals: the original image of the first painted source
    src0 = next(iter(painted))
    orig_tex = None
    for m in gltf['materials']:
        tex = (m.get('pbrMetallicRoughness') or {}).get('baseColorTexture')
        if tex and gltf['textures'][tex['index']].get('source') == src0:
            orig_tex = tex['index']; break
    if orig_tex is None:
        # the body materials were retargeted; find a texture that still points at src0
        for ti, t in enumerate(gltf.get('textures', [])):
            if t.get('source') == src0:
                orig_tex = ti; break
    decal_mat = {'name': 'badge__decal', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.45,
                                                                  'baseColorTexture': {'index': orig_tex}}, 'doubleSided': True}
    gltf.setdefault('materials', []).append(decal_mat)
    mat_i = len(gltf['materials']) - 1
    for i, (pos, uv, idx, nrm) in enumerate(cards):
        normals = np.tile(nrm, (len(pos), 1))
        blob, ap = _append_accessor(gltf, blob, pos, 'VEC3', 5126, 34962)
        blob, an = _append_accessor(gltf, blob, normals, 'VEC3', 5126, 34962)
        blob, au = _append_accessor(gltf, blob, uv, 'VEC2', 5126, 34962)
        blob, ai = _append_accessor(gltf, blob, idx, 'SCALAR', 5125, 34963)
        gltf.setdefault('meshes', []).append({'name': f'badge__decal__{i}', 'primitives': [
            {'attributes': {'POSITION': ap, 'NORMAL': an, 'TEXCOORD_0': au}, 'indices': ai, 'material': mat_i}]})
        mesh_i = len(gltf['meshes']) - 1
        gltf['nodes'].append({'name': f'badge__decal__{i}', 'mesh': mesh_i,
                              'extras': {'mf_layer': 'badge', 'mf_badge': 'decal'}})
        node_i = len(gltf['nodes']) - 1
        gltf['scenes'][gltf.get('scene', 0)].setdefault('nodes', []).append(node_i)
    if dst:
        write_glb(dst, gltf, blob, btype)
    return {'separated': len(cards), 'images': len(painted)}


# ---------------------------------------------------------------- drawing (before / after)
def render_png(path, out, view='side', hide_badges=False, size=(960, 540), closeup=False):
    """Flat shaded picture of a vehicle. ``hide_badges`` is the game export (layer off)."""
    from PIL import Image, ImageDraw
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
    from engine.vehicle.glb import Model
    m = Model(path)
    extra = f350_grille_script([p.name for p in m.parts])
    parts = [p for p in m.parts if not (hide_badges and is_badge_node(p.name, extra))]
    if not parts:
        raise ValueError(path + ': nothing to draw')
    badges = [p for p in m.parts if is_badge_node(p.name, extra)]
    V_all = np.vstack([p.V for p in parts])
    if closeup and badges and not hide_badges:
        B = np.vstack([p.V for p in badges])
        c = (B.min(0) + B.max(0)) / 2
        r = max(float((B.max(0) - B.min(0)).max()) * 1.8, 0.35)
        lo = c - r; hi = c + r
    else:
        lo, hi = V_all.min(0), V_all.max(0)
        pad = (hi - lo) * 0.04 + 0.02
        lo, hi = lo - pad, hi + pad
    # camera: side looks along +x (right), front along -y (nose), three-quarter mixes both
    if view == 'front':
        axes = (0, 2)          # x, z
        depth = 1
    elif view == 'quarter':
        axes = None
    else:
        axes = (1, 2)          # nose, up
        depth = 0
    W, H = size
    img = Image.new('RGB', size, (232, 236, 241))
    drw = ImageDraw.Draw(img)
    tris = []
    for p in parts:
        badge = is_badge_node(p.name, extra)
        col = p.col[p.F].mean(1)
        a, b, c = p.V[p.F[:, 0]], p.V[p.F[:, 1]], p.V[p.F[:, 2]]
        n = np.cross(b - a, c - a)
        if view == 'quarter':
            fwd = np.array([0.55, -0.75, 0.25]); fwd = fwd / np.linalg.norm(fwd)
            right = np.cross(np.array([0.0, 0.0, 1.0]), fwd); right /= np.linalg.norm(right)
            up = np.cross(fwd, right)
            def proj(V):
                return np.c_[V @ right, V @ up], V @ fwd
            (a2, ad), (b2, bd), (c2, cd) = proj(a), proj(b), proj(c)
            shade = np.clip(0.45 + 0.7 * np.abs(n @ fwd) / (np.linalg.norm(n, axis=1) + 1e-9), 0.35, 1.15)
            depth_v = (ad + bd + cd) / 3
            xy = (a2, b2, c2)
        else:
            i, j = axes
            shade = np.clip(0.4 + 0.75 * (np.abs(n[:, depth]) / (np.linalg.norm(n, axis=1) + 1e-9)), 0.35, 1.15)
            depth_v = (a[:, depth] + b[:, depth] + c[:, depth]) / 3
            xy = (a[:, [i, j]], b[:, [i, j]], c[:, [i, j]])
        span = hi - lo
        if view == 'quarter':
            # span from projected bounds of the whole cloud
            pass
        for t in range(len(p.F)):
            rgb = np.clip(col[t] * shade[t], 0, 1)
            if badge:
                rgb = np.clip(rgb * 0.35 + np.array([0.85, 0.62, 0.12]) * 0.65, 0, 1)
            tris.append((float(depth_v[t]), xy[0][t], xy[1][t], xy[2][t], tuple(int(v * 255) for v in rgb)))
    if view == 'quarter':
        cloud = np.vstack([t[1] for t in tris] + [t[2] for t in tris] + [t[3] for t in tris])
        lo2, hi2 = cloud.min(0), cloud.max(0)
    else:
        i, j = axes
        lo2 = np.array([lo[i], lo[j]]); hi2 = np.array([hi[i], hi[j]])
    span = np.maximum(hi2 - lo2, 1e-4)
    sc = min((W - 16) / span[0], (H - 16) / span[1])

    def pix(p):
        return ((p[0] - lo2[0]) * sc + 8, H - 8 - (p[1] - lo2[1]) * sc)

    tris.sort(key=lambda t: t[0])
    for _d, a, b, c, rgb in tris:
        drw.polygon([pix(a), pix(b), pix(c)], fill=rgb)
    img.save(out)
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main(argv):
    if len(argv) < 2 or argv[1] in ('-h', '--help'):
        print(__doc__); return 0
    cmd = argv[1]
    if cmd == '--game':
        n = strip_file(argv[2], argv[3])
        assert_game_clean(argv[3])
        print(json.dumps({'stripped_nodes': n, 'out': argv[3], 'badge_layer': 'removed'}))
        return 0
    if cmd == '--audit':
        print(json.dumps(audit(argv[2]), indent=1)); return 0
    if cmd == '--retag':
        renamed = retag_file(argv[2], argv[3])
        print(json.dumps({'renamed': renamed}))
        return 0
    if cmd == '--separate-baked':
        rep = separate_baked(argv[2], argv[3] if len(argv) > 3 else argv[2])
        print(json.dumps(rep))
        return 0
    if cmd == '--check-game':
        assert_game_clean(argv[2])
        print('clean', argv[2]); return 0
    print('unknown', cmd); return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
