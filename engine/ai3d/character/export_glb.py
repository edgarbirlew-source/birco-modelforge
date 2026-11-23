import bpy, sys
argv=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=argv[0])
arm=bpy.data.objects["recon_rig"]
if arm.animation_data: arm.animation_data.action=None
bpy.ops.object.select_all(action='DESELECT')
for n in ("recon_rig","geometry_0"): bpy.data.objects[n].select_set(True)
bpy.ops.export_scene.gltf(filepath=argv[1],export_format='GLB',use_selection=True,export_animation_mode='ACTIONS',
    export_force_sampling=True,export_skins=True,export_yup=True,export_apply=False,export_def_bones=False,
    export_image_format='AUTO',export_optimize_animation_size=False,export_reset_pose_bones=True)
