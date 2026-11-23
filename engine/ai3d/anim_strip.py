# usage: blender-python anim_strip.py -- src.glb outprefix action nframes view [res]
import bpy, sys, math, mathutils
argv=sys.argv[sys.argv.index("--")+1:]
src,outpre,action,nf,view=argv[0],argv[1],argv[2],int(argv[3]),argv[4]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc=bpy.context.scene
for o in list(sc.objects):
    if o.name.startswith("Icosphere"): bpy.data.objects.remove(o)
objs=[o for o in sc.objects if o.type=='MESH']
arm=[o for o in sc.objects if o.type=='ARMATURE'][0]
a=bpy.data.actions[action]
arm.animation_data_create(); arm.animation_data.action=a
try: arm.animation_data.action_slot=a.slots[0]
except Exception: pass
f0,f1=a.frame_range
sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.device='CPU'; sc.cycles.use_denoising=False
sc.render.resolution_x=320; sc.render.resolution_y=400
world=bpy.data.worlds.new("w"); sc.world=world; world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(0.9,0.9,0.92,1); world.node_tree.nodes["Background"].inputs[1].default_value=1.2
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun","SUN")); sc.collection.objects.link(sun); sun.data.energy=3; sun.rotation_euler=(math.radians(45),0,math.radians(40))
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'
# fixed framing from rest bbox
dg=bpy.context.evaluated_depsgraph_get()
sc.frame_set(int(f0))
mn=mathutils.Vector((1e9,)*3); mx=mathutils.Vector((-1e9,)*3)
for o in objs:
    e=o.evaluated_get(dg); me=e.to_mesh()
    for v in me.vertices:
        w=e.matrix_world@v.co; mn=mathutils.Vector(map(min,mn,w)); mx=mathutils.Vector(map(max,mx,w))
    e.to_mesh_clear()
h=mx.z-mn.z; c=mathutils.Vector((0,0,mn.z+h/2))
cam.data.ortho_scale=h*1.35
dirs={"side":(1,0),"front":(0,-1),"q34":(0.7,-0.7),"back":(0,1)}
x,y=dirs[view]; cam.location=(c.x+x*5,c.y+y*5,c.z); cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
# ground line
bpy.ops.mesh.primitive_plane_add(size=6,location=(0,0,mn.z))
for i in range(nf):
    f=f0+(f1-f0)*i/nf
    sc.frame_set(int(f), subframe=f-int(f))
    sc.render.filepath=f"{outpre}_{i:02d}.png"; bpy.ops.render.render(write_still=True)
print("RANGE",f0,f1,"H",h)
