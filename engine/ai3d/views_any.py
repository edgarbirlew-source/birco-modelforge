# Quick Cycles renders of any .glb/.blend from 6 directions, framed to its bounding box. usage: views_any.py -- src outpre [res]
import bpy, sys, math, mathutils
argv=sys.argv[sys.argv.index("--")+1:]
src,outpre=argv[0],argv[1]; R=int(argv[2]) if len(argv)>2 else 400
if src.endswith(".blend"): bpy.ops.wm.open_mainfile(filepath=src)
else: bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
sc=bpy.context.scene
for o in list(sc.objects):
    if o.type in('CAMERA','LIGHT'): bpy.data.objects.remove(o)
mn=mathutils.Vector((1e9,)*3); mx=-mn
for o in sc.objects:
    if o.type!='MESH': continue
    for c in o.bound_box:
        w=o.matrix_world@mathutils.Vector(c); mn=mathutils.Vector(map(min,mn,w)); mx=mathutils.Vector(map(max,mx,w))
c=(mn+mx)/2; ext=max(mx-mn)
sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.device='CPU'; sc.cycles.use_denoising=False
sc.render.resolution_x=R; sc.render.resolution_y=R
world=bpy.data.worlds.new("w"); sc.world=world; world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(0.85,0.86,0.9,1); world.node_tree.nodes["Background"].inputs[1].default_value=1.2
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun","SUN")); sc.collection.objects.link(sun); sun.data.energy=3; sun.rotation_euler=(math.radians(40),0,math.radians(30))
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=ext*1.1
dirs={"px":(1,0,0),"nx":(-1,0,0),"py":(0,1,0),"ny":(0,-1,0),"pz":(0,0,1),"q":(0.6,-0.6,0.5)}
sel=argv[3].split(",") if len(argv)>3 else list(dirs)
for k in sel:
    d=mathutils.Vector(dirs[k]).normalized(); cam.location=c+d*ext*3
    up='Y' if k!='pz' else 'Y'
    cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Z' if k!='pz' else 'Y').to_euler()
    sc.render.filepath=f"{outpre}_{k}.png"; bpy.ops.render.render(write_still=True)
print("BBOX",[round(x,3) for x in mn],[round(x,3) for x in mx])
