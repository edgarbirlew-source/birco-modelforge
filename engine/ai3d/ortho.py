# ortho renders of a .blend or .glb with known mapping; writes PNG + mapping json
import bpy, sys, math, json, mathutils
argv=sys.argv[sys.argv.index("--")+1:]
src,outpre=argv[0],argv[1]
views=argv[2].split(",") if len(argv)>2 else ["front","side"]
if src.endswith(".blend"): bpy.ops.wm.open_mainfile(filepath=src)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
sc=bpy.context.scene
for o in list(sc.objects):
    if o.type in('CAMERA','LIGHT'): bpy.data.objects.remove(o)
sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.device='CPU'; sc.cycles.use_denoising=False
world=bpy.data.worlds.new("w"); sc.world=world; world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(1,1,1,1); world.node_tree.nodes["Background"].inputs[1].default_value=1.3
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; S=1.6; cam.data.ortho_scale=S
R=800; sc.render.resolution_x=R; sc.render.resolution_y=R
cz=0.70
d={"front":((0,-5,cz),(math.radians(90),0,0)),"side":((5,0,cz),(math.radians(90),0,math.radians(90))),"back":((0,5,cz),(math.radians(90),0,math.radians(180))),"top":((0,0,5),(0,0,0))}
for v in views:
    cam.location,cam.rotation_euler=d[v]
    sc.render.filepath=f"{outpre}_{v}.png"; bpy.ops.render.render(write_still=True)
json.dump({"S":S,"R":R,"cz":cz},open(outpre+"_map.json","w"))
