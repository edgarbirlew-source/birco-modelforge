# Cohen layered avatar: split v5 into layers, build complete body underneath, export base GLB
import os; WORK=os.environ.get('MF_WORK','/tmp/mf_layers')  # private work folder (never committed)
import bpy, bmesh, sys, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from skimage import measure
A=sys.argv[sys.argv.index('--')+1:]
SRC,CLS,OUT=A[0],A[1],A[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
ARM=bpy.data.objects['cohen_avatar_rig']; G=bpy.data.objects['geometry_0']
ARM.data.pose_position='REST'
for o in bpy.data.objects: o.animation_data_clear() if o.type=='MESH' else None
cls=np.load(CLS); assert len(cls)==len(G.data.polygons)
J=json.load(open(os.path.join(WORK,'joints.json')))
# --- reference copy for weights + BVH (world coords; G has identity-ish matrix under armature)
Mw=G.matrix_world.copy()
def bvh_of(obj):
    bm=bmesh.new(); bm.from_mesh(obj.data); bm.transform(obj.matrix_world); bm.faces.ensure_lookup_table()
    t=BVHTree.FromBMesh(bm); return t,bm
GB,Gbm=bvh_of(G)
REF=G.copy(); REF.data=G.data.copy(); REF.name='REF'; bpy.context.scene.collection.objects.link(REF)
# --- split
def split(name, keep):
    o=G.copy(); o.data=G.data.copy(); o.name=name; o.data.name=name
    bpy.context.scene.collection.objects.link(o)
    bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    dele=[f for f in bm.faces if cls[f.index] not in keep]
    bmesh.ops.delete(bm,geom=dele,context='FACES')
    bm.to_mesh(o.data); bm.free()
    # drop unused material slots
    used=sorted({p.material_index for p in o.data.polygons})
    return o
parts={'head':split('head',[0]),'legs':split('legs',[4]),'hair':split('hair',[1]),'top':split('top',[2]),
       'bottoms':split('bottoms',[3]),'socks':split('socks',[5]),'hands':split('hands',[6]),'shoes':split('shoes',[7])}
SKIN_SRGB=(182,131,112)
def lin(c): c=c/255; return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
skinmat=bpy.data.materials.new('body_skin'); skinmat.use_nodes=True
bsdf=skinmat.node_tree.nodes['Principled BSDF']; bsdf.inputs['Base Color'].default_value=[lin(c) for c in SKIN_SRGB]+[1]
bsdf.inputs['Roughness'].default_value=0.6; bsdf.inputs['Metallic'].default_value=0
scalpmat=bpy.data.materials.new('scalp'); scalpmat.use_nodes=True
b2=scalpmat.node_tree.nodes['Principled BSDF']; b2.inputs['Base Color'].default_value=[lin(c) for c in (96,70,58)]+[1]; b2.inputs['Roughness'].default_value=0.8; b2.inputs['Metallic'].default_value=0

# --- underbody SDF
def V3(a): return np.array(a,float)
comps=[]
def tube(p0,p1,rprof,margin,name,nt=24,nth=32,cap=True):
    p0,p1=V3(p0),V3(p1); ax=p1-p0; L=np.linalg.norm(ax); u=ax/L
    tmp=np.array([0,0,1.0]) if abs(u[2])<0.9 else np.array([1.0,0,0])
    e1=np.cross(u,tmp); e1/=np.linalg.norm(e1); e2=np.cross(u,e1)
    ts=np.linspace(0,1,nt); th=np.linspace(-np.pi,np.pi,nth,endpoint=False)
    R=np.zeros((nt,nth))
    for i,t in enumerate(ts):
        c=p0+ax*t; ra=rprof(t)
        for j,a in enumerate(th):
            d=e1*np.cos(a)+e2*np.sin(a)
            if callable(ra): r0=ra(a)
            else: r0=ra
            hit=GB.ray_cast(Vector(c),Vector(d),1.0)
            rr=(hit[3]-margin) if hit[0] is not None else r0
            R[i,j]=max(0.008,min(r0,rr))
    # smooth R in theta and t
    from scipy.ndimage import uniform_filter
    R=uniform_filter(np.pad(R,((1,1),(2,2)),mode='wrap'),size=(3,5))[1:-1,2:-2]
    comps.append(dict(p0=p0,u=u,L=L,e1=e1,e2=e2,R=R,name=name))
def ell(a,b):
    return lambda th: a*b/np.sqrt((b*np.cos(th))**2+(a*np.sin(th))**2)
# torso anatomical profile (half width a along x, half depth b along y) by height
TZ=[0.58,0.66,0.74,0.84,0.95,1.05,1.12,1.18,1.24]
TA=[0.125,0.135,0.130,0.112,0.118,0.125,0.122,0.095,0.058]
TB=[0.068,0.072,0.075,0.070,0.078,0.082,0.075,0.062,0.050]
z0,z1=0.58,1.24
def torso_prof(t):
    z=z0+(z1-z0)*t; a=np.interp(z,TZ,TA); b=np.interp(z,TZ,TB); return ell(a,b)
# torso: e1/e2 for vertical axis: u=z, tmp=x -> e1 = z x x = y ; so angle 0 -> +y. adapt ellipse: a along x = e2 direction
def torso_prof2(t):
    f=torso_prof(t); return lambda th: f(th+np.pi/2)
tube((0,0.02,z0),(0,0.03,z1),torso_prof2,0.008,'torso',nt=34)
tube((0,0.03,1.14),(0,0.025,1.33),lambda t:0.052,0.004,'neck',nt=12)
for s,S in ((1,'L'),(-1,'R')):
    sh=V3(J['upperarm.'+S][0]); el=V3(J['forearm.'+S][0]); wr=V3(J['hand.'+S][0])
    sh_in=sh+np.array([-s*0.045,0,-0.012])
    tube(sh_in,el,lambda t:np.interp(t,[0,0.3,1],[0.043,0.040,0.033]),0.008,'uparm'+S,nt=16)
    tube(el,wr+(wr-el)/np.linalg.norm(wr-el)*0.005,lambda t:np.interp(t,[0,0.5,1],[0.034,0.032,0.025]),0.006,'forearm'+S,nt=16)
    hp=V3(J['thigh.'+S][0]); kn=V3(J['shin.'+S][0]); an=V3(J['shin.'+S][1])
    tube(hp+np.array([0,0,0.02]),kn,lambda t:np.interp(t,[0,0.5,1],[0.072,0.060,0.047]),0.006,'thigh'+S,nt=20)
    tube(kn,an,lambda t:np.interp(t,[0,0.3,0.8,1],[0.048,0.050,0.032,0.027]),0.0035,'shin'+S,nt=20)
    toe=np.array([an[0]+0.022*s,an[1]-0.12,0.032])
    tube(np.array([an[0],an[1]+0.005,0.06]),toe,lambda t:np.interp(t,[0,1],[0.03,0.02]),0.007,'foot'+S,nt=12)
# voxel grid
h=0.004
lo=np.array([-0.52,-0.22,0.0]); hi=np.array([0.52,0.22,1.36])
nx,ny,nz=((hi-lo)/h).astype(int)+1
xs=lo[0]+h*np.arange(nx); ys=lo[1]+h*np.arange(ny); zs=lo[2]+h*np.arange(nz)
P=np.stack(np.meshgrid(xs,ys,zs,indexing='ij'),-1).reshape(-1,3)
def sdf_comp(c,P):
    d=P-c['p0']; t=d@c['u']; tn=np.clip(t/c['L'],0,1)
    perp=d-np.outer(t,c['u']); r=np.linalg.norm(perp,axis=1)
    th=np.arctan2(perp@c['e2'],perp@c['e1'])
    nt,nth=c['R'].shape
    fi=tn*(nt-1); i0=np.floor(fi).astype(int).clip(0,nt-2); ft=fi-i0
    fj=(th+np.pi)/(2*np.pi)*nth; j0=np.floor(fj).astype(int)%nth; j1=(j0+1)%nth; fq=fj-np.floor(fj)
    R=c['R']
    Rv=(R[i0,j0]*(1-ft)*(1-fq)+R[i0+1,j0]*ft*(1-fq)+R[i0,j1]*(1-ft)*fq+R[i0+1,j1]*ft*fq)
    # beyond ends: sphere-ish cap
    over=np.where(t<0,-t,np.where(t>c['L'],t-c['L'],0))
    return np.sqrt(np.maximum(r-Rv,0)**2+over**2)+np.minimum(r-Rv,0)*(over==0)
def smin(a,b,k):
    hh=np.clip(0.5+0.5*(b-a)/k,0,1); return b*(1-hh)+a*hh-k*hh*(1-hh)
S=np.full(len(P),1.0)
CH=2_000_000
for i in range(0,len(P),CH):
    p=P[i:i+CH]; s=np.full(len(p),1.0)
    for c in comps:
        bb=sdf_comp(c,p); k=0.012 if c['name'].startswith(('foot','shin','thigh')) else (0.04 if c['name'].startswith('uparm') else (0.02 if c['name'].startswith('forearm') else 0.025))
        s=smin(s,bb,k)
    S[i:i+CH]=s
S=S.reshape(nx,ny,nz)
verts,faces,_,_=measure.marching_cubes(S,0.0,spacing=(h,h,h))
verts+=lo
print('MC',len(verts),len(faces))
me=bpy.data.meshes.new('underbody'); me.from_pydata(verts.tolist(),[],faces[:,::-1].tolist())
UB=bpy.data.objects.new('underbody',me); bpy.context.scene.collection.objects.link(UB)
bpy.context.view_layer.objects.active=UB
for o in bpy.data.objects: o.select_set(o==UB)
m=UB.modifiers.new('sm','SMOOTH'); m.factor=0.6; m.iterations=6
m=UB.modifiers.new('dec','DECIMATE'); m.ratio=min(1.0,26000/len(faces))
bpy.ops.object.modifier_apply(modifier='sm'); bpy.ops.object.modifier_apply(modifier='dec')
bm=bmesh.new(); bm.from_mesh(UB.data); bmesh.ops.triangulate(bm,faces=bm.faces); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(UB.data); bm.free()
# --- poke-through fix: every underbody vertex must be inside the outer surface (G) by >= MIN
MIN=0.003
fixed=0
for it in range(5):
    me=UB.data; me.update(); bad=0
    for v in me.vertices:
        co=v.co.copy()
        if co.z<0.2: continue
        loc,nn,idx,dist=GB.find_nearest(co)
        if (co-loc).dot(nn)>-MIN:
            v.co=loc-nn*(MIN+0.002); bad+=1
    fixed+=bad; print('pass',it,'moved',bad)
    if bad==0: break
    m=UB.modifiers.new('sm','SMOOTH'); m.factor=0.25; m.iterations=1; bpy.ops.object.modifier_apply(modifier='sm')
UB.data.materials.append(skinmat)
for p in UB.data.polygons: p.use_smooth=True
# --- scalp: copy of hair pushed inward with falloff from hair border
SC=parts['hair'].copy(); SC.data=parts['hair'].data.copy(); SC.name='scalp'; bpy.context.scene.collection.objects.link(SC)
bm=bmesh.new(); bm.from_mesh(SC.data); bm.verts.ensure_lookup_table()
bnd=[v for v in bm.verts if v.is_boundary]
import scipy.spatial as ss
BP=np.array([list(v.co) for v in bnd]); kd=ss.cKDTree(BP)
VP=np.array([list(v.co) for v in bm.verts]); dist,_=kd.query(VP)
# inward direction: toward head centre (robust vs scan normals)
hc=np.array([0.0,0.005,1.355])
for v,dd in zip(bm.verts,dist):
    w=np.clip(dd/0.045,0,1); w=w*w*(3-2*w)
    dirv=Vector(hc-np.array(v.co)).normalized()
    v.co=v.co+dirv*(0.0008+0.019*w)
bm.to_mesh(SC.data); bm.free()
SC.data.materials.clear(); SC.data.materials.append(scalpmat)
m=SC.modifiers.new('dec','DECIMATE'); m.ratio=0.3
bpy.context.view_layer.objects.active=SC; bpy.ops.object.modifier_apply(modifier='dec')
# --- hair: push outward slightly so it never z-fights with scalp
bm=bmesh.new(); bm.from_mesh(parts['hair'].data); bm.verts.ensure_lookup_table()
VP=np.array([list(v.co) for v in bm.verts]); dist,_=kd.query(VP)
for v,dd in zip(bm.verts,dist):
    w=np.clip(dd/0.02,0,1); dirv=Vector(np.array(v.co)-hc).normalized(); v.co=v.co+dirv*(0.0007+0.0023*w)
bm.to_mesh(parts['hair'].data); bm.free()
# --- weights for new meshes from REF
def transfer(o):
    o.parent=ARM; o.matrix_parent_inverse=ARM.matrix_world.inverted()
    for vg in REF.vertex_groups: 
        if vg.name not in o.vertex_groups: o.vertex_groups.new(name=vg.name)
    bpy.context.view_layer.objects.active=o
    m=o.modifiers.new('dt','DATA_TRANSFER'); m.object=REF; m.use_vert_data=True; m.data_types_verts={'VGROUP_WEIGHTS'}
    m.vert_mapping='POLYINTERP_NEAREST'; m.layers_vgroup_select_src='ALL'; m.layers_vgroup_select_dst='NAME'
    bpy.ops.object.modifier_apply(modifier='dt')
    am=o.modifiers.new('Armature','ARMATURE'); am.object=ARM
# hand-surface weights should not leak onto forearm of underbody: transfer from REF minus hands
bm=bmesh.new(); bm.from_mesh(REF.data); bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[f for f in bm.faces if cls[f.index]==6],context='FACES'); bm.to_mesh(REF.data); bm.free()
UB.matrix_world=Mw.inverted()@UB.matrix_world if False else UB.matrix_world
for o in (UB,SC): transfer(o)

# --- visibility fixer: any underbody vertex that can be seen from outside (rest pose and sampled frames of moves) is pushed inward
def vis_fix(UB, outers, frames, depth=0.004, rounds=9):
    dirs=[]
    for el in (-30,0,30,60):
        for az in range(0,360,30):
            e=math.radians(el); a=math.radians(az); dirs.append(Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e))))
    rest_normals=None
    total=0
    for rnd in range(rounds):
        push=np.zeros(len(UB.data.vertices))
        for (act,fr) in frames:
            if act: ARM.data.pose_position='POSE'; ARM.animation_data_create(); ARM.animation_data.action=bpy.data.actions[act]; bpy.context.scene.frame_set(fr)
            else: ARM.data.pose_position='REST'
            bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
            bm=bmesh.new()
            for o in outers:
                ev=o.evaluated_get(dg); me=ev.to_mesh(); t=bmesh.new(); t.from_mesh(me); t.transform(o.matrix_world)
                if o is BODYSKIN:
                    t.faces.ensure_lookup_table(); bad=[f for f in t.faces if o.data.materials[f.material_index].name in ('body_skin','scalp')]
                    bmesh.ops.delete(t,geom=bad,context='FACES')
                tm=bpy.data.meshes.new('tt'); t.to_mesh(tm); bm.from_mesh(tm); ev.to_mesh_clear()
            B=BVHTree.FromBMesh(bm)
            ev=UB.evaluated_get(dg); me=ev.to_mesh(); mw=UB.matrix_world
            for i,v in enumerate(me.vertices):
                co=mw@v.co; n=(mw.to_3x3()@v.normal).normalized()
                for d in dirs:
                    if n.dot(d)<0.05: continue
                    if B.ray_cast(co+d*1e-4,d,3.0)[0] is None: push[i]+=1; break
            ev.to_mesh_clear(); bm.free()
        ARM.data.pose_position='REST'; bpy.context.view_layer.update()
        nv=int((push>0).sum()); total+=nv; print('visfix round',rnd,'visible verts',nv)
        if nv==0: break
        me=UB.data
        for i,v in enumerate(me.vertices):
            if push[i]>0: v.co=v.co-v.normal*depth*(1+rnd)
        me.update()
    return total

BODYSKIN=None
outers=[parts[k] for k in ('head','legs','hair','top','bottoms','socks','hands','shoes')]
for o in outers:
    o.parent=ARM if o.parent is None else o.parent
vf=vis_fix(UB,outers,[(None,0),('walk',7),('walk',13),('walk',19),('run',5),('sit',20)])
print('visfix total',vf)
# garments must sit at least GM outside the body: push garment vertices out where the body is closer (scan creases)
UBB,_=bvh_of(UB); GM=0.003; gp=0
for k in ('top','bottoms','socks','shoes'):
    o=parts[k]; mw=o.matrix_world; mi=mw.inverted()
    for v in o.data.vertices:
        co=mw@v.co; loc,nn,idx,d=UBB.find_nearest(co)
        if loc is None or d>0.03: continue
        s=(co-loc).dot(nn)
        if s<GM: v.co=mi@(loc+nn*GM); gp+=1
    o.data.update()
print('garment verts pushed out',gp)
# tuck: the photo shorts' waistband sits under every top, so pull it in snug to the body (hidden under the hoodie)
o=parts['bottoms']; mw=o.matrix_world; mi=mw.inverted(); tk=0
for v in o.data.vertices:
    co=mw@v.co
    w=np.clip((co.z-0.612)/0.04,0,1)
    if w<=0: continue
    loc,nn,idx,d=UBB.find_nearest(co)
    tgt=loc+nn*0.004
    if (co-loc).dot(nn)>0.004: v.co=mi@(co*(1-w)+tgt*w); tk+=1
o.data.update(); print('shorts waist tucked',tk)
_mw=UB.matrix_world; np.savez(OUT.replace('.glb','_ub.npz'),V=np.array([list(_mw@v.co) for v in UB.data.vertices]),F=np.array([list(p.vertices) for p in UB.data.polygons]))
# body = head + legs + scalp + underbody joined
bpy.ops.object.select_all(action='DESELECT')
for o in (parts['head'],parts['legs'],SC,UB): o.select_set(True)
bpy.context.view_layer.objects.active=parts['head']; bpy.ops.object.join(); BODY=parts['head']; BODY.name='body'; BODY.data.name='body'
bpy.ops.object.select_all(action='DESELECT')
for o in (parts['shoes'],parts['socks']): o.select_set(True)
bpy.context.view_layer.objects.active=parts['shoes']; bpy.ops.object.join()
bpy.data.objects.remove(REF); bpy.data.objects.remove(G)
LAYERS={'body':('body','Body and head'),'hands':('hands','Hands'),'hair':('hair',"Cohen's hair"),'top':('top','Grey hoodie'),'bottoms':('bottoms','Black shorts'),'shoes':('shoes','Black sneakers')}
for k,(lay,label) in LAYERS.items():
    o=bpy.data.objects[k]; o.name=lay+'__'+('base' if lay in ('body','hands') else 'photo'); o.data.name=o.name
    # remove unused material slots
    used=sorted({p.material_index for p in o.data.polygons}); 
    mats=[o.data.materials[i] for i in used]; remap={u:i for i,u in enumerate(used)}
    idx=[remap[p.material_index] for p in o.data.polygons]
    o.data.materials.clear(); [o.data.materials.append(m) for m in mats]
    for p,i in zip(o.data.polygons,idx): p.material_index=i
    o['mf_layer']=lay; o['mf_option']=o.name.split('__')[1]; o['mf_label']=label; o['mf_default']=True
    print(o.name,len(o.data.polygons),[m.name for m in o.data.materials])
ARM.data.pose_position='POSE'  # REST here would bake every clip as the rest pose
if ARM.animation_data: ARM.animation_data.action=None
for pb in ARM.pose.bones: pb.location=(0,0,0); pb.rotation_quaternion=(1,0,0,0); pb.scale=(1,1,1)
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb','.blend'))
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_extras=True,export_animation_mode='ACTIONS',export_image_format='AUTO',export_apply=False)
print('total tris',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'),'poke moved',fixed)
