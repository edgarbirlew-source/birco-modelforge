# Step B (Blender): Catmull-Clark the hand twice, triangulate, decimate to ~13k triangles, write PLY
import bpy, sys
src,dst,target=sys.argv[sys.argv.index('--')+1:][:3]; target=int(target)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=src,forward_axis='Y',up_axis='Z')
ob=bpy.context.selected_objects[0]; bpy.context.view_layer.objects.active=ob
m=ob.modifiers.new('ss','SUBSURF'); m.levels=2; m.render_levels=2; bpy.ops.object.modifier_apply(modifier='ss')
bpy.ops.object.modifier_add(type='TRIANGULATE'); bpy.ops.object.modifier_apply(modifier='Triangulate')
n=len(ob.data.polygons)
if n>target:
    d=ob.modifiers.new('dc','DECIMATE'); d.ratio=target/n; bpy.ops.object.modifier_apply(modifier='dc')
print('TRIS',len(ob.data.polygons))
bpy.ops.wm.ply_export(filepath=dst,forward_axis='Y',up_axis='Z',export_selected_objects=True,export_normals=False,export_uv=False,export_colors='NONE',export_triangulated_mesh=True)
