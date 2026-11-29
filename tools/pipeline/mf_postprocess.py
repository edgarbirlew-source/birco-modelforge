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
    return p.parse_args(argv)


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


def clean(obj, merge=1e-5, hole_sides=0, island_frac=0.005):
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
    if boundary:
        bmesh.ops.holes_fill(bm, edges=boundary, sides=hole_sides)  # 0 = close every hole
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return {"islands_removed": len([i for i in islands if len(i) < island_frac * total]) if len(islands) > 1 else 0}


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
        kw = {"type": bake_type}
        if bake_type == "DIFFUSE":
            kw["pass_filter"] = {"COLOR"}
        bpy.ops.object.bake(**kw)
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
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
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
    report["steps"]["raw"] = mesh_stats(raw)
    # clean first so floating specks do not shift the size or the X=0 symmetry plane
    report["steps"]["clean"] = clean(raw)
    report["steps"]["scale_factor"] = scale_to_spec(raw, a.height, a.length)

    def fresh_copy():
        o = raw.copy()
        o.data = raw.data.copy()
        o.name = o.data.name = stem
        bpy.context.collection.objects.link(o)
        return o

    obj = fresh_copy()
    if not a.no_remesh:
        base_voxel = a.voxel or max(dims(obj)) / 160.0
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
            voxel_remesh(obj, base_voxel)
            normals_outward(obj)
            method = quad_retopo(obj, a.target_faces, a.keep_sharp, False, allow_fallback=True)
        report["steps"]["voxel_m"] = round(voxel, 6)
        report["steps"]["retopo"] = method
        report["steps"]["retopo_attempts"] = attempt + 1
    if a.symmetry != "none":
        symmetrize(obj, a.symmetry, a.sym_tol)
        report["steps"]["symmetry_error_m"] = round(symmetry_error(obj), 6)
    # retopology shrinks or grows the shape slightly: restore the spec size (rule R1)
    if a.height or a.length:
        report["steps"]["rescale_after_retopo"] = round(scale_to_spec(obj, a.height, a.length), 5)
    report["steps"]["volume_m3"] = round(normals_outward(obj), 6)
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

    bpy.data.objects.remove(raw, do_unlink=True)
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
