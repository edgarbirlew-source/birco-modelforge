# Bake a new rest shape for the tail: rotate tail bones (armature-space, about their heads), apply to mesh, apply as rest pose.
# usage: fix_tail.py -- in.blend out.blend "t1z,t1x,t2z,t2x,t3z,t3x"   (degrees, global Z/X rotations per bone, chained)
import bpy, sys, math
from mathutils import Quaternion as Q
argv=sys.argv[sys.argv.index("--")+1:]
src,out=argv[0],argv[1]; a=[float(x) for x in argv[2].split(",")]
bpy.ops.wm.open_mainfile(filepath=src)
arm=bpy.data.objects["recon_rig"]; ob=bpy.data.objects["geometry_0"]
B=arm.data.bones; REST={b.name:b.matrix_local.to_quaternion() for b in B}
rz=lambda d:Q((0,0,1),math.radians(d)); rx=lambda d:Q((1,0,0),math.radians(d))
G={'hips':Q()}
G['tail1']=rz(a[0])@rx(a[1]); G['tail2']=rz(a[2])@rx(a[3])@G['tail1']; G['tail3']=rz(a[4])@rx(a[5])@G['tail2']
for pb in arm.pose.bones: pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=Q()
for n,p in (('tail1','hips'),('tail2','tail1'),('tail3','tail2')):
    arm.pose.bones[n].rotation_quaternion=REST[n].inverted()@G[p].inverted()@G[n]@REST[n]
bpy.context.view_layer.update()
bpy.context.view_layer.objects.active=ob
for o in bpy.context.selected_objects: o.select_set(False)
ob.select_set(True)
mname=[m.name for m in ob.modifiers if m.type=='ARMATURE'][0]
bpy.ops.object.modifier_apply(modifier=mname)
bpy.context.view_layer.objects.active=arm; arm.select_set(True); ob.select_set(False)
bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode='OBJECT')
am=ob.modifiers.new("Armature",'ARMATURE'); am.object=arm
for b in B:
    if b.name.startswith('tail'): print("BONE",b.name,tuple(round(x,3) for x in b.head_local),tuple(round(x,3) for x in b.tail_local))
bpy.ops.wm.save_as_mainfile(filepath=out)
