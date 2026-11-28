# visible poke-through gate: underbody/scalp painted magenta, render default outfit from 8 sides, count magenta pixels
import os; WORK=os.environ.get('MF_WORK','/tmp/mf_layers')  # private work folder (never committed)
import bpy,sys,math,numpy as np
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); show=a[1] if len(a)>1 else 'default'
act=a[2] if len(a)>2 else None
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
for m in bpy.data.materials:
    if m.name in ('body_skin','scalp'): m.diffuse_color=(1,0,1,1)
    else: m.diffuse_color=(0.5,0.5,0.5,1)
# (allowed areas recoloured grey below)
import json
J=json.load(open(os.path.join(WORK,'joints.json'))); import numpy as np
showl=show.split(',')
def seg(P,a,b):
    a=np.array(a);b=np.array(b);ab=b-a;L=np.linalg.norm(ab);t=np.clip((P-a)@ab/L**2,0,1);return t,np.linalg.norm(P-(a+np.outer(t,ab)),axis=1),L
allowed_mat=bpy.data.materials.new('allowed'); allowed_mat.diffuse_color=(0.5,0.5,0.5,1)
body=bpy.data.objects['body__base']; body.data.materials.append(allowed_mat); ai=len(body.data.materials)-1
mw=np.array(body.matrix_world)
for p in body.data.polygons:
    nm=body.data.materials[p.material_index].name
    if nm not in ('body_skin','scalp'): continue
    c=np.array(p.center)@mw[:3,:3].T+mw[:3,3]; ok=False
    if nm=='scalp': ok='hair__photo' not in showl and show!='default'
    if 'top__tshirt' in showl:
        for s in 'LR':
            t1,d1,L1=seg(c[None],J['upperarm.'+s][0],J['forearm.'+s][0]); t2,d2,L2=seg(c[None],J['forearm.'+s][0],J['hand.'+s][0])
            sarc=(L1+t2*L2) if d2[0]<d1[0] else t1*L1
            if min(d1[0],d2[0])<0.07 and sarc>0.47*L1: ok=True
    if show!='default' and 'top__photo' not in showl and c[2]>1.19 and np.hypot(c[0],c[1]-0.03)<0.08: ok=True
    if ok: p.material_index=ai
for o in bpy.data.objects:
    if o.type=='ARMATURE' and act:
        o.data.pose_position='POSE'; o.animation_data_create(); o.animation_data.action=bpy.data.actions[act]
    if o.type=='MESH':
        on = o.get('mf_default',True) if show=='default' else (o.name in show.split(',') or o.get('mf_layer') in ('body','hands'))
        o.hide_render=not on
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='FLAT'; sc.display.shading.color_type='MATERIAL'
sc.view_settings.view_transform='Standard'
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=1.7
sc.render.resolution_x=sc.render.resolution_y=500
tot=0; res=[]
frames=[1] if not act else list(range(1,int(bpy.data.actions[act].frame_range[1])+1,6))
for fr in frames:
  sc.frame_set(fr)
  for k in range(8):
    for el in (0,30):
        co=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co)
        t=math.radians(k*45); e=math.radians(el)
        co.location=(3*math.sin(t)*math.cos(e),-3*math.cos(t)*math.cos(e),0.78+3*math.sin(e)); co.rotation_euler=(math.radians(90)-e,0,t)
        sc.camera=co; sc.render.filepath=os.path.join(WORK,'_g.png'); bpy.ops.render.render(write_still=True)
        from PIL import Image
        im=np.asarray(Image.open(os.path.join(WORK,'_g.png')).convert('RGB')).astype(int)
        mg=((im[...,0]>200)&(im[...,1]<80)&(im[...,2]>200)).sum(); tot+=mg; res.append((fr,k*45,el,int(mg)))
        if mg>20: Image.open(os.path.join(WORK,'_g.png')).save(fos.path.join(WORK,'gate_{fr}_{k*45}_{el}.png'))
        bpy.data.objects.remove(co)
print('GATE magenta px total',tot,'worst',sorted(res,key=lambda r:-r[3])[:5])
