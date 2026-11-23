# usage: python3 car_paint.py -- in.glb out.glb [ITERS=60] [PIN_DEG=180] [DEPTH=0.55]
# Viewer finish for a smoothed car (car_smooth.py output):
#  - paint_body becomes real car paint: one flat colour (median of the scan texture over the paint faces, so the
#    scan's painted-on highlights and mismatched atlas patches are gone), metallic base under a glossy clearcoat
#    (exported as KHR_materials_clearcoat);
#  - the paint surface is Taubin-smoothed (no shrinking) to take out scan wrinkles; vertices on a material border,
#    an open edge or (if PIN_DEG is set below 180) a crease sharper than PIN_DEG stay put, so panel lines and trim joins keep their place;
#  - normals are rebuilt (smooth by angle) and the wrinkle measure is printed before and after.
import bpy, bmesh, sys, math
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = a[0], a[1]
ITERS = int(a[2]) if len(a) > 2 else 60
PIN = math.radians(float(a[3]) if len(a) > 3 else 180)
DEPTH = float(a[4]) if len(a) > 4 else 0.55
SHARP = math.radians(50)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
paint = bpy.data.materials['paint_body']

def paint_index(o):
    return next((i for i, m in enumerate(o.data.materials) if m == paint), None)

def tex_image(m):
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image: return n.image

def wrinkle(bm, pi):
    d = [e.calc_face_angle() for e in bm.edges if len(e.link_faces) == 2 and all(f.material_index == pi for f in e.link_faces)]
    d = np.degrees(np.array(d)) if d else np.zeros(1); return np.median(d), np.percentile(d, 90), np.percentile(d, 99)

# 1. paint colour: area-weighted median of the texture under each paint face (linear RGB)
img = tex_image(paint); W, H = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
cols, wts = [], []
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    pi = paint_index(o)
    if pi is None: continue
    uv = o.data.uv_layers.active.data
    for p in o.data.polygons:
        if p.material_index != pi: continue
        u = sum(uv[l].uv[0] for l in p.loop_indices) / p.loop_total; v = sum(uv[l].uv[1] for l in p.loop_indices) / p.loop_total
        x = min(W - 1, max(0, int((u % 1) * W))); y = min(H - 1, max(0, int((v % 1) * H)))
        cols.append(px[y, x, :3]); wts.append(p.area)
cols = np.array(cols); wts = np.array(wts)
# drop the brightest and darkest third (baked highlights, baked shadow), then weighted median per channel
lum = cols @ np.array([0.2126, 0.7152, 0.0722]); lo, hi = np.percentile(lum, [33, 67]); k = (lum >= lo) & (lum <= hi)
def wmed(x, w):
    o = np.argsort(x); c = np.cumsum(w[o]); return x[o][np.searchsorted(c, c[-1] / 2)]
base = [float(wmed(cols[k, i], wts[k])) * DEPTH for i in range(3)]  # the scan's mid tones carry baked light; deepen to the paint itself
Y = 0.2126 * base[0] + 0.7152 * base[1] + 0.0722 * base[2]
base = [max(0.0, Y + (c - Y) * 1.3) for c in base]  # a little more colour than the flat-lit mid tones
print('PAINT colour (linear) %.3f %.3f %.3f from %d faces' % (*base, len(cols)))

# 2. new paint material: flat metallic base under clearcoat
nt = paint.node_tree; nt.nodes.clear()
bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled'); out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(bsdf.outputs[0], out.inputs[0])
bsdf.inputs['Base Color'].default_value = (*base, 1)
bsdf.inputs['Metallic'].default_value = 0.7
bsdf.inputs['Roughness'].default_value = 0.3
bsdf.inputs['Coat Weight'].default_value = 1.0
bsdf.inputs['Coat Roughness'].default_value = 0.03
paint.use_backface_culling = False

# 3. Taubin smoothing of the paint surface, borders and creases pinned
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    pi = paint_index(o)
    if pi is None: continue
    bpy.context.view_layer.objects.active = o
    for s in bpy.context.selected_objects: s.select_set(False)
    o.select_set(True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)  # glTF import splits verts at UV and normal seams; weld for adjacency
    bm.verts.ensure_lookup_table(); bm.normal_update()
    m0 = wrinkle(bm, pi)
    free = np.zeros(len(bm.verts), bool)
    for v in bm.verts:
        if not v.link_faces or any(f.material_index != pi for f in v.link_faces): continue
        if any(len(e.link_faces) != 2 or e.calc_face_angle() > PIN for e in v.link_edges): continue
        free[v.index] = True
    ed = np.array([(e.verts[0].index, e.verts[1].index) for e in bm.edges]); n = len(bm.verts)
    deg = np.bincount(ed.ravel(), minlength=n).astype(np.float64)
    co = np.array([v.co[:] for v in bm.verts], dtype=np.float64)
    def step(co, lam):
        s = np.zeros_like(co); np.add.at(s, ed[:, 0], co[ed[:, 1]]); np.add.at(s, ed[:, 1], co[ed[:, 0]])
        avg = s / np.maximum(deg, 1)[:, None]; nc = co.copy(); nc[free] += lam * (avg[free] - co[free]); return nc
    start = co.copy()
    for _ in range(ITERS): co = step(step(co, 0.5), -0.53)
    mv = np.linalg.norm(co - start, axis=1)
    for v in bm.verts: v.co = co[v.index]
    bm.normal_update(); m1 = wrinkle(bm, pi)
    bm.to_mesh(o.data); bm.free()
    print('SMOOTH %-14s free %6d/%6d  moved median %.2f mm max %.1f mm  dihedral med/p90/p99 %.1f/%.1f/%.1f -> %.1f/%.1f/%.1f deg'
          % (o.name, free.sum(), n, np.median(mv[free]) * 1000 if free.any() else 0, mv.max() * 1000 if n else 0, *m0, *m1))
    if o.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
    bpy.ops.object.shade_smooth_by_angle(angle=SHARP)

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88, export_animations=False,
                          export_skins=False, export_morph=False, export_normals=True, export_tangents=False, export_draco_mesh_compression_enable=False)
print('WROTE', OUT)
