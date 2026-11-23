# Replace the image-to-3D tail with a clean, round, ringed, tapering tail (one tail, Season 1 look), re-seat the tail bones on it.
# Why: Rodin fused the tail from several views into a wide flat sheet that splits into two lobes (reads as two tails).
# usage: rebuild_tail.py -- in.blend out.blend
import bpy, sys, bmesh, math, random
import numpy as np
from mathutils import Vector as V
argv=sys.argv[sys.argv.index("--")+1:]
src,out=argv[0],argv[1]
bpy.ops.wm.open_mainfile(filepath=src)
ob=bpy.data.objects["geometry_0"]; arm=bpy.data.objects["recon_rig"]
gi={g.index:g.name for g in ob.vertex_groups}
# ---- 1. cut the old tail off the body
def tw(v): return sum(g.weight for g in v.groups if gi[g.group].startswith('tail'))
TW=[tw(v) for v in ob.data.vertices]
bm=bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
# the old tail is several separate pieces (that is where the second lobe came from): drop every connected piece that is mostly tail
bm.faces.ensure_lookup_table(); seen=set(); kill=[]
for f in bm.faces:
    if f.index in seen: continue
    st=[f]; seen.add(f.index); comp=[]
    while st:
        g=st.pop(); comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    vs={v.index for g in comp for v in g.verts}
    if sum(TW[i] for i in vs)/len(vs)>0.5: kill+=comp; print("PIECE",len(comp))
bmesh.ops.delete(bm,geom=kill,context='FACES')
loose=[v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm,geom=loose,context='VERTS')
bm.to_mesh(ob.data); bm.free(); ob.data.update()
print("CUT faces",len(kill))
# any leftover tail weight on the body goes to hips
gidx={g.name:g.index for g in ob.vertex_groups}
for v in ob.data.vertices:
    s=0.0
    for g in v.groups:
        if gi[g.group].startswith('tail'): s+=g.weight; g.weight=0.0
    if s>0: ob.vertex_groups['hips'].add([v.index],s,'ADD')
# ---- 2. tail centre line (Blender coords: model faces -Y, back is +Y, z up). Hangs down and back like the sheet.
CP=[V((0.0,0.06,0.50)),V((0.0,0.17,0.43)),V((0.01,0.29,0.31)),V((0.03,0.39,0.19)),V((0.05,0.45,0.11))]
def cr(p0,p1,p2,p3,t):
    t2,t3=t*t,t*t*t
    return 0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3)
P=[CP[0]*2-CP[1]]+CP+[CP[-1]*2-CP[-2]]
pts=[]
for i in range(1,len(P)-2):
    for k in range(40): pts.append(cr(P[i-1],P[i],P[i+1],P[i+2],k/40))
pts.append(CP[-1])
L=[0.0]
for a,b in zip(pts,pts[1:]): L.append(L[-1]+(b-a).length)
TOT=L[-1]
def at(s):  # point and tangent at arc length s
    s=max(0,min(TOT,s))
    for i in range(len(L)-1):
        if L[i+1]>=s:
            f=(s-L[i])/max(L[i+1]-L[i],1e-9); return pts[i].lerp(pts[i+1],f),(pts[i+1]-pts[i]).normalized()
    return pts[-1],(pts[-1]-pts[-2]).normalized()
def radius(u):  # u: 0 base .. 1 tip; bushy middle, rounded tip
    r=0.048+0.062*math.sin(min(u/0.62,1.0)*math.pi/2)
    if u>0.8: r*=math.sqrt(max(0.0,1-((u-0.8)/0.2)**2))
    return r
NA,NR=56,28
# extend past the end so the tip cap is round
bm=bmesh.new(); uvl=bm.loops.layers.uv.new("UVMap")
rings=[]; prevN=None; random.seed(3)
noise=[[random.uniform(-1,1) for _ in range(NR)] for _ in range(NA+1)]
for i in range(NA+1):
    u=i/NA; c,t=at(u*TOT)
    n=prevN if prevN is not None else V((1,0,0))
    n=(n-t*n.dot(t)).normalized(); b=t.cross(n); prevN=n
    r=radius(u); ring=[]
    for j in range(NR):
        a=2*math.pi*j/NR
        fuzz=1+0.035*(noise[i][j]+noise[max(i-1,0)][j])*0.5 if 0.05<u<0.97 else 1
        ring.append(bm.verts.new(c+(n*math.cos(a)+b*math.sin(a))*r*fuzz))
    rings.append((ring,u))
tipc,tipt=at(TOT); tip=bm.verts.new(tipc+tipt*0.004)
basec,baset=at(0); base=bm.verts.new(basec-baset*0.01)
for i in range(NA):
    r0,u0=rings[i]; r1,u1=rings[i+1]
    for j in range(NR):
        jn=(j+1)%NR
        f=bm.faces.new((r0[j],r0[jn],r1[jn],r1[j]))
        uv=[(j/NR,u0),((j+1)/NR,u0),((j+1)/NR,u1),(j/NR,u1)]
        for lp,q in zip(f.loops,uv): lp[uvl].uv=(q[0],q[1])
lr,_=rings[-1]; fr,_=rings[0]
for j in range(NR):
    jn=(j+1)%NR
    f=bm.faces.new((lr[j],lr[jn],tip))
    for lp,q in zip(f.loops,[(j/NR,1.0),((j+1)/NR,1.0),((j+0.5)/NR,1.0)]): lp[uvl].uv=q
    f=bm.faces.new((fr[jn],fr[j],base))
    for lp,q in zip(f.loops,[((j+1)/NR,0.0),(j/NR,0.0),((j+0.5)/NR,0.0)]): lp[uvl].uv=q
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
me=bpy.data.meshes.new("tail"); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth=True
tob=bpy.data.objects.new("tail",me); bpy.context.scene.collection.objects.link(tob)
# ---- 3. ringed fur texture (sheet colours: beige-grey light rings, near-black brown dark rings, dark tip)
Wt,Ht=256,1024; rng=np.random.default_rng(7)
vv=(np.arange(Ht)+0.5)/Ht; uu=(np.arange(Wt)+0.5)/Wt
LIGHT=np.array([0.66,0.59,0.49]); DARK=np.array([0.17,0.14,0.12]); ROOT=np.array([0.38,0.33,0.29])
# ring pattern along the tail: base is grey-brown, then alternating; 5 dark bands, last one is the tip
bands=[(0.00,0.10,ROOT),(0.10,0.22,LIGHT),(0.22,0.33,DARK),(0.33,0.45,LIGHT),(0.45,0.56,DARK),(0.56,0.67,LIGHT),(0.67,0.77,DARK),(0.77,0.86,LIGHT),(0.86,1.01,DARK)]
col=np.zeros((Ht,3))
for k,v in enumerate(vv):
    for a,b,cc in bands:
        if a<=v<b:
            # soft band edges
            col[k]=cc; break
def gaussian_filter1d(a,sigma,axis=0,mode='nearest'):
    r=int(3*sigma)+1; x=np.arange(-r,r+1); k=np.exp(-0.5*(x/sigma)**2); k/=k.sum()
    a=np.moveaxis(np.asarray(a,float),axis,0)
    pad=np.pad(a,[(r,r)]+[(0,0)]*(a.ndim-1),mode='wrap' if mode=='wrap' else 'edge')
    o=sum(k[i]*pad[i:i+a.shape[0]] for i in range(2*r+1))
    return np.moveaxis(o,0,axis)
col=gaussian_filter1d(col,sigma=10,axis=0,mode='nearest')
img=np.repeat(col[:,None,:],Wt,axis=1)
# fur streaks: thin strands running along the tail with slight wobble, plus fine grain
streak=gaussian_filter1d(rng.normal(0,1,(Ht,Wt)),sigma=0.8,axis=1)
streak=gaussian_filter1d(streak,sigma=14,axis=0,mode='wrap')
streak/=np.abs(streak).max()+1e-6
grain=rng.normal(0,1,(Ht,Wt))*0.03
img=img*(1+0.22*streak[...,None]+grain[...,None])
img=np.clip(img,0,1)
# sRGB values above -> image stored as sRGB
rgba=np.ones((Ht,Wt,4)); rgba[...,:3]=img
im=bpy.data.images.new("tail_fur",Wt,Ht,alpha=False); im.colorspace_settings.name='sRGB'
im.pixels.foreach_set(rgba.astype(np.float32).ravel()); im.file_format='PNG'; im.pack()
mat=bpy.data.materials.new("tail_fur"); mat.use_nodes=True
nt=mat.node_tree; bsdf=nt.nodes["Principled BSDF"]; tex=nt.nodes.new("ShaderNodeTexImage"); tex.image=im
nt.links.new(tex.outputs["Color"],bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value=0.95; bsdf.inputs["Metallic"].default_value=0.0
me.materials.append(mat)
# ---- 4. re-seat the tail bones along the new tail
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
eb=arm.data.edit_bones
S=[0.0,0.30,0.62,1.0]
for k,n in enumerate(('tail1','tail2','tail3')):
    e=eb[n]; e.head=at(S[k]*TOT)[0]; e.tail=at(S[k+1]*TOT)[0]; e.roll=0
    e.align_roll(V((0,0,1)) if n!='tail1' else V((0,-1,0)))
bpy.ops.object.mode_set(mode='OBJECT')
# ---- 5. weights: smooth blend along the tail, base stuck to hips
for n in ('hips','tail1','tail2','tail3'):
    if n not in tob.vertex_groups: tob.vertex_groups.new(name=n)
mid=[(S[k]+S[k+1])/2 for k in range(3)]
for v in me.vertices:
    # arc parameter of nearest centre point
    best=min(range(len(pts)),key=lambda i:(pts[i]-v.co).length_squared); u=L[best]/TOT
    w={}
    if u<0.08: w['hips']=1-u/0.08
    ws=[math.exp(-((u-m)/0.16)**2) for m in mid]
    if u>mid[2]: ws=[0,0.0,1.0] if u>0.9 else ws
    s=sum(ws); rest=1-w.get('hips',0)
    for n,x in zip(('tail1','tail2','tail3'),ws): w[n]=rest*x/s
    for n,x in w.items():
        if x>0.005: tob.vertex_groups[n].add([v.index],x,'REPLACE')
# ---- 6. join into the character mesh (one skinned mesh, two materials)
bpy.ops.object.select_all(action='DESELECT')
tob.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active=ob
bpy.ops.object.join()
ob=bpy.data.objects["geometry_0"]
if not any(m.type=='ARMATURE' for m in ob.modifiers): am=ob.modifiers.new("Armature",'ARMATURE'); am.object=arm
for b in arm.data.bones:
    if b.name.startswith('tail'): print("BONE",b.name,[round(x,3) for x in b.head_local],[round(x,3) for x in b.tail_local])
print("TAIL len",round(TOT,3),"verts",len(ob.data.vertices),"mats",[m.name for m in ob.data.materials])
bpy.ops.wm.save_as_mainfile(filepath=out)
