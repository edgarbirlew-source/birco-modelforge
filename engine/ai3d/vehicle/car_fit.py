# Image-to-3D car (Rodin GLB, one fused mesh) -> Cross Country Chaos game car GLB.
#  - turns the car so its nose points to glTF -Z (Blender +Y), scales to length L, puts the tyres on z=0
#  - cuts the four wheels out as separate nodes named wheel_* (the game spins and steers nodes named *wheel*)
#  - splits the body into game material classes by sampling the texture: blue paint -> paint_body (repaintable, clearcoat),
#    near-black -> satin_trim, everything else -> body_misc; one shared base-colour texture (the game keeps one texture per part)
#  - decimates the body to <= BODY_TRIS and each wheel to <= WHEEL_TRIS so the game keeps the texture (it bakes it away otherwise)
# usage: car_fit.py -- raw.glb out.glb L yFront yRear zAxle r [bodyTris=58000] [wheelTris=6500] [xin=0.24]
#   yFront/yRear/zAxle/r are wheel centres and radius in the RAW model's units (measure on a side render first)
import bpy, bmesh, os, subprocess, sys, math, colorsys
from mathutils import Vector as V, Matrix
a=sys.argv[sys.argv.index("--")+1:]
src,out=a[0],a[1]; L=float(a[2]); YF,YR,ZA,RW=map(float,a[3:7])
BODY_TRIS=int(a[7]) if len(a)>7 else 58000; WHEEL_TRIS=int(a[8]) if len(a)>8 else 6500; XIN=float(a[9]) if len(a)>9 else 0.24
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes=[o for o in bpy.data.objects if o.type=='MESH']
for o in bpy.context.selected_objects: o.select_set(False)
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active=meshes[0]
if len(meshes)>1: bpy.ops.object.join()
ob=bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
for o in list(bpy.data.objects):
    if o!=ob: bpy.data.objects.remove(o)
me=ob.data
# texture for sampling
img=None
for m in me.materials:
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image and 'diffuse' in n.image.name.lower(): img=n.image
if img is None:
    for m in me.materials:
        for n in m.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image: img=n.image; break
W,H=img.size; px=list(img.pixels)  # linear floats RGBA
def sample(u,v):
    x=min(W-1,max(0,int((u%1)*W))); y=min(H-1,max(0,int((v%1)*H))); i=(y*W+x)*4
    return [max(0,min(1,c))**(1/2.2) for c in px[i:i+3]]
# --- classify faces
bm=bmesh.new(); bm.from_mesh(me); uvl=bm.loops.layers.uv.active
WHEELS={'wheel_front_l':(1,YF),'wheel_front_r':(-1,YF),'wheel_rear_l':(1,YR),'wheel_rear_r':(-1,YR)}
from collections import Counter
cls={}
for f in bm.faces:
    c=f.calc_center_median()
    tag=None
    if abs(c.x)>XIN:
        for name,(sx,yc) in WHEELS.items():
            if math.copysign(1,c.x)==sx and math.hypot(c.y-yc,c.z-ZA)<RW+0.006: tag=name; break
    if tag is None:
        uv=sum((l[uvl].uv for l in f.loops),V((0,0)))/len(f.loops)
        r,g,b=sample(uv.x,uv.y); h,s,vv=colorsys.rgb_to_hsv(r,g,b)
        tag='light_tail' if ((h<0.035 or h>0.96) and s>0.55 and vv>0.35) else 'paint_body' if ((0.48<h<0.76 and s>0.18 and vv>0.12) or (b>max(r,g)+0.07 and vv>0.12)) else ('satin_trim' if vv<0.20 else 'body_misc')
    cls[f.index]=tag
# majority filter: remove speckle between paint / misc / trim on the body (2 passes)
for _ in range(2):
    new={}
    for f in bm.faces:
        t=cls[f.index]
        if t.startswith('wheel') or t=='light_tail': continue
        cnt=Counter(cls[n.index] for e in f.edges for n in e.link_faces if n.index!=f.index and not cls[n.index].startswith('wheel'))
        if cnt:
            top,k=cnt.most_common(1)[0]
            if top!=t and k>=3: new[f.index]=top
    cls.update(new)
from collections import Counter
print("FACES",Counter(cls.values()))
# materials: one shared image, factors only (game reads baseColorTexture + metallic/roughness factors)
def mat(name,metal,rough):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF']
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=img; nt.links.new(t.outputs['Color'],bs.inputs['Base Color'])
    bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough; return m
MATS={'paint_body':mat('paint_body',0.6,0.25),'satin_trim':mat('satin_trim',0.0,0.6),'body_misc':mat('body_misc',0.1,0.45),'satin_wheel':mat('satin_wheel',0.2,0.55),'light_tail':mat('light_tail',0.0,0.3)}
me.materials.clear()
order=['paint_body','satin_trim','body_misc','satin_wheel','light_tail']
for k in order: me.materials.append(MATS[k])
for f in bm.faces:
    t=cls[f.index]; f.material_index=order.index('satin_wheel' if t.startswith('wheel') else t)
bm.to_mesh(me); bm.free()
# --- split wheels into their own objects
def split(name):
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for p in ob.data.polygons: p.select=(cls.get(p.index)==name)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
    new=[o for o in bpy.context.selected_objects if o!=ob][0]; new.name=name; new.data.name=name
    new.select_set(False); return new
# polygon indices shift after each separate, so classify again from material/geometry each time
wheels=[]
for name,(sx,yc) in WHEELS.items():
    for p in ob.data.polygons:
        c=p.center; cls[p.index]= name if (abs(c.x)>XIN and math.copysign(1,c.x)==sx and math.hypot(c.y-yc,c.z-ZA)<RW+0.006) else None
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active=ob
    wheels.append(split(name))
ob.name='body'; ob.data.name='body'
# --- decimate
def dec(o,target):
    n=sum(len(p.vertices)-2 for p in o.data.polygons)
    if n<=target: return n
    m=o.modifiers.new('d','DECIMATE'); m.ratio=target/n*0.98; m.use_collapse_triangulate=True
    bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='d')
    return sum(len(p.vertices)-2 for p in o.data.polygons)
print("BODY_TRIS",dec(ob,BODY_TRIS))
for w in wheels: print("WHEEL",w.name,dec(w,WHEEL_TRIS))
# --- orient + scale: nose (-Y raw) -> +Y Blender (= glTF -Z), length L, tyres on z=0, centred
objs=[ob]+wheels
mn=V((1e9,)*3); mx=-mn
for o in objs:
    for v in o.data.vertices: mn=V(map(min,mn,v.co)); mx=V(map(max,mx,v.co))
s=L/(mx.y-mn.y); c=V(((mn.x+mx.x)/2,(mn.y+mx.y)/2,mn.z))
T=Matrix.Rotation(math.pi,4,'Z')@Matrix.Scale(s,4)@Matrix.Translation(-c)
for o in objs: o.data.transform(T); o.data.update()
# wheel objects: origin at wheel centre (nice for any viewer; the game recentres anyway)
for w in wheels:
    cen=sum((v.co for v in w.data.vertices),V())/len(w.data.vertices)
    w.data.transform(Matrix.Translation(-cen)); w.location=cen
for o in objs:
    for p in o.data.polygons: p.use_smooth=True
mn=V((1e9,)*3); mx=-mn
for o in objs:
    for v in o.data.vertices:
        g=o.matrix_world@v.co; mn=V(map(min,mn,g)); mx=V(map(max,mx,g))
print("SIZE L %.3f W %.3f H %.3f"%(mx.y-mn.y,mx.x-mn.x,mx.z-mn.z))
for w in wheels: print("WPOS",w.name,tuple(round(x,3) for x in w.location),"r",round(max(v.co.z for v in w.data.vertices),3))
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_image_format='JPEG',export_jpeg_quality=88,export_animations=False,export_skins=False,export_morph=False,export_normals=False,export_tangents=False,export_draco_mesh_compression_enable=False)
# badges baked into the scan texture become a badge__decal layer the game export can remove
_root=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','..'))
subprocess.run(['python3','-m','engine.vehicle.badges','--separate-baked',out,out],cwd=_root)
