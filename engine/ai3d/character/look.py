# Look at a character from many sides, optionally posed at a clip time. Writes one contact sheet.
# usage: look.py -- src(.blend|.glb) out.jpg [action] [t_frac,...] [views=front,q34,side,back,bq,below] [res=300]
import bpy, sys, math, mathutils
from mathutils import Vector as V
argv=sys.argv[sys.argv.index("--")+1:]
src,out=argv[0],argv[1]; action=argv[2] if len(argv)>2 and argv[2] else None
ts=[float(x) for x in argv[3].split(",")] if len(argv)>3 and argv[3] else [0.0]
views=(argv[4] if len(argv)>4 and argv[4] else "front,q34,side,back,bq,below").split(",")
R=int(argv[5]) if len(argv)>5 else 300
if src.endswith(".blend"): bpy.ops.wm.open_mainfile(filepath=src)
else: bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
sc=bpy.context.scene
for o in list(sc.objects):
    if o.type in('CAMERA','LIGHT') or o.name.startswith("Icosphere"): bpy.data.objects.remove(o)
arm=[o for o in sc.objects if o.type=='ARMATURE'][0]; objs=[o for o in sc.objects if o.type=='MESH']
f0,f1=0,0
if action:
    a=bpy.data.actions[action]; arm.animation_data_create(); arm.animation_data.action=a
    try: arm.animation_data.action_slot=a.slots[0]
    except Exception: pass
    f0,f1=a.frame_range
sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.device='CPU'; sc.cycles.use_denoising=False
sc.render.resolution_x=R; sc.render.resolution_y=int(R*1.25)
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True
w.node_tree.nodes["Background"].inputs[0].default_value=(0.9,0.9,0.92,1); w.node_tree.nodes["Background"].inputs[1].default_value=1.0
for rot,e in (((45,0,35),3.0),((-60,0,200),1.2)):
    s=bpy.data.objects.new("sun",bpy.data.lights.new("sun","SUN")); sc.collection.objects.link(s); s.data.energy=e; s.rotation_euler=[math.radians(x) for x in rot]
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'
H=1.37; c=V((0,0.12,H*0.5)); cam.data.ortho_scale=H*1.45
D={"front":(0,-1,0),"q34":(0.7,-0.7,0.15),"side":(1,0,0),"lside":(-1,0,0),"back":(0,1,0),"bq":(0.6,0.7,-0.25),"below":(0.15,0.25,-1),"top":(0,0.1,1)}
import os; tmp=[]
for ti,t in enumerate(ts):
    if action: f=f0+(f1-f0)*t; sc.frame_set(int(f),subframe=f-int(f))
    for v in views:
        d=V(D[v]).normalized(); cam.location=c+d*5
        up='Y'
        cam.rotation_euler=(c-cam.location).to_track_quat('-Z',up).to_euler()
        p=f"/tmp/look_{ti}_{v}.png"; sc.render.filepath=p; bpy.ops.render.render(write_still=True); tmp.append((ti,v,p))
from PIL import Image, ImageDraw
W,Hh=R,int(R*1.25); sheet=Image.new("RGB",(W*len(views),Hh*len(ts)),"white")
for ti,v,p in tmp:
    im=Image.open(p).convert("RGB"); sheet.paste(im,(views.index(v)*W,ti*Hh)); ImageDraw.Draw(sheet).text((views.index(v)*W+4,ti*Hh+4),f"{v} {ts[ti]:.2f}",fill=(0,0,0))
sheet.save(out,quality=88); print("SHEET",out)
