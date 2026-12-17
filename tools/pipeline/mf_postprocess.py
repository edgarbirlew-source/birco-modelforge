"""ModelForge headless post-process (Stage 5 of the modular 2D-to-3D pipeline spec, tools/pipeline/README.md).

Takes a raw image-to-3D mesh (GLB/GLTF/OBJ/PLY/FBX) and returns a clean, game-ready part:
  1. import + join + apply transforms, keep the part name (component identity)
  2. scale to the spec size (rule R1: spec wins on size), centre, floor at z=0
  3. clean: merge-by-distance, delete loose bits, dissolve degenerates, fill small holes
  4. make it manifold (voxel remesh) so QuadriFlow can run
  5. quad retopology (QuadriFlow); fallback: decimate + tris-to-quads
  6. X-axis symmetry (symmetrize, keep the side the caller picks)
  7. recalculate normals outward, smooth by angle
  8. UV unwrap for multi-view projection (smart project or seams-from-sharp), pack islands
  9. optional bake: normal map (+ base colour) from the raw mesh onto the clean one (Cycles, CPU)
 10. budget gate: LOD0 under 100k tris (rule R8); write report JSON, export GLB
 11. shape check: how far the clean surface sits from the input surface, both ways (always reported)

--keep-shape (how the ModelForge app uses it, tools/app_builds.mjs retopo): the input is a finished model, already
smoothed and gap-filled by the scan finishing step (engine/gen3d/scan_finish.py, rule 2026-12-08: keep the real shape,
invent nothing). So no X mirroring, only small holes are closed, colour and normal detail are baked over from the input,
an open side is allowed to stay open, and two more gates must pass: "shape_kept" (no part of the input lost or moved
more than --shape-tol of its size) and "nothing_invented" (no new surface further than that from the input, e.g. a cap
over an opening). A model that fails keeps its finished version; the clean copy is only ever offered beside it.

No network, no GPU, no live-asset writes: input and output are local files.

Run (Blender 4.2+ / bpy module):
  blender -b -P tools/pipeline/mf_postprocess.py -- --in raw.glb --out clean.glb --height 1.37
  python  tools/pipeline/mf_postprocess.py --in raw.glb --out clean.glb --target-faces 12000 --bake
"""
import argparse
import json
import math
import os
import sys
import time

import bpy  # must come first when bpy is the pip module
import bmesh
from mathutils import Vector

LOD0_TRI_LIMIT = 100_000  # locked rule R8


# ---------------------------------------------------------------- args
def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--in", dest="inp", required=True, help="raw mesh (.glb/.gltf/.obj/.ply/.fbx)")
    p.add_argument("--out", required=True, help="clean .glb")
    p.add_argument("--name", default=None, help="part name to keep in the GLB (default: input file stem)")
    p.add_argument("--report", default=None, help="report JSON path (default: <out>.report.json)")
    # size (R1): give ONE of these from the spec sheet; none = keep the mesh's own size
    p.add_argument("--height", type=float, help="spec height in metres (Blender Z)")
    p.add_argument("--length", type=float, help="spec length in metres (largest of X/Y)")
    # retopology
    p.add_argument("--target-faces", type=int, default=8000, help="QuadriFlow target quad count")
    p.add_argument("--voxel", type=float, default=0.0, help="voxel size m for manifold remesh (0 = auto 1/256 of size)")
    p.add_argument("--no-remesh", action="store_true", help="skip voxel + QuadriFlow (mesh already clean)")
    p.add_argument("--keep-sharp", action="store_true", help="QuadriFlow preserve sharp (hard-surface props)")
    # symmetry
    p.add_argument("--symmetry", choices=["none", "pos-x", "neg-x"], default="pos-x",
                   help="mirror across X=0 keeping this side (people/creatures: on; props: often none)")
    p.add_argument("--sym-tol", type=float, default=0.001, help="merge distance at the mirror seam, m")
    # UV
    p.add_argument("--uv", choices=["smart", "seams"], default="smart")
    p.add_argument("--uv-angle", type=float, default=66.0, help="smart project angle limit, degrees")
    p.add_argument("--uv-margin", type=float, default=0.004)
    # bake
    p.add_argument("--bake", action="store_true", help="bake normal (+colour if the raw has it) from raw mesh")
    p.add_argument("--bake-res", type=int, default=2048)
    p.add_argument("--bake-colour", action="store_true",
                   help="also bake base colour (characters only; vehicle paint stays material classes, rule R2)")
    p.add_argument("--smooth-angle", type=float, default=35.0)
    # keep the real shape (scan finishing rule): see the module notes
    p.add_argument("--keep-shape", action="store_true",
                   help="finished scan / image-to-3D model: no mirroring, small holes only, bake colour, shape gates")
    p.add_argument("--shape-tol", type=float, default=0.01,
                   help="largest allowed surface change (p99, both ways) as a share of the model size (default 1%%)")
    p.add_argument("--max-frac", type=float, default=0.05,
                   help="largest allowed single change (max, both ways) as a share of the size: a lost horn or tail fails")
    p.add_argument("--hole-frac", type=float, default=0.12,
                   help="with --keep-shape, close only holes whose rim is shorter than this share of the size")
    a = p.parse_args(argv)
    if a.keep_shape:
        a.symmetry = "none"
        a.bake = a.bake_colour = True
        if a.target_faces == 8000:
            a.target_faces = 20000  # finished models carry more detail than a raw part
    return a


# ---------------------------------------------------------------- helpers
def log(msg):
    print(f"[mf_postprocess] {msg}", flush=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_mesh(path):
    ext = os.path.splitext(path)[1].lower()
    before = set(bpy.data.objects)
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".ply":
        bpy.ops.wm.ply_import(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        raise SystemExit(f"unsupported input: {ext}")
    meshes = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
    if not meshes:
        raise SystemExit("no mesh objects in input")
    return meshes


def make_active(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def join_and_apply(meshes, name):
    # unparent (glTF imports often sit under empties with transforms), keep world transform
    for o in meshes:
        make_active(o)
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.name = obj.data.name = name
    # drop empties left over from the import
    for o in list(bpy.data.objects):
        if o.type == "EMPTY":
            bpy.data.objects.remove(o, do_unlink=True)
    return obj


def dims(obj):
    """Bounding-box size from the vertices (obj.dimensions can be stale right after a bmesh edit)."""
    vs = obj.data.vertices
    if not vs:
        return Vector((0, 0, 0))
    lo = Vector((min(v.co.x for v in vs), min(v.co.y for v in vs), min(v.co.z for v in vs)))
    hi = Vector((max(v.co.x for v in vs), max(v.co.y for v in vs), max(v.co.z for v in vs)))
    return hi - lo


def scale_to_spec(obj, height=None, length=None):
    d = dims(obj)
    factor = 1.0
    if height:
        factor = height / max(d.z, 1e-9)
    elif length:
        factor = length / max(d.x, d.y, 1e-9)
    obj.scale = (factor, factor, factor)
    make_active(obj)
    bpy.ops.object.transform_apply(scale=True)
    # centre on X/Y, floor at z=0, so X=0 is the symmetry plane
    me = obj.data
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    off = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
    for v in me.vertices:
        v.co -= off
    me.update()
    return factor


def clean(obj, merge=1e-5, hole_sides=0, island_frac=0.005, max_hole=None):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=merge)
    # loose verts/edges and tiny floating islands (< 0.5% of faces)
    loose_v = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
    bm.faces.ensure_lookup_table()
    islands, seen = [], set()
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, isl = [f], []
        seen.add(f.index)
        while stack:
            cur = stack.pop()
            isl.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in seen:
                        seen.add(nf.index)
                        stack.append(nf)
        islands.append(isl)
    total = len(bm.faces)
    small = [f for isl in islands if len(isl) < island_frac * total for f in isl]
    if small and len(islands) > 1:
        bmesh.ops.delete(bm, geom=small, context="FACES")
    # fill small holes (eyes/mouth openings of a rigged base are not here: this runs on raw recon parts)
    boundary = [e for e in bm.edges if e.is_boundary]
    filled = left_open = 0
    if boundary and max_hole is None:
        bmesh.ops.holes_fill(bm, edges=boundary, sides=hole_sides)  # 0 = close every hole
    elif boundary:  # keep-shape: only holes with a short rim; the open side a scan stood on stays open
        small, loops = [], boundary_loops(boundary)
        for loop in loops:
            rim = sum(e.calc_length() for e in loop)
            if rim < max_hole:
                small += loop
                filled += 1
            else:
                left_open += 1
        if small:
            bmesh.ops.holes_fill(bm, edges=small, sides=0)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return {"islands_removed": len([i for i in islands if len(i) < island_frac * total]) if len(islands) > 1 else 0,
            "holes_filled": filled, "openings_left": left_open}


def boundary_loops(edges):
    """Group boundary edges into connected rims (pinch vertices just join two rims into one, which is fine here)."""
    todo, loops = set(edges), []
    while todo:
        stack, loop = [todo.pop()], []
        while stack:
            e = stack.pop()
            loop.append(e)
            for v in e.verts:
                for ne in v.link_edges:
                    if ne in todo:
                        todo.discard(ne)
                        stack.append(ne)
        loops.append(loop)
    return loops


def surface_distance(src, dst, n=20000):
    """Distances (m) from up to n points of src's surface to the nearest point of dst's surface."""
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new()
    bm.from_mesh(dst.data)
    tree = BVHTree.FromBMesh(bm)
    vs = src.data.vertices
    step = max(1, len(vs) // n)
    d = []
    for i in range(0, len(vs), step):
        hit = tree.find_nearest(vs[i].co)
        if hit[0] is not None:
            d.append(hit[3])
    bm.free()
    d.sort()
    return d


def shape_check(before, after, tol_frac, max_frac):
    """Both ways: lost = input surface the clean one no longer covers; invented = clean surface the input never had."""
    size = max(dims(before))
    out = {"tol_mm": round(tol_frac * size * 1000, 2)}
    for tag, a, b in (("lost", before, after), ("invented", after, before)):
        d = surface_distance(a, b)
        pick = lambda q: d[min(len(d) - 1, int(q * len(d)))] if d else 0.0
        out[tag] = {"median_mm": round(pick(0.5) * 1000, 2), "p99_mm": round(pick(0.99) * 1000, 2),
                    "max_mm": round((d[-1] if d else 0.0) * 1000, 2)}
    out["max_mm_allowed"] = round(max_frac * size * 1000, 2)
    out["shape_kept"] = out["lost"]["p99_mm"] <= out["tol_mm"] and out["lost"]["max_mm"] <= out["max_mm_allowed"]
    out["nothing_invented"] = out["invented"]["p99_mm"] <= out["tol_mm"] and out["invented"]["max_mm"] <= out["max_mm_allowed"]
    return out


def voxel_remesh(obj, voxel):
    mod = obj.modifiers.new("mf_voxel", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = voxel
    mod.adaptivity = 0.0
    mod.use_smooth_shade = True
    make_active(obj)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # OpenVDB output carries near-duplicate vertices and stray voxel cubes; QuadriFlow's
    # manifold check rejects them (found in testing on bpy 4.5.3), so weld and drop specks.
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=voxel * 0.05)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=voxel * 0.05)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    clean(obj, merge=voxel * 0.05, island_frac=0.01)


def quad_retopo(obj, target_faces, keep_sharp, use_symmetry, allow_fallback=True):
    make_active(obj)
    # pre-decimate the dense voxel mesh to ~6x the target: faster, and QuadriFlow is steadier on it
    n_dense = len(obj.data.polygons)
    if n_dense > target_faces * 6:
        dec = obj.modifiers.new("mf_predecimate", "DECIMATE")
        dec.ratio = (target_faces * 6) / n_dense
        bpy.ops.object.modifier_apply(modifier=dec.name)
        normals_outward(obj)
    n_before = len(obj.data.polygons)
    try:
        bpy.ops.object.quadriflow_remesh(
            target_faces=target_faces,
            use_mesh_symmetry=use_symmetry,
            use_preserve_sharp=keep_sharp,
            use_preserve_boundary=True,
            preserve_attributes=False,
            smooth_normals=False,
            seed=0,
        )
    except RuntimeError as e:  # QuadriFlow refuses non-manifold or fails on thin parts
        log(f"QuadriFlow failed ({e}); falling back to decimate + tris_to_quads")
    if len(obj.data.polygons) == n_before:  # operator ran but did nothing, or failed
        if not allow_fallback:
            return "failed"
        ratio = min(1.0, (target_faces * 2) / max(1, n_before))
        mod = obj.modifiers.new("mf_decimate", "DECIMATE")
        mod.ratio = ratio
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.tris_convert_to_quads()
        bpy.ops.object.mode_set(mode="OBJECT")
        return "decimate+quads"
    return "quadriflow"


def symmetrize(obj, side, tol):
    make_active(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.symmetrize(direction="POSITIVE_X" if side == "pos-x" else "NEGATIVE_X", threshold=tol)
    bpy.ops.mesh.remove_doubles(threshold=tol)
    bpy.ops.object.mode_set(mode="OBJECT")


def symmetry_error(obj):
    """Mean distance (m) from each vertex's X-mirror to the nearest vertex. 0 = perfectly symmetric."""
    from mathutils.kdtree import KDTree
    vs = obj.data.vertices
    kd = KDTree(len(vs))
    for i, v in enumerate(vs):
        kd.insert(v.co, i)
    kd.balance()
    step = max(1, len(vs) // 5000)
    errs = [kd.find(Vector((-vs[i].co.x, vs[i].co.y, vs[i].co.z)))[2] for i in range(0, len(vs), step)]
    return sum(errs) / max(1, len(errs))


def normals_outward(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # closed mesh: signed volume must be positive with outward normals
    vol = bm.calc_volume(signed=True)
    if vol < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        vol = -vol
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return vol


def shade_smooth_by_angle(obj, angle_deg):
    make_active(obj)
    try:  # Blender 4.1+
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle_deg), keep_sharp_edges=True)
    except (AttributeError, RuntimeError):
        bpy.ops.object.shade_smooth()


def unwrap(obj, method, angle, margin):
    make_active(obj)
    me = obj.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    if method == "seams":
        bpy.ops.mesh.select_all(action="DESELECT")
        bpy.ops.mesh.edges_select_sharp(sharpness=math.radians(angle))
        bpy.ops.mesh.mark_seam(clear=False)
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=margin)
    else:
        bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin,
                                 area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")


class base_colour_as_emission:
    """Temporarily route each material's Base Color (texture, vertex colour or plain value) into an Emission output."""
    def __init__(self, obj):
        self.obj, self.undo = obj, []

    def __enter__(self):
        mats = [s.material for s in self.obj.material_slots if s.material]
        if not mats:  # vertex colours only: a temporary material that shows them
            m = bpy.data.materials.new("mf_tmp_vcol")
            m.use_nodes = True
            self.obj.data.materials.append(m)
            self.undo.append(("drop_mat", m))
            nt = m.node_tree
            if self.obj.data.color_attributes:
                attr = nt.nodes.new("ShaderNodeVertexColor")
                attr.layer_name = self.obj.data.color_attributes[0].name
                nt.links.new(attr.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
            mats = [m]
        for m in mats:
            if not m.use_nodes:
                continue
            nt = m.node_tree
            out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not out or not bsdf:
                continue
            old = [l.from_socket for l in out.inputs["Surface"].links]
            em = nt.nodes.new("ShaderNodeEmission")
            src = bsdf.inputs["Base Color"]
            if src.links:
                nt.links.new(src.links[0].from_socket, em.inputs["Color"])
            else:
                em.inputs["Color"].default_value = src.default_value
            nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
            self.undo.append(("restore", (nt, em, out, old)))
        return self

    def __exit__(self, *exc):
        for kind, x in reversed(self.undo):
            if kind == "drop_mat":
                self.obj.data.materials.pop()
                bpy.data.materials.remove(x)
            else:
                nt, em, out, old = x
                nt.nodes.remove(em)
                for sock in old:
                    nt.links.new(sock, out.inputs["Surface"])
        return False


def bake_from_raw(clean_obj, raw_obj, res, out_dir, stem, colour):
    """Selected-to-active bake raw -> clean. Returns {map_name: png_path}."""
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = 16
    bake = scn.render.bake
    bake.use_selected_to_active = True
    bake.use_cage = False
    size = max(dims(clean_obj))
    bake.cage_extrusion = 0.01 * size
    bake.max_ray_distance = 0.03 * size
    bake.margin = 8

    mat = bpy.data.materials.new(f"{stem}_mat")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    clean_obj.data.materials.clear()
    clean_obj.data.materials.append(mat)

    jobs = [("NORMAL", "normal", "Non-Color")]
    if colour:
        jobs.append(("DIFFUSE", "basecolor", "sRGB"))
    out = {}
    for bake_type, tag, cs in jobs:
        img = bpy.data.images.new(f"{stem}_{tag}", res, res, alpha=False, float_buffer=False)
        img.colorspace_settings.name = cs
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.nodes.active = tex
        bpy.ops.object.select_all(action="DESELECT")
        raw_obj.select_set(True)
        clean_obj.select_set(True)
        bpy.context.view_layer.objects.active = clean_obj
        if bake_type == "DIFFUSE":
            # a DIFFUSE colour-pass bake came out black from glTF-imported materials (bpy 4.5.3, 2026-12-17), so the
            # raw mesh's base colour is shown as emission for this bake and put back afterwards
            with base_colour_as_emission(raw_obj):
                bpy.ops.object.bake(type="EMIT")
        else:
            bpy.ops.object.bake(type=bake_type)
        path = os.path.join(out_dir, f"{stem}_{tag}.png")
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
        out[tag] = path
        # wire the baked map into the material so it travels in the GLB
        if tag == "normal":
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(tex.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return out


def mesh_stats(obj):
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    # an open rim is reported as boundary_edges (and gated as "watertight" outside keep-shape), not as non-manifold
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    bm.free()
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    quads = sum(1 for p in me.polygons if len(p.vertices) == 4)
    d = dims(obj)
    return {
        "vertices": len(me.vertices),
        "faces": len(me.polygons),
        "tris_after_triangulate": tris,
        "quad_ratio": round(quads / max(1, len(me.polygons)), 3),
        "non_manifold_edges": non_manifold,
        "boundary_edges": boundary,
        "size_m": [round(d.x, 4), round(d.y, 4), round(d.z, 4)],
    }


def export_glb(obj, path):
    make_active(obj)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_extras=True,
    )


# ---------------------------------------------------------------- main
def main():
    a = parse_args()
    t0 = time.time()
    stem = a.name or os.path.splitext(os.path.basename(a.inp))[0]
    out_dir = os.path.dirname(os.path.abspath(a.out))
    os.makedirs(out_dir, exist_ok=True)
    report = {"input": a.inp, "output": a.out, "part": stem, "steps": {}, "gates": {}}

    reset_scene()
    raw = join_and_apply(import_mesh(a.inp), f"{stem}__raw")
    report["mode"] = "keep-shape" if a.keep_shape else "default"
    report["steps"]["raw"] = mesh_stats(raw)
    # the input as it came, for the shape check (welded only: glTF splits vertices at UV seams)
    orig = raw.copy()
    orig.data = raw.data.copy()
    bpy.context.collection.objects.link(orig)
    bm = bmesh.new()
    bm.from_mesh(orig.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(orig.data)
    bm.free()
    # clean first so floating specks do not shift the size or the X=0 symmetry plane
    max_hole = a.hole_frac * max(dims(raw)) if a.keep_shape else None
    report["steps"]["clean"] = clean(raw, max_hole=max_hole)
    lo_before = Vector((min(v.co.x for v in raw.data.vertices), min(v.co.y for v in raw.data.vertices), min(v.co.z for v in raw.data.vertices)))
    hi_before = Vector((max(v.co.x for v in raw.data.vertices), max(v.co.y for v in raw.data.vertices), max(v.co.z for v in raw.data.vertices)))
    report["steps"]["scale_factor"] = factor = scale_to_spec(raw, a.height, a.length)
    # move the untouched copy exactly as the clean one was moved (scale, then centre on X/Y, floor at z=0)
    centre = Vector(((lo_before.x + hi_before.x) / 2, (lo_before.y + hi_before.y) / 2, lo_before.z)) * factor
    for v in orig.data.vertices:
        v.co = v.co * factor - centre
    orig.data.update()

    def fresh_copy():
        o = raw.copy()
        o.data = raw.data.copy()
        o.name = o.data.name = stem
        bpy.context.collection.objects.link(o)
        return o

    def retopo_once(base_voxel):
        """Remesh + retopology + mirror + spec size on a fresh copy of the cleaned input. Returns (obj, steps)."""
        obj, steps = fresh_copy(), {}
        if open_shell:
            # an open scan (the side it stood on): a voxel remesh would wrap it in a new closed skin, which is
            # inventing surface. QuadriFlow straight on the cleaned mesh, boundary kept; else decimate + quads.
            normals_outward(obj)
            steps["voxel_m"] = None
            steps["retopo"] = quad_retopo(obj, a.target_faces, a.keep_sharp, False, allow_fallback=True)
            steps["retopo_attempts"] = 1
        elif not a.no_remesh:
            # QuadriFlow's manifold check rejects some voxel sizes on noisy scans (seen in testing),
            # so retry a few sizes before falling back to decimate + tris-to-quads
            for attempt, jitter in enumerate((1.0, 0.8, 1.25, 1.6, 2.0)):
                voxel = base_voxel * jitter
                voxel_remesh(obj, voxel)
                normals_outward(obj)  # QuadriFlow needs consistent normals
                method = quad_retopo(obj, a.target_faces, a.keep_sharp, a.symmetry != "none", allow_fallback=False)
                if method == "quadriflow":
                    break
                bpy.data.objects.remove(obj, do_unlink=True)
                obj = fresh_copy()
            else:
                voxel = base_voxel
                voxel_remesh(obj, base_voxel)
                normals_outward(obj)
                method = quad_retopo(obj, a.target_faces, a.keep_sharp, False, allow_fallback=True)
            steps["voxel_m"] = round(voxel, 6)
            steps["retopo"] = method
            steps["retopo_attempts"] = attempt + 1
        if a.symmetry != "none":
            symmetrize(obj, a.symmetry, a.sym_tol)
            steps["symmetry_error_m"] = round(symmetry_error(obj), 6)
        # retopology shrinks or grows the shape slightly: restore the spec size (rule R1)
        if a.height or a.length:
            steps["rescale_after_retopo"] = round(scale_to_spec(obj, a.height, a.length), 5)
        steps["volume_m3"] = round(normals_outward(obj), 6)
        return obj, steps

    size = max(dims(raw))
    open_shell = a.keep_shape and report["steps"]["clean"]["openings_left"] > 0
    if open_shell:
        tries = [None]
    elif a.voxel or not a.keep_shape:
        tries = [a.voxel or size / 160.0]
    else:  # keep-shape: finer voxels so thin parts (horns, tails, straps) survive; QuadriFlow varies, so try a few
        tries = [size / d for d in (400.0, 550.0, 300.0, 700.0)]
    best = None
    report["shape_tries"] = []
    for base_voxel in tries:
        cand, steps = retopo_once(base_voxel)
        if not cand.data.polygons:  # the retopology left nothing: not a candidate
            report["shape_tries"].append({"voxel_m": steps.get("voxel_m"), "ok": False, "error": "empty mesh"})
            bpy.data.objects.remove(cand, do_unlink=True)
            continue
        shape = shape_check(orig, cand, a.shape_tol, a.max_frac)
        ok = shape["shape_kept"] and shape["nothing_invented"] and mesh_stats(cand)["non_manifold_edges"] == 0
        report["shape_tries"].append({"voxel_m": steps.get("voxel_m"), "lost_max_mm": shape["lost"]["max_mm"],
                                      "lost_p99_mm": shape["lost"]["p99_mm"], "ok": ok})
        score = (not ok, shape["lost"]["max_mm"] + shape["invented"]["max_mm"])
        if best is None or score < best[0]:
            if best:
                bpy.data.objects.remove(best[1], do_unlink=True)
            best = (score, cand, steps, shape)
        else:
            bpy.data.objects.remove(cand, do_unlink=True)
        if ok or not a.keep_shape:
            break
    if best is None:
        raise SystemExit("[mf_postprocess] FAIL: retopology produced no mesh on any try")
    _, obj, steps, shape = best
    obj.name = obj.data.name = stem
    report["steps"].update(steps)
    shade_smooth_by_angle(obj, a.smooth_angle)
    unwrap(obj, a.uv, a.uv_angle, a.uv_margin)

    if a.bake:
        report["steps"]["bake"] = bake_from_raw(obj, raw, a.bake_res, out_dir, stem, a.bake_colour)

    # keep component identity for the Workbench / closet (mf_* extras like the closet GLBs)
    obj["mf_part"] = stem
    obj["mf_source"] = os.path.basename(a.inp)
    obj["mf_stage"] = "postprocess_v1"

    stats = mesh_stats(obj)
    report["result"] = stats
    report["gates"] = {
        "lod0_under_100k_tris": stats["tris_after_triangulate"] < LOD0_TRI_LIMIT,
        "manifold": stats["non_manifold_edges"] == 0,
        "watertight": stats["boundary_edges"] == 0,
        "outward_normals": report["steps"]["volume_m3"] > 0,
    }
    report["pass"] = all(report["gates"].values())

    report["shape"] = shape
    if a.keep_shape:  # an open side may stay open; the shape gates stand in for "watertight"
        del report["gates"]["watertight"]
        report["gates"]["shape_kept"] = shape["shape_kept"]
        report["gates"]["nothing_invented"] = shape["nothing_invented"]
        report["pass"] = all(report["gates"].values())
    bpy.data.objects.remove(raw, do_unlink=True)
    bpy.data.objects.remove(orig, do_unlink=True)
    export_glb(obj, a.out)
    report["seconds"] = round(time.time() - t0, 1)
    rp = a.report or a.out + ".report.json"
    with open(rp, "w") as f:
        json.dump(report, f, indent=2)
    log(f"{'PASS' if report['pass'] else 'FAIL'} {stats['faces']} faces, "
        f"{stats['tris_after_triangulate']} tris, quads {stats['quad_ratio']:.0%} -> {a.out} ({report['seconds']} s)")
    if not report["pass"]:
        log(f"failed gates: {[k for k, v in report['gates'].items() if not v]}")
        sys.exit(2)


if __name__ == "__main__":
    main()
