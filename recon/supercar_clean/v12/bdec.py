import sys, bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.ply_import(filepath=sys.argv[1]); o = bpy.context.selected_objects[0]; bpy.context.view_layer.objects.active = o
m = o.modifiers.new('d', 'DECIMATE'); m.ratio = int(sys.argv[3]) / len(o.data.polygons); bpy.ops.object.modifier_apply(modifier='d')
print('faces', len(o.data.polygons)); bpy.ops.wm.ply_export(filepath=sys.argv[2], export_normals=False, export_uv=False, export_colors='NONE', ascii_format=False)
