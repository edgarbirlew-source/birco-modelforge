"""usage: python render.py model.glb out.jpg [mode=mat|clay] [fixmetal=1] [views=...]
Renders a labelled sheet of an animal GLB (glTF Y up, length along X). Eevee, soft 3-point light like a viewer."""
import bpy, sys, math, mathutils, numpy as np, os
glb, out = sys.argv[1], sys.argv[2]; mode = sys.argv[3] if len(sys.argv)>3 else 'mat'; fix = sys.argv[4]=='1' if len(sys.argv)>4 else True
views = sys.argv[5].split(',') if len(sys.argv)>5 else ['left','right','front','rear','top','bottom','q_front','q_rear']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
scn = bpy.context.scene; objs=[o for o in scn.objects if o.type=='MESH']
for o in objs:
    for p in o.data.polygons: p.use_smooth=True
    for m in o.data.materials:
        if m and fix and m.use_nodes:
            b=m.node_tree.nodes.get('Principled BSDF')
            if b: b.inputs['Metallic'].default_value=0
if mode=='clay':
    clay=bpy.data.materials.new('clay'); clay.use_nodes=True; b=clay.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.62,.6,.57,1); b.inputs['Roughness'].default_value=.6
    for o in objs: o.data.materials.clear(); o.data.materials.append(clay)
V=np.array([o.matrix_world@v.co for o in objs for v in list(o.data.vertices)[::7]]); lo,hi=V.min(0),V.max(0); ctr=(lo+hi)/2; L=float((hi-lo).max())
print('blender bounds',lo,hi)
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); scn.collection.objects.link(cam); scn.camera=cam; cd.type='ORTHO'
w=bpy.data.worlds.new('w'); scn.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs['Color'].default_value=(.35,.37,.4,1); w.node_tree.nodes['Background'].inputs['Strength'].default_value=1.0
for rot,e in (((0.8,0.2,0.7),3.0),((1.3,0,-2.3),1.2),((-0.6,0,3.0),0.6)):
    ld=bpy.data.lights.new('s','SUN'); ld.energy=e; lo_=bpy.data.objects.new('s',ld); scn.collection.objects.link(lo_); lo_.rotation_euler=rot
scn.render.engine='CYCLES'; scn.cycles.device='CPU'; scn.cycles.samples=12; scn.cycles.use_denoising=True; scn.cycles.max_bounces=2
scn.render.resolution_x,scn.render.resolution_y=640,520
# Blender coords after import: x=glTF x, y=-glTF z, z=glTF y
D={'left':((0,-1,0.02),1.0),'right':((0,1,0.02),1.0),'front':((1,0,0.02),.75),'rear':((-1,0,0.02),.75),'top':((0,0,1),1.0),'bottom':((0,0,-1),1.0),
   'q_front':((.8,-.8,.35),.95),'q_rear':((-.8,-.8,.45),.95),'q_top_rear':((-.6,-.3,.9),.95)}
import tempfile; tmp=tempfile.mkdtemp(); files=[]
for v in views:
    if ':' in v:  # closeup name:x,y,z:dx,dy,dz:scale  (point in fractions of bbox)
        n,p,d,s=v.split(':'); p=[float(t) for t in p.split('/')]; d=[float(t) for t in d.split('/')]
        c=mathutils.Vector([lo[i]+(hi[i]-lo[i])*p[i] for i in range(3)]); sc=float(s)
    else: n=v; d,sc=D[v]; c=mathutils.Vector(ctr)
    dd=mathutils.Vector(d).normalized(); cam.location=c+dd*L*2
    cam.rotation_euler=(0,0,0) if abs(dd.z)>0.99 else (-dd).to_track_quat('-Z','Y').to_euler()
    if dd.z<-0.99: cam.rotation_euler=(math.pi,0,0)
    cd.ortho_scale=L*sc; cd.clip_end=L*6
    f=os.path.join(tmp,n+'.png'); scn.render.filepath=f; bpy.ops.render.render(write_still=True); files.append((n,f))
from PIL import Image, ImageDraw
ims=[(n,Image.open(f).convert('RGB')) for n,f in files]; cols=4 if len(ims)>4 else len(ims); rows=(len(ims)+cols-1)//cols
S=Image.new('RGB',(cols*640,rows*520),(40,40,40)); d=ImageDraw.Draw(S)
for i,(n,im) in enumerate(ims):
    S.paste(im,((i%cols)*640,(i//cols)*520)); d.text(((i%cols)*640+8,(i//cols)*520+6),n,fill=(255,255,255))
S.save(out,quality=88)
