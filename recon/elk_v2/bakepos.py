"""Blender: UV-unwrap the rebuilt body and bake each texel's object-space position (raw glTF coords) to an EXR."""
import bpy,sys,math
body_obj,out_exr,size=sys.argv[1],sys.argv[2],int(sys.argv[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=body_obj,forward_axis='Y',up_axis='Z')
b=bpy.context.selected_objects[0]; bpy.context.view_layer.objects.active=b
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=0.0015,area_weight=0.0)
bpy.ops.uv.pack_islands(margin=0.0015)
bpy.ops.object.mode_set(mode='OBJECT')
img=bpy.data.images.new('pos',size,size,float_buffer=True); mat=bpy.data.materials.new('bk'); mat.use_nodes=True; nt=mat.node_tree
for n in list(nt.nodes):
    if n.type!='OUTPUT_MATERIAL': nt.nodes.remove(n)
geo=nt.nodes.new('ShaderNodeNewGeometry'); em=nt.nodes.new('ShaderNodeEmission'); out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]
nt.links.new(geo.outputs['Position'],em.inputs['Color']); nt.links.new(em.outputs['Emission'],out.inputs['Surface'])
tn=nt.nodes.new('ShaderNodeTexImage'); tn.image=img; nt.nodes.active=tn; b.data.materials.append(mat)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=1; sc.render.bake.margin=0; sc.cycles.filter_width=0.01
bpy.ops.object.bake(type='EMIT')
img.filepath_raw=out_exr; img.file_format='OPEN_EXR'; img.save()
bpy.ops.wm.obj_export(filepath=out_exr.replace('.exr','.obj'),export_selected_objects=False,forward_axis='Y',up_axis='Z',export_uv=True,export_normals=False,export_materials=False)
print('done')
