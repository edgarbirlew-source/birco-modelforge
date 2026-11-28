# usage: python3 views.py in.glb out.jpg [panels|clay|paint] [W]
import bpy, sys, math, colorsys, os
from mathutils import Vector
A=sys.argv[1:]; IN,OUT=A[0],A[1]; MODE=A[2] if len(A)>2 else 'panels'; W=int(A[3]) if len(A)>3 else 640
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=IN)
import numpy as _np
if os.environ.get('FIT'):
    ms=[o for o in bpy.context.scene.objects if o.type=='MESH']
    P=_np.vstack([_np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) for o in ms]); c=(P.max(0)+P.min(0))/2; k=4.5/(P.max(0)-P.min(0)).max()
    root=bpy.data.objects.new('fitroot',None); bpy.context.scene.collection.objects.link(root)
    for o in bpy.context.scene.objects:
        if o.parent is None and o is not root: o.parent=root
    root.scale=(k,k,k); root.location=tuple(-c*k+_np.array([0,0,0.6]))
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=int(os.environ.get('SAMPLES','12')); sc.cycles.use_denoising=True
sc.view_settings.view_transform='Standard'
def flat(rgb, rough=0.35, metal=0.0):
    m=bpy.data.materials.new('x'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*rgb,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; return m
clay=flat((0.7,0.7,0.72),0.5)
def zebra_mat():
    m=bpy.data.materials.new('zebra'); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; Lk=nt.links
    for n in list(N): N.remove(n)
    tc=N.new('ShaderNodeTexCoord'); sx=N.new('ShaderNodeSeparateXYZ'); mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=18.0
    si=N.new('ShaderNodeMath'); si.operation='SINE'; gt=N.new('ShaderNodeMath'); gt.operation='GREATER_THAN'; gt.inputs[1].default_value=0.0
    em=N.new('ShaderNodeEmission'); out=N.new('ShaderNodeOutputMaterial')
    Lk.new(tc.outputs['Reflection'],sx.inputs[0]); Lk.new(sx.outputs['Z'],mu.inputs[0]); Lk.new(mu.outputs[0],si.inputs[0]); Lk.new(si.outputs[0],gt.inputs[0])
    Lk.new(gt.outputs[0],em.inputs['Color']); Lk.new(em.outputs[0],out.inputs[0]); return m
ZM=zebra_mat()
pal={}; i=0
for o in sc.objects:
    if o.type!='MESH': continue
    if MODE=='panels':
        if o.name.startswith('body_shell_'):
            h=(i*0.137)%1; i+=1; m=flat(colorsys.hsv_to_rgb(h,0.55,0.85))
        else: m=flat((0.08,0.08,0.09),0.5)
        o.data.materials.clear(); o.data.materials.append(m)
    elif MODE=='zebra':
        m=ZM if (o.name.startswith('body_shell') or o.name in ('hood_scoop','side_scoops','mirror_l','mirror_r')) else flat((0.35,0.1,0.1),0.6)
        o.data.materials.clear(); o.data.materials.append(m)
    elif MODE=='clay':
        o.data.materials.clear(); o.data.materials.append(clay)
sc.render.resolution_x=W; sc.render.resolution_y=int(W*0.6); sc.render.film_transparent=False
sc.world=bpy.data.worlds.new('w'); sc.world.use_nodes=True; sc.world.node_tree.nodes['Background'].inputs[0].default_value=(0.9,0.9,0.92,1); sc.world.node_tree.nodes['Background'].inputs[1].default_value=1.0
L=bpy.data.lights.new('sun','SUN'); L.energy=3.0; lo=bpy.data.objects.new('sun',L); sc.collection.objects.link(lo); lo.rotation_euler=(0.7,0.2,0.6)
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
cam.lens=85
views={'front34':(-4.6,6.4,2.0),'rear34':(-5.0,-6.0,2.2),'side':(-11.5,0,0.9),'top':(0.001,0,11.5),'front':(0,11,0.8),'rear':(0,-11,0.9)}
import os
from PIL import Image
tiles=[]
for k,p in views.items():
    co.location=p; d=Vector((0,0,0.6))-Vector(p); co.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    if k=='top': co.rotation_euler=(0,0,math.pi/2)
    f=f'/tmp/_v_{k}.png'; sc.render.filepath=f; bpy.ops.render.render(write_still=True); tiles.append(Image.open(f).convert('RGB'))
w,h=tiles[0].size; S=Image.new('RGB',(w*3,h*2),'white')
for j,t in enumerate(tiles): S.paste(t,((j%3)*w,(j//3)*h))
S.save(OUT,quality=90)
