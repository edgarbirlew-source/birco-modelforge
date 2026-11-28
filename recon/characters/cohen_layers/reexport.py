import bpy,sys
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=A[0])
ARM=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
ARM.data.pose_position='POSE'
if ARM.animation_data: ARM.animation_data.action=None
for pb in ARM.pose.bones: pb.location=(0,0,0); pb.rotation_quaternion=(1,0,0,0); pb.scale=(1,1,1)
bpy.ops.wm.save_as_mainfile(filepath=A[0])
bpy.ops.export_scene.gltf(filepath=A[1],export_format='GLB',export_extras=True,export_animation_mode='ACTIONS',export_image_format='AUTO',export_apply=False)
