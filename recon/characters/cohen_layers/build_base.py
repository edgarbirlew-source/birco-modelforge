import os; WORK=os.environ.get('MF_WORK','/tmp/mf_layers')  # private work folder (never committed)
# Cohen layered avatar: split v5 into layers, build complete body underneath, export base GLB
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

# --- smooth split lines (Edgar 2026-11-28: zig-zag hairline, hoodie strips on the neck): the hairline and the neck line
# are smooth curves around the head; triangles crossing them are cut exactly on the curve (UVs and weights interpolated)
def smooth_split(G, cls):
    me=G.data; mw=np.array(G.matrix_world); hc=np.array([0.0,0.005,1.355])
    P=np.array([list(v.co) for v in me.vertices])@mw[:3,:3].T+mw[:3,3]
    C=np.array([list(p.center) for p in me.polygons])@mw[:3,:3].T+mw[:3,3]
    azf=lambda X:np.degrees(np.arctan2(X[:,0]-hc[0],-(X[:,1]-hc[1])))
    tex=[n for n in [m for m in me.materials if m.name=='cohen_skin'][0].node_tree.nodes if n.type=='TEX_IMAGE'][0].image
    W,H=tex.size; px=np.array(tex.pixels[:]).reshape(H,W,4)
    uvl=me.uv_layers.active.data
    UVc=np.array([np.mean([uvl[l].uv[:] for l in p.loop_indices],0) for p in me.polygons])
    col=px[np.clip((UVc[:,1]*H).astype(int),0,H-1),np.clip((UVc[:,0]*W).astype(int),0,W-1),:3]
    col=np.where(col<=0.0031308,12.92*col,1.055*np.clip(col,0,None)**(1/2.4)-0.055)*255
    r,g,b=col.T; clothy=((r-b)<22)&(col.mean(1)>70)
    B=36; bins=np.arange(B)*10-180
    def circ_smooth(a,sig=1.5):
        k=np.exp(-0.5*(np.arange(-5,6)/sig)**2); k/=k.sum(); ap=np.concatenate([a[-5:],a,a[:5]]); return np.convolve(ap,k,'same')[5:-5]
    azc=azf(C); bi=((azc+180)//10).astype(int)%B
    zh=np.zeros(B); zn=np.zeros(B)
    for i in range(B):
        m=bi==i
        hz=C[m&(cls==1),2]; zh[i]=np.percentile(hz,12) if len(hz)>20 else np.nan
        hk=m&(cls==0)&(C[:,2]<1.33)&(C[:,2]>1.15)
        cz=C[hk&clothy,2]; sk=C[hk,2]
        rr=np.hypot(C[:,0],C[:,1]+0.025); tz=C[m&(cls==2)&(rr<0.09)&(C[:,2]<1.36)&(C[:,2]>1.15),2]
        zn[i]=max(np.percentile(cz,97)+0.004 if len(cz)>3 else 0, np.percentile(sk,3)+0.004 if len(sk) else 0, np.percentile(tz,98)+0.003 if len(tz)>3 else 0)
    zh=np.where(np.isnan(zh),np.nanmean(zh),zh)
    # sides and back: the photo hair reaches below the hair class (brown texels on head faces); move the hairline down to
    # where the hair texture really ends, so a hair recolour covers all of it (no brown band at the nape or temples)
    lum=col.mean(1); hairish=(lum<105)&((r-b)>10)&~clothy&np.isin(cls,[0,1])
    for i in range(B):
        if abs(bins[i]+5)<=70: continue
        m=(bi==i)&hairish&(C[:,2]>1.25)&(C[:,2]<zh[i]+0.01)
        if m.sum()>15: zh[i]=min(zh[i],max(np.percentile(C[m,2],6),1.27))
    zh=circ_smooth(zh); zn=circ_smooth(np.maximum(zn,circ_smooth(zn,1.0)),1.2)
    print('hairline raw',zh.round(3)); front=np.abs(bins+5)<=70; zh=np.where(front,np.maximum(zh,1.395),zh)
    # back of the neck: the scan's nape strip below the hair is ragged; it goes to the photo top (hidden under the hood) and
    # the smooth under-body neck shows under the hair instead
    wb=np.clip((np.abs(bins+5)-105)/30,0,1); zn=np.maximum(zn,zn*(1-wb)+(zh-0.008)*wb); zn=circ_smooth(zn,1.0)
    print('hairline z',zh.round(3)); print('neck line z',zn.round(3))
    interp=lambda z,az: np.interp(az,np.concatenate([bins-360,bins,bins+360])+5,np.concatenate([z,z,z]))
    fh=lambda X: interp(zh,azf(X))-X[:,2]      # <0: hair side
    fn=lambda X: interp(zn,azf(X))-X[:,2]      # >0: below the neck line
    bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    lay=bm.faces.layers.int.new('cls')
    for f in bm.faces: f[lay]=int(cls[f.index])
    M3=mw[:3,:3]; T=mw[:3,3]; W3=lambda v:np.array(v.co)@M3.T+T
    def cut(field, classes):
        bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
        fv={v:field(W3(v)[None])[0] for v in bm.verts}
        edges=[e for e in bm.edges if (fv[e.verts[0]]<0)!=(fv[e.verts[1]]<0) and any(f[lay] in classes for f in e.link_faces) and all(f[lay] in classes for f in e.link_faces)]
        newv=set()
        for e in edges:
            a,b=e.verts; t=fv[a]/(fv[a]-fv[b])
            if t<0.02 or t>0.98: continue
            ne,nv=bmesh.utils.edge_split(e,a,t); newv.add(nv)
        bm.faces.ensure_lookup_table()
        for f in list(bm.faces):
            if f[lay] not in classes: continue
            nvs=[v for v in f.verts if v in newv]
            if len(nvs)==2:
                try: bmesh.utils.face_split(f,nvs[0],nvs[1])
                except Exception: pass
        return len(edges)
    n1=cut(fh,{0,1}); n2=cut(fn,{0,2})
    bm.faces.ensure_lookup_table()
    newcls=[]
    for f in bm.faces:
        c=f[lay]; cen=W3(type('o',(),{'co':f.calc_center_median()}))[None]
        if c in (0,1) and cen[0,2]>1.22: c=1 if fh(cen)[0]<0 else 0
        if c==0 and fn(cen)[0]>0 and fh(cen)[0]>0 and cen[0,2]<1.36: c=2
        newcls.append(c)
    bm.to_mesh(me); bm.free(); me.update()
    print('smooth split: hairline edges cut',n1,'neck edges cut',n2)
    global HAIRLINE; HAIRLINE=lambda X: interp(zh,azf(X))
    return np.array(newcls)
cls=smooth_split(G,cls); np.save(OUT.replace('.glb','_cls.npy'),cls)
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
def tube(p0,p1,rprof,margin,name,nt=24,nth=32,cap=True,erode=False):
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
    if erode:   # a ray through a hole in the photo surface (mouth, open chin) must not make a bulge
        from scipy.ndimage import minimum_filter
        R=minimum_filter(np.pad(R,((1,1),(3,3)),mode='wrap'),size=(3,7))[1:-1,3:-3]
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
# jaw fill (Edgar 2026-11-28): the photo chin is open and ragged underneath, so a jaw volume hugging the inside of the face
# gives the head a closed skin-coloured underside that the head's lower edge is snapped onto
tube((0,0.0,1.22),(0,0.005,1.35),lambda t:(lambda th: ell(0.056,0.072)(th+np.pi/2)),0.007,'jaw',nt=14,erode=True)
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
lo=np.array([-0.52,-0.22,0.0]); hi=np.array([0.52,0.22,1.42])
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
m=UB.modifiers.new('dec','DECIMATE'); m.ratio=min(1.0,30000/len(faces))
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
    w=np.clip(dd/0.02,0,1); dirv=Vector(np.array(v.co)-hc).normalized(); v.co=v.co+dirv*(0.0023*w)   # 0 at the hairline: no step or crack against the face
bm.to_mesh(parts['hair'].data); bm.free()
# hair: smooth away spikes (two horns at the crown) without moving the hairline
bm=bmesh.new(); bm.from_mesh(parts['hair'].data); bm.verts.ensure_lookup_table()
inner=[v for v in bm.verts if not v.is_boundary and all(not w.is_boundary for e in v.link_edges for w in e.verts)]
for _ in range(10): bmesh.ops.smooth_vert(bm,verts=inner,factor=0.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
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
                if math.hypot(co.x,co.y-0.01)<0.1 and (co.z>1.2 or (co.z>1.08 and co.y<0.0)): continue   # neck and jaw are meant to show as skin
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
# --- joins (Edgar 2026-11-28): the head's lower edge and the hands' wrist edge sit right on the body underneath (no ring
# or crack), the arm skin takes the hands' colour, and the elbow crease of the under-body is smoothed
UBB,_=bvh_of(UB)
def lower_loops(ring, mw):
    # only the lower edge loop(s): never the lips or eyes (they would cave in onto the jaw fill or lose their colour)
    rs=set(ring); seen=set(); keep=[]
    for v0 in ring:
        if v0 in seen: continue
        comp=[]; st=[v0]; seen.add(v0)
        while st:
            v=st.pop(); comp.append(v)
            for e in v.link_edges:
                if not e.is_boundary: continue
                w_=e.other_vert(v)
                if w_ in rs and w_ not in seen: seen.add(w_); st.append(w_)
        if min((mw@v.co).z for v in comp)<1.30: keep+=comp
    return keep
def snap_edge(o, zmax=None, reach=0.012, lift=0.0004):
    bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); mw=o.matrix_world; mi=mw.inverted()
    ring=[v for v in bm.verts if v.is_boundary and (zmax is None or (mw@v.co).z<zmax)]
    if zmax is not None: ring=lower_loops(ring,mw)
    if not ring: bm.free(); return 0
    import scipy.spatial as ss2
    kd2=ss2.cKDTree(np.array([list(mw@v.co) for v in ring]))
    n=0
    for v in bm.verts:
        co=mw@v.co; dd,_=kd2.query(np.array(co))
        if dd>reach: continue
        loc,nn,idx,d=UBB.find_nearest(co)
        if loc is None or d>0.03: continue
        w=1-dd/reach; w=w*w*(3-2*w)
        tgt=loc+nn*lift
        # only pull edges that stand off the body (never push a surface into it)
        if (co-loc).dot(nn)>lift: v.co=mi@(co*(1-w)+tgt*w); n+=1
    bm.to_mesh(o.data); bm.free(); o.data.update(); return n
def smooth_loop(o, zmax=1.325, iters=12, lam=0.5):
    # the head's lower edge follows the scan's ragged triangles; relax it along itself into a clean line
    bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); mw=o.matrix_world; mi=mw.inverted()
    ring=lower_loops([v for v in bm.verts if v.is_boundary and (mw@v.co).z<zmax],mw); rs=set(ring)
    nb={v:[e.other_vert(v) for e in v.link_edges if e.is_boundary and e.other_vert(v) in rs] for v in ring}
    nb={v:n for v,n in nb.items() if len(n)==2}
    for _ in range(iters):
        P={v:(v.co[0],v.co[1],v.co[2]) for v in ring}
        for v,n in nb.items():
            m=(Vector(P[n[0]])+Vector(P[n[1]]))/2; v.co=Vector(P[v])+(m-Vector(P[v]))*lam
    bm.to_mesh(o.data); bm.free(); o.data.update(); return len(nb)
def smooth_near_ring(o, reach=0.02, iters=15, lam=0.5):
    # the scan's jaw underside is lumpy: relax the surface near the head's lower edge (weights fade to 0 at 'reach')
    bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); mw=o.matrix_world; mi=mw.inverted()
    ring=lower_loops([v for v in bm.verts if v.is_boundary and (mw@v.co).z<1.325],mw)
    import scipy.spatial as ss4
    P=np.array([list(mw@v.co) for v in bm.verts]); dd,_=ss4.cKDTree(np.array([list(mw@v.co) for v in ring])).query(P)
    w=np.clip(1-dd/reach,0,1); w=w*w*(3-2*w); idx=np.where(w>0)[0]
    nb=[[e.other_vert(bm.verts[i]).index for e in bm.verts[i].link_edges] for i in idx]
    for _ in range(iters):
        M=np.array([P[n].mean(0) for n in nb]); P[idx]+=lam*w[idx,None]*(M-P[idx])
        M=np.array([P[n].mean(0) for n in nb]); P[idx]-=0.53*lam*w[idx,None]*(M-P[idx])
    for i in idx: bm.verts[i].co=mi@Vector(P[i])
    bm.to_mesh(o.data); bm.free(); o.data.update(); return len(idx)
# (relaxing the jaw surface itself opens cracks along the scan's split UV seams, so it is not done)
print('head edge snapped',snap_edge(parts['head'],zmax=1.325))
print('wrist edge snapped',snap_edge(parts['hands'],reach=0.015))
hcol=parts['hands'].data.color_attributes.get('Color')
if hcol:
    hm=parts['hands']; hw=hm.matrix_world
    bnd=set(v for e in hm.data.edges if False for v in e.vertices)
    cs=np.array([list(hcol.data[i].color[:3]) for i in range(len(hcol.data))])
    skin=cs[cs.mean(1)>0.05].mean(0)
    bsdf.inputs['Base Color'].default_value=[*skin.tolist(),1]; print('body skin colour (linear) from hands',skin.round(3))
EL=[np.array(J['forearm.'+s_][0]) for s_ in 'LR']
bm=bmesh.new(); bm.from_mesh(UB.data); bm.verts.ensure_lookup_table(); mwu=UB.matrix_world
near=[v for v in bm.verts if min(np.linalg.norm(np.array(mwu@v.co)-e) for e in EL)<0.05]
for _ in range(6): bmesh.ops.smooth_vert(bm,verts=near,factor=0.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
bm.to_mesh(UB.data); bm.free(); print('elbow verts smoothed',len(near))
# neck: smooth the under-body neck (no ridge) and feather the photo skin into the body colour over the last 2 cm
NK=np.array(J['neck'][0])
bm=bmesh.new(); bm.from_mesh(UB.data); bm.verts.ensure_lookup_table(); mwu=UB.matrix_world
nv=[v for v in bm.verts if 1.06<(mwu@v.co).z<1.33 and np.hypot((mwu@v.co).x-NK[0],(mwu@v.co).y+0.02)<0.11]
# only where the neck shows as skin (the same zone the visibility fixer leaves alone): smoothing the back of the neck
# after the fixer would push it back out through the hood
nv=[v for v in nv if math.hypot((mwu@v.co).x,(mwu@v.co).y-0.01)<0.1 and ((mwu@v.co).z>1.2 or (mwu@v.co).y<0.0)]
for _ in range(30): bmesh.ops.smooth_vert(bm,verts=nv,factor=0.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
bm.to_mesh(UB.data); bm.free(); print('neck verts smoothed',len(nv))
def feather_head(o, reach=0.03, nape=False):
    me=o.data; mw=o.matrix_world
    bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    ring=np.array([list(mw@v.co) for v in lower_loops([v for v in bm.verts if v.is_boundary and (mw@v.co).z<1.325],mw)]); bm.free()
    if not len(ring): return 0
    import scipy.spatial as ss3
    P=np.array([list(mw@v.co) for v in me.vertices]); dd,_=ss3.cKDTree(ring).query(P)
    w=np.clip(1-dd/reach,0,1); w=w*w*(3-2*w)
    if nape:   # sides and back below the hairline: hair-coloured scan texels left on the head skin become skin, so a hair
        # recolour leaves no brown band at the nape or temples
        hc_=np.array([0.0,0.005]); az=np.degrees(np.arctan2(P[:,0]-hc_[0],-(P[:,1]-hc_[1])))
        side=np.clip((np.abs(az)-50)/25,0,1) if nape=='side' else np.clip((np.abs(az)-100)/20,0,1); hl=HAIRLINE(P)
        w=side*np.clip((hl+0.004-P[:,2])/0.006,0,1)*(P[:,2]>1.2)
    img=[n for n in [m for m in me.materials if m.name=='cohen_skin'][0].node_tree.nodes if n.type=='TEX_IMAGE'][0].image
    W,H=img.size; px=np.array(img.pixels[:],dtype=np.float32).reshape(H,W,4)
    lin=np.array(bsdf.inputs['Base Color'].default_value[:3]); srgb=np.where(lin<=0.0031308,12.92*lin,1.055*lin**(1/2.4)-0.055)
    uvl=me.uv_layers.active.data; n=0
    for p in me.polygons:
        if me.materials[p.material_index].name!='cohen_skin': continue
        vw=[w[v] for v in p.vertices]
        if max(vw)<=0: continue
        uv=np.array([uvl[l].uv[:] for l in p.loop_indices])*[W,H]
        for k in range(1,len(uv)-1):
            T=uv[[0,k,k+1]]; TW=np.array([vw[0],vw[k],vw[k+1]])
            x0,y0=np.floor(T.min(0)).astype(int)-1; x1,y1=np.ceil(T.max(0)).astype(int)+1
            xs,ys=np.meshgrid(np.arange(max(0,x0),min(W,x1+1)),np.arange(max(0,y0),min(H,y1+1)))
            Q=np.stack([xs.ravel()+0.5,ys.ravel()+0.5],1)
            a,b,c=T; v0=b-a; v1=c-a; v2=Q-a; den=v0[0]*v1[1]-v1[0]*v0[1]
            if abs(den)<1e-9: continue
            l1=(v2[:,0]*v1[1]-v1[0]*v2[:,1])/den; l2=(v0[0]*v2[:,1]-v2[:,0]*v0[1])/den; l0=1-l1-l2
            m=(l0>=-0.15)&(l1>=-0.15)&(l2>=-0.15)
            if not m.any(): continue
            ww=np.clip(l0[m]*TW[0]+l1[m]*TW[1]+l2[m]*TW[2],0,1)
            X=xs.ravel()[m]; Y=ys.ravel()[m]
            if nape:
                c8=px[Y,X,:3]*255   # pixels hold sRGB values (the blend above targets sRGB too)
                lu=c8.mean(1); hm=np.clip((118-lu)/30,0,1)*np.clip(((c8[:,0]-c8[:,2])-4)/10,0,1) if nape=='side' else np.clip((140-lu)/25,0,1); ww=ww*hm
            px[Y,X,:3]=px[Y,X,:3]*(1-ww[:,None])+srgb[None]*ww[:,None]; n+=1
    img.pixels[:]=px.ravel(); img.pack(); return n
print('neck feathered tris',feather_head(parts['head'],reach=0.03))
print('hair texels cleared at temples',feather_head(parts['head'],nape='side'),'nape',feather_head(parts['head'],nape='back'))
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
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_extras=True,export_animation_mode='ACTIONS',export_image_format='JPEG',export_jpeg_quality=92,export_apply=False)
print('total tris',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'),'poke moved',fixed)
