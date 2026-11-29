# Closet for a layered avatar (Edgar 2026-11-29): every hairstyle, top, bottom and pair of shoes is its own 3D model
# (its own GLB on the avatar's rig), listed in a closet manifest; the base GLB holds only the body and hands.
# usage: build_closet.py -- base.blend base_ub.npz OUTDIR AVATAR_ID
import bpy, bmesh, sys, os, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from skimage import measure
A=sys.argv[sys.argv.index('--')+1:]
BASE,UBN,OUTDIR,AV=A[0],A[1],A[2],A[3]; os.makedirs(os.path.join(OUTDIR,AV),exist_ok=True); OUT=os.path.join(OUTDIR,AV+'_closet.glb')
bpy.ops.wm.open_mainfile(filepath=BASE)
ARM=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; ARM.data.pose_position='REST'
J=json.load(open(os.path.join(os.environ.get('MF_WORK','/tmp/mf_layers'),'joints.json')))
OB={o.name:o for o in bpy.data.objects if o.type=='MESH'}
# ---- photo pieces become clean closet items: weld the seam-split vertices, drop loose crumbs, and cut every ragged
# opening (hoodie hem and cuffs, shorts hems, shoe collars) along a flat plane; the cut keeps the photo texture (UVs are
# interpolated on the new edge). Thickness comes at the end with the other clothes.
JV=lambda k:np.array(J[k][0],float)
def weld_clean(o, minfrac=0.05):
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-5)
    bm.verts.ensure_lookup_table(); seen=set(); comps=[]
    for v in bm.verts:
        if v in seen: continue
        st=[v]; comp=[]; seen.add(v)
        while st:
            u=st.pop(); comp.append(u)
            for e in u.link_edges:
                w=e.other_vert(u)
                if w not in seen: seen.add(w); st.append(w)
        comps.append(comp)
    big=max(len(c) for c in comps)
    bmesh.ops.delete(bm,geom=[v for c in comps if len(c)<minfrac*big for v in c],context='VERTS')
    return bm
def bnd_pts(bm): return np.array([list(v.co) for v in bm.verts if v.is_boundary])
def plane_cut(bm, co, no, sel=None):
    # remove everything on the +no side of the plane through co (only faces passing sel(centre), if given)
    bm.faces.ensure_lookup_table()
    geom=[f for f in bm.faces if sel is None or sel(np.array(f.calc_center_median()))]
    ge=set(geom); edges=set(e for f in geom for e in f.edges); verts=set(v for f in geom for v in f.verts)
    bmesh.ops.bisect_plane(bm,geom=list(verts)+list(edges)+list(geom),dist=1e-6,plane_co=Vector(co),plane_no=Vector(no))
    bm.faces.ensure_lookup_table()
    kill=[f for f in bm.faces if (sel is None or sel(np.array(f.calc_center_median()))) and (np.array(f.calc_center_median())-co)@no>1e-6]
    bmesh.ops.delete(bm,geom=kill,context='FACES')
def put_back(o,bm):
    bm.transform(o.matrix_world.inverted()); bm.to_mesh(o.data); bm.free(); o.data.update()
def seg_d(P,a,b):
    ab=b-a; t=np.clip((P-a)@ab/(ab@ab),0,1); return np.linalg.norm(P-(a+np.outer(t,ab)),axis=1),t
# hoodie: hem and both cuffs
o=OB['top__photo']; bm=weld_clean(o); B=bnd_pts(bm)
hemB=B[B[:,2]<0.8]; zh=np.percentile(hemB[:,2],92)+0.004; plane_cut(bm,np.array([0,0,zh]),np.array([0,0,-1.0]))
for s,sg in (('L',1),('R',-1)):
    el,wr=JV('forearm.'+s),JV('hand.'+s); u=(wr-el)/np.linalg.norm(wr-el)
    B=bnd_pts(bm); d,t=seg_d(B,el,wr); cb=B[(d<0.08)&(t>0.4)&(B[:,0]*sg>0)]
    if len(cb): 
        k=np.percentile((cb-el)@u,5)-0.004
        plane_cut(bm,el+u*k,u,sel=lambda c,el=el,wr=wr,sg=sg:(c[0]*sg>0.12) and seg_d(c[None],el,wr)[0][0]<0.12)
put_back(o,bm); HEMZ=zh; print('hoodie cleaned: hem z',round(zh,3))
# shorts: leg hems (the waist sits under every top)
o=OB['bottoms__photo']; bm=weld_clean(o)
for s,sg in (('L',1),('R',-1)):
    hp,kn=JV('thigh.'+s),JV('shin.'+s); u=(kn-hp)/np.linalg.norm(kn-hp)
    B=bnd_pts(bm); hb=B[(B[:,2]<0.6)&(B[:,0]*sg>0.01)]
    if len(hb):
        k=np.percentile((hb-hp)@u,6)-0.004
        plane_cut(bm,hp+u*k,u,sel=lambda c,sg=sg:c[0]*sg>-0.005 and c[2]<0.62)
plane_cut(bm,np.array([0,0,0.652]),np.array([0,0,1.0]),sel=lambda c:c[2]>0.6)   # the torn waist goes; a clean band replaces it
put_back(o,bm); print('shorts cleaned')
# sneakers: the ankle collar
o=OB['shoes__photo']; bm=weld_clean(o,minfrac=0.02)
for sg in (1,-1):
    B=bnd_pts(bm); cb=B[(B[:,2]>0.05)&(B[:,0]*sg>0)]
    if len(cb):
        zc=np.percentile(cb[:,2],6)-0.003
        plane_cut(bm,np.array([0,0,zc]),np.array([0,0,1.0]),sel=lambda c,sg=sg:c[0]*sg>0)
put_back(o,bm); print('sneakers cleaned')
for k in ('top__photo','bottoms__photo','shoes__photo'): OB[k]['mf_thick']=0.002
def lin(c): c=c/255; return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
def mat(name,srgb,rough=0.8,metal=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; m.use_backface_culling=False
    b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=[lin(c) for c in srgb]+[1]
    b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; m.diffuse_color=[lin(c) for c in srgb]+[1]; return m
def bvh_from(objs, matfilter=None, zr=None):
    bm=bmesh.new()
    for o in objs:
        t=bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); t.faces.ensure_lookup_table()
        bad=[f for f in t.faces if (matfilter and o.data.materials[f.material_index].name not in matfilter) or (zr and not (zr[0]<=f.calc_center_median().z<=zr[1]))]
        bmesh.ops.delete(t,geom=bad,context='FACES')
        me=bpy.data.meshes.new('t'); t.to_mesh(me); bm.from_mesh(me); t.free()
    return BVHTree.FromBMesh(bm)
d=np.load(UBN); bm=bmesh.new()
for v in d['V']: bm.verts.new(v)
bm.verts.ensure_lookup_table()
for f in d['F']:
    try: bm.faces.new([bm.verts[i] for i in f])
    except: pass
bm.normal_update(); UBB=BVHTree.FromBMesh(bm)
body=OB['body__base']
LEGS=bvh_from([body],zr=(0.0,0.5),matfilter={'cohen_skin'})
SHOES=bvh_from([OB['shoes__photo']])
SHORTS=bvh_from([OB['bottoms__photo']])
HANDS=bvh_from([OB['hands__base']])
def sdf(B,P,maxd=0.05):
    out=np.full(len(P),maxd)
    for i,p in enumerate(P):
        loc,n,idx,dd=B.find_nearest(Vector(p),maxd)
        if loc is not None: out[i]=dd if (Vector(p)-loc).dot(n)>=0 else -dd
    return out
V3=lambda a:np.array(a,float)
def seg_param(P,a,b):
    ab=b-a; L=np.linalg.norm(ab); t=np.clip((P-a)@ab/L**2,0,1); d=np.linalg.norm(P-(a+np.outer(t,ab)),axis=1); return t,d,L
from scipy import ndimage
def tri_world(objs, zr=None, matfilter=None):
    T=[]
    for o in objs:
        dg=bpy.context.evaluated_depsgraph_get(); me=o.data; mw=np.array(o.matrix_world)
        V=np.array([list(v.co) for v in me.vertices]); V=V@mw[:3,:3].T+mw[:3,3]
        for p in me.polygons:
            if matfilter and me.materials[p.material_index].name not in matfilter: continue
            vs=list(p.vertices)
            for k in range(1,len(vs)-1): T.append([V[vs[0]],V[vs[k]],V[vs[k+1]]])
    T=np.array(T)
    if zr is not None:
        c=T.mean(1)[:,2]; T=T[(c>=zr[0])&(c<=zr[1])]
    return T
def ub_tris():
    d=np.load(UBN); return d['V'][d['F']]
def occupancy(tris_list, lo, shape, h):
    occ=np.zeros(shape,bool)
    for T in tris_list:
        if len(T)==0: continue
        a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2
        n=np.ceil(a/(h*h/6)).astype(int)+1
        idx=np.repeat(np.arange(len(T)),n)
        r1=np.random.rand(len(idx)); r2=np.random.rand(len(idx)); s=np.sqrt(r1)
        P=T[idx,0]*(1-s)[:,None]+T[idx,1]*(s*(1-r2))[:,None]+T[idx,2]*(s*r2)[:,None]
        I=np.floor((P-lo)/h+0.5).astype(int)
        ok=np.all((I>=0)&(I<np.array(shape)),axis=1); I=I[ok]
        occ[I[:,0],I[:,1],I[:,2]]=True
    occ=ndimage.binary_closing(occ,iterations=1)
    return ndimage.binary_fill_holes(occ)
def build(name, lo, hi, tris_list, gap, clip, h=0.003, smooth=4, target=9000, minfrac=0.3):
    lo=np.array(lo,float); hi=np.array(hi,float)
    xs=[np.arange(lo[i],hi[i],h) for i in range(3)]; shape=tuple(len(x) for x in xs)
    occ=occupancy(tris_list,lo,shape,h)
    dist=ndimage.distance_transform_edt(~occ)*h - 0.5*h
    dist=ndimage.gaussian_filter(dist,1.0)
    P=np.stack(np.meshgrid(*xs,indexing='ij'),-1).reshape(-1,3)
    g=gap(P) if callable(gap) else np.full(len(P),gap)
    inner=dist.ravel()-g
    field=np.maximum(inner,clip(P)).reshape(shape)
    vv,ff,_,_=measure.marching_cubes(field,0.0,spacing=(h,h,h)); vv+=lo
    cen=vv[ff].mean(1)
    ci=ndimage.map_coordinates(inner.reshape(shape),((cen-lo)/h).T,order=1,mode='nearest')
    nd=np.hypot(cen[:,0],cen[:,1]-0.03)
    ff=ff[(ci>-0.42*h)&~((cen[:,2]>1.15)&(nd<0.071))]
    me=bpy.data.meshes.new(name); me.from_pydata(vv.tolist(),[],ff[:,::-1].tolist()); me.validate()
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o
    for x in bpy.data.objects: x.select_set(x==o)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
    bm.verts.ensure_lookup_table(); seen=set(); comps=[]
    for v in bm.verts:
        if v.index in seen: continue
        st=[v]; comp=[]; seen.add(v.index)
        while st:
            u=st.pop(); comp.append(u)
            for e in u.link_edges:
                w=e.other_vert(u)
                if w.index not in seen: seen.add(w.index); st.append(w)
        comps.append(comp)
    big=max(len(c) for c in comps)
    bmesh.ops.delete(bm,geom=[v for c in comps if len(c)<minfrac*big for v in c],context='VERTS'); bm.to_mesh(me); bm.free()
    if smooth:
        m=o.modifiers.new('sm','LAPLACIANSMOOTH'); m.iterations=smooth; m.lambda_factor=0.5; m.use_volume_preserve=True
        bpy.ops.object.modifier_apply(modifier='sm')
    if len(me.polygons)>target:
        m=o.modifiers.new('dec','DECIMATE'); m.ratio=target/len(me.polygons); bpy.ops.object.modifier_apply(modifier='dec')
    for p in o.data.polygons: p.use_smooth=True
    print(name,'tris',len(o.data.polygons)); return o
L={s:dict(sh=V3(J['upperarm.'+s][0]),el=V3(J['forearm.'+s][0]),wr=V3(J['hand.'+s][0])) for s in 'LR'}
NECK=V3([0,0.03,0])
def top_clip(smax_up=None, smax_fore=None, zlo=0.612):
    def f(P):
        c=np.maximum(zlo-P[:,2],P[:,2]-1.30)
        for s,sg in (('L',1),('R',-1)):
            j=L[s]; armzone=(P[:,0]*sg>abs(j['sh'][0])-0.015)&(P[:,2]>0.75)
            t1,d1,L1=seg_param(P,j['sh'],j['el']); t2,d2,L2=seg_param(P,j['el'],j['wr'])
            onfore=d2<d1
            sarc=np.where(onfore,L1+t2*L2,t1*L1)
            smax=smax_up if smax_fore is None else L1+smax_fore*L2
            ca=sarc-smax
            armzone=armzone&(np.minimum(d1,d2)<0.085)
            c=np.where(armzone,ca,c)
        nd=np.hypot(P[:,0]-NECK[0],P[:,1]-NECK[1]); c=np.where(P[:,2]>1.12,np.maximum(c,0.074-nd),c)
        return c
    return f
UPL=np.linalg.norm(L['L']['el']-L['L']['sh'])
items=[]
UBT=ub_tris()
LEGT=tri_world([body],matfilter={'cohen_skin'},zr=(0,0.5))
SHOET=tri_world([OB['shoes__photo']]); SHORTT=tri_world([OB['bottoms__photo']]); HANDT=tri_world([OB['hands__base']])
def zcut(T,zr): c=T.mean(1)[:,2]; return T[(c>=zr[0])&(c<=zr[1])]

# ---- v2 clothes: cut from the under-body surface (smooth cut lines, offset outward, rolled edge)
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import garment_util as GU
UBV,UBF=np.load(UBN)['V'],np.load(UBN)['F']
def bvh_of(objs,zr=None):
    bm=bmesh.new()
    for ob in objs:
        t=bmesh.new(); t.from_mesh(ob.data); t.transform(ob.matrix_world)
        if zr:
            t.faces.ensure_lookup_table(); bmesh.ops.delete(t,geom=[f for f in t.faces if not (zr[0]<=f.calc_center_median().z<=zr[1])],context='FACES')
        me=bpy.data.meshes.new('t'); t.to_mesh(me); bm.from_mesh(me); t.free()
    return BVHTree.FromBMesh(bm)
def stay_out(V,F,bvhs,clear,rounds=3,mask=None,sign=1.0):
    for _ in range(rounds):
        N=GU.vnormals(V,F); push=np.zeros(len(V))
        for B in bvhs:
            for i,p in enumerate(V):
                if mask is not None and not mask[i]: continue
                loc,nr,fi,dd=B.find_nearest(Vector(p),0.05)
                if loc is None: continue
                s=sign*(Vector(p)-loc).dot(Vector(N[i]))   # garment's own outward normal: photo meshes' normals are not reliable; sign -1 keeps it inside
                if s<clear: push[i]=max(push[i],min(clear-s,0.04))
        print('  stay_out push max mm',round(push.max()*1000,1),'n',int((push>1e-4).sum()))
        if push.max()<2e-4: break
        nb=[[] for _ in range(len(V))]
        for a,b,c in F: nb[a]+= [b,c]; nb[b]+=[a,c]; nb[c]+=[a,b]
        for _ in range(3): push=np.maximum(push,0.75*np.array([push[x].max() if x else 0 for x in nb]))
        for _ in range(10): push=0.5*push+0.5*np.array([push[x].mean() if x else 0 for x in nb])
        V=V+sign*N*push[:,None]; V=GU.smooth(V,F,3,0.4)
    return V
def arm_d(P):
    best=np.full(len(P),9.0); sarc=np.zeros(len(P)); side=np.zeros(len(P))
    for s,sg in (('L',1),('R',-1)):
        j=L[s]; t1,d1,L1=seg_param(P,j['sh'],j['el']); t2,d2,L2=seg_param(P,j['el'],j['wr'])
        d=np.minimum(d1,d2); sa=np.where(d2<d1,L1+t2*L2,t1*L1)
        m=(d<best)&(P[:,0]*sg>0); best=np.where(m,d,best); sarc=np.where(m,sa,sarc); side=np.where(m,sg,side)
    return best,sarc,side
def drape(V,F,z_top=1.0,z_bot=0.55):
    # a shirt hangs straight down from the chest: below z_top no horizontal section is narrower than the one above it
    d,_,_=arm_d(V); tor=(V[:,2]<z_top)&(V[:,2]>z_bot)&~((d<0.09)&(np.abs(V[:,0])>0.12))
    sl=(V[:,2]>z_top-0.03)&(V[:,2]<z_top)&tor
    cy=V[sl,1].mean() if sl.any() else 0.0
    th=np.arctan2(V[:,0],V[:,1]-cy); r=np.hypot(V[:,0],V[:,1]-cy)
    NT,NZ=72,int((z_top-z_bot)/0.01)+1
    ti=((th+np.pi)/(2*np.pi)*NT).astype(int)%NT; zi=np.clip(((z_top-V[:,2])/0.01).astype(int),0,NZ-1)
    R=np.zeros((NZ,NT))
    np.maximum.at(R,(zi[tor],ti[tor]),r[tor])
    for k in range(NT):   # fill empty bins from the bin above
        for j in range(1,NZ):
            if R[j,k]==0: R[j,k]=R[j-1,k]
    R=np.maximum.accumulate(R,axis=0)
    for j in range(NZ-1,0,-1): R[j-1]=np.maximum(R[j-1],R[j]-0.0025)   # a bulge lower down eases in from above, no step
    from scipy.ndimage import gaussian_filter1d
    R=gaussian_filter1d(R,1.5,axis=1,mode='wrap')
    tgt=R[zi,ti]; grow=np.where(tor,np.maximum(0,tgt-r),0)
    w=np.clip((z_top-V[:,2])/0.08,0,1)   # blend in below the chest
    grow*=w
    V=V.copy(); V[:,0]+=np.sin(th)*grow; V[:,1]+=np.cos(th)*grow
    return GU.smooth(V,F,4,0.5)
def garment(name,f_fn,gap_fn,clear_objs=(),clear=0.004,thick=0.0028,target=10000,draped=False,inside_objs=()):
    # offset and smooth the WHOLE under-body first, then cut: the cut line lies on a smooth surface and nothing is
    # smoothed after the cut, so the collar, sleeve ends and hem come out as clean lines
    f0=f_fn(UBV); N=GU.vnormals(UBV,UBF)
    V=UBV+N*gap_fn(UBV)[:,None]; V=GU.smooth(V,UBF,10,0.5)
    if draped: V=drape(V,UBF)
    if clear_objs:
        region=f0<0.03
        V=stay_out(V,UBF,[bvh_of(list(o) if isinstance(o,(list,tuple)) else [o]) for o in clear_objs],clear,mask=region)
        if draped: V=drape(V,UBF)   # hang straight down past whatever it cleared: no lump at the hips
    if inside_objs:   # bottoms stay tucked under every top (no waistband poking out at the hips)
        V=stay_out(V,UBF,[bvh_of([o]) for o in inside_objs],0.004,mask=(f0<0.03)&(V[:,2]>HEMZ+0.01),sign=-1.0)
    fV=f_fn(V)   # cut where the cloth itself is, so a level hem comes out level after the offset
    Dsn,fV=GU.snap(V,UBF,fV,f_fn); V=V+Dsn   # vertices near the line go onto it: no slivers to merge later
    V,F=GU.clip(V,UBF,fV); V,F=GU.biggest(V,F)
    V=GU.smooth_boundary(V,F,6)
    me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],F.tolist()); me.validate()
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    for x in bpy.data.objects: x.select_set(x==o)
    bpy.context.view_layer.objects.active=o
    bm=bmesh.new(); bm.from_mesh(o.data)   # the cut leaves slivers next to the line: merge them before thickening
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
    bmesh.ops.triangulate(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free()
    # thickness is added at the very end, after the moving check: pushing a two-sided edge vertex by vertex is what
    # tore the hems and cuffs into fringes (Edgar 2026-11-29)
    o['mf_thick']=thick
    for p in o.data.polygons: p.use_smooth=True
    print(name,'tris',len(o.data.polygons)); return o
def f_top(hem,smax_fn):
    def f(P):
        z=P[:,2]; y=P[:,1]; r=np.hypot(P[:,0],P[:,1]-0.03)
        fh=hem-z
        fn=z-(1.145+0.45*(y-0.03))-2.0*np.maximum(0,r-0.065)
        d,sarc,side=arm_d(P); onarm=(d<0.09)&(np.abs(P[:,0])>0.12)
        fs=np.where(onarm,sarc-smax_fn(P),-1.0)
        return np.maximum(np.maximum(fh,fn),fs)
    return f
# ---- high-tops: sneaker + ankle collar
coll=build('hightop_collar',(-0.26,-0.14,0.04),(0.26,0.14,0.25),[zcut(UBT,(0,0.3)),zcut(LEGT,(0,0.3)),SHOET],0.004,lambda P:np.maximum(0.06-P[:,2],P[:,2]-0.228),target=3000)
hs=OB['shoes__photo'].copy(); hs.data=OB['shoes__photo'].data.copy(); bpy.context.scene.collection.objects.link(hs)
for k in list(hs.keys()): del hs[k]
hs.vertex_groups.clear(); hs.modifiers.clear(); hs.parent=None
hu=[m for m in hs.data.materials if m.name.startswith('shoe_upper')][0]
coll.data.materials.append(hu)
bpy.ops.object.select_all(action='DESELECT'); hs.select_set(True); coll.select_set(True); bpy.context.view_layer.objects.active=hs; bpy.ops.object.join()
for i,m in enumerate(hs.data.materials):
    if m.name=='cohen_skin': hs.data.materials[i]=mat('sock',(30,28,30),0.9)
hs.name='shoes__hightops'; hs.data.name=hs.name; hs['mf_label']='High-top sneakers'; hs['mf_thick']=0.002   # two-sided like every piece
items.append(hs); HTT=tri_world([hs])
# the black sneakers get a clean sock cuff to the same height (the photo had torn sock tops painted on the ankles)
sk=build('sneaker_sock',(-0.26,-0.14,0.04),(0.26,0.14,0.25),[zcut(UBT,(0,0.3)),zcut(LEGT,(0,0.3)),SHOET],0.004,lambda P:np.maximum(0.118-P[:,2],P[:,2]-0.228),target=3000)
sk.name='shoes__sock'; sk.data.materials.append(mat('sock',(30,28,30),0.9)); SOCK=sk; items.append(sk)
# ---- trousers: cut from the under-body between the waist and the ankles, looser down the legs
def f_trou(P):
    z=P[:,2]; d,_,_=arm_d(P)
    return np.maximum(np.maximum(z-0.73,0.128-z),np.where(np.abs(P[:,0])>0.2,0.075-d,-1.0))
gt=lambda P:0.005+0.008*np.clip((0.66-P[:,2])/0.08,0,1)+0.005*np.clip((0.32-P[:,2])/0.2,0,1)
LEGSO=OB['body__base']
o=garment('bottoms__trousers',f_trou,gt,clear_objs=[LEGSO],clear=0.004,target=10000,inside_objs=[OB['top__photo']])
o['mf_label']='Long trousers'; o.data.materials.append(mat('trousers',(45,62,98),0.85)); items.append(o); TROU=o
# shorts (modelled): same cut as the trousers, hem a hand above the knee, a little looser on the thigh
def f_shorts(P):
    z=P[:,2]; d,_,_=arm_d(P)
    return np.maximum(np.maximum(z-0.73,0.505-z),np.where(np.abs(P[:,0])>0.2,0.075-d,-1.0))
gsh=lambda P:0.006+0.008*np.clip((0.66-P[:,2])/0.08,0,1)
o=garment('bottoms__shorts',f_shorts,gsh,clear_objs=[LEGSO],clear=0.004,target=7000,inside_objs=[OB['top__photo']])
o['mf_label']='Shorts'; o.data.materials.append(mat('shorts',(60,90,70),0.85)); items.append(o); SHM=o
# waistband for the photo shorts: a clean band from just under the cut up inside the hoodie (no skin gap, no torn edge)
def f_band(P):
    z=P[:,2]; d,_,_=arm_d(P)
    return np.maximum(np.maximum(z-0.725,0.640-z),np.where(np.abs(P[:,0])>0.2,0.075-d,-1.0))
o=garment('bottoms__band',f_band,lambda P:np.full(len(P),0.006),clear_objs=[OB['bottoms__photo']],clear=0.0015,target=4000,inside_objs=[OB['top__photo']])
o.data.materials.append(mat('shorts_band',(24,24,26),0.9)); items.append(o); BAND=o
TRT=tri_world([TROU])   # the boots go over the trousers, not the shorts
# ---- boots: over the sneaker, the ankle and the trouser hem (trousers tuck in)
o=build('shoes__boots',(-0.27,-0.22,-0.01),(0.27,0.14,0.29),[zcut(UBT,(0,0.3)),zcut(LEGT,(0,0.3)),SHOET,zcut(TRT,(0,0.3))],0.007,lambda P:np.maximum(-0.002-P[:,2],P[:,2]-0.255),target=9000)
o['mf_label']='Boots'; m1=mat('boot_leather',(92,58,34),0.6); m2=mat('boot_sole',(28,24,22),0.9); o.data.materials.append(m1); o.data.materials.append(m2)
for p in o.data.polygons: p.material_index=1 if (o.matrix_world@p.center).z<0.028 else 0
items.append(o)
# ---- tops: cut from the under-body (crew collar, sleeve ends, hem), clear of every bottoms option
TROU=[x for x in items if x.name=='bottoms__trousers'][0]
gtee=lambda P:np.full(len(P),0.012)
o=garment('top__tshirt',f_top(0.655,lambda P:np.full(len(P),0.55*UPL)),gtee,clear_objs=[OB['bottoms__photo'],TROU,SHM,BAND],clear=0.005,target=10000,draped=True)
o['mf_label']='T-shirt'; o.data.materials.append(mat('tshirt',(235,235,232),0.85)); items.append(o)
FL=np.linalg.norm(L['L']['wr']-L['L']['el'])
gls=lambda P:np.full(len(P),0.010)
o=garment('top__longsleeve',f_top(0.655,lambda P:np.full(len(P),UPL+0.93*FL)),gls,clear_objs=[OB['bottoms__photo'],TROU,SHM,BAND,OB['hands__base']],clear=0.005,target=12000,draped=True)
o['mf_label']='Long-sleeve top'; o.data.materials.append(mat('longsleeve',(40,70,140),0.85)); items.append(o)
def f_tank(P):
    # a curved armhole round the shoulder (one smooth field, so the cut is a clean line) and no sleeve at all
    ea=1.0-((np.abs(P[:,0])-0.168)/0.052)**2-((P[:,2]-1.135)/0.14)**2
    return np.maximum(f_top(0.655,lambda Q:np.full(len(Q),-0.01))(P),0.04*ea)
o=garment('top__tank',f_tank,gtee,clear_objs=[OB['bottoms__photo'],TROU,SHM,BAND],clear=0.005,target=8000,draped=True)
o['mf_label']='Tank top'; o.data.materials.append(mat('tank',(200,60,50),0.85)); items.append(o)
# ---- hair options (from the photo-hair shell; direction from the head centre)
hc=Vector((0.0,0.005,1.355))
hair=OB['hair__photo']
def shell(name, offset_fn, zmin=None):
    o=hair.copy(); o.data=hair.data.copy(); bpy.context.scene.collection.objects.link(o)
    for k in list(o.keys()): del o[k]
    o.vertex_groups.clear(); o.modifiers.clear(); o.parent=None
    o.matrix_world=hair.matrix_world.copy()
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(hair.matrix_world)
    if zmin is not None:
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_center_median().z<zmin],context='FACES')
    bm.verts.ensure_lookup_table()
    import scipy.spatial as ss
    bnd=[v.co.copy() for v in bm.verts if v.is_boundary]
    kd=ss.cKDTree(np.array([list(c) for c in bnd])) if bnd else None
    for v in bm.verts:
        dd=kd.query(np.array(v.co))[0] if kd else 1
        v.co=v.co+(v.co-hc).normalized()*offset_fn(v.co,dd)
    bm.transform(hair.matrix_world.inverted()); bm.to_mesh(o.data); bm.free()
    o.data.materials.clear(); o.name=name; o.data.name=name
    m=o.modifiers.new('dec','DECIMATE'); m.ratio=0.35; bpy.context.view_layer.objects.active=o
    for x in bpy.data.objects: x.select_set(x==o)
    bpy.ops.object.modifier_apply(modifier='dec')
    return o
# hats and the buzz cut are built as clean domes over the head: rays from the head centre find the scalp, the
# radius is smoothed so no hair tuft or ear makes a horn, and the lower edge is one straight tilted line
HEADB=bvh_from([body],zr=(1.2,1.6))
def dome(name, off, zf, zb, rows=20, cols=96, brim=None):
    TH=np.radians(np.arange(0,131,1.0)); PH=np.linspace(0,2*np.pi,cols,endpoint=False)
    def dirv(t,p): return np.array([np.sin(t)*np.sin(p),-np.sin(t)*np.cos(p),np.cos(t)])   # p=0 faces front (-y)
    c=np.array(hc); R=np.zeros((len(TH),cols))
    for j,p in enumerate(PH):
        for i,t in enumerate(TH):
            d=dirv(t,p); hit=HEADB.ray_cast(Vector(c+d*0.3),Vector(-d),0.3)
            R[i,j]=(0.3-hit[3]) if hit[0] is not None else (R[i-1,j] if i else 0.12)
    R=ndimage.gaussian_filter(ndimage.maximum_filter(R,size=(11,9),mode=('nearest','wrap')),(4,3),mode=('nearest','wrap'))   # over every tuft, never under
    zc=lambda y:zf+(zb-zf)*np.clip((y+0.11)/0.22,0,1)
    TM=np.zeros(cols)
    for j,p in enumerate(PH):
        P=np.array([c+dirv(t,p)*(R[i,j]+off) for i,t in enumerate(TH)]); g=P[:,2]-zc(P[:,1])
        k=np.argmax(g<0); TM[j]=TH[k-1]+(TH[k]-TH[k-1])*g[k-1]/(g[k-1]-g[k]) if k>0 else TH[-1]
    TM=ndimage.gaussian_filter1d(TM,2,mode='wrap')
    V=[list(c+np.array([0,0,1.0])*(R[0].mean()+off))]
    for i in range(1,rows+1):
        for j,p in enumerate(PH):
            t=TM[j]*i/rows; V.append(list(c+dirv(t,p)*(np.interp(t,TH,R[:,j])+off)))
    F=[[0,1+(j+1)%cols,1+j] for j in range(cols)]
    for i in range(rows-1):
        a=1+i*cols; b2=a+cols
        F+=[[a+j,a+(j+1)%cols,b2+(j+1)%cols,b2+j] for j in range(cols)]
    if brim:
        last=1+(rows-1)*cols; span,width,drop=brim; js=[j for j,p in enumerate(PH) if min(p,2*np.pi-p)<=span]
        js.sort(key=lambda j:((PH[j]+np.pi)%(2*np.pi)))
        mids=[]; outs=[]
        for j in js:
            p=PH[j]; q=min(p,2*np.pi-p); w=0.006+width*np.cos(q/span*np.pi/2)**0.6
            B=np.array(V[last+j]); h=np.array([np.sin(p),-np.cos(p),0.0])
            mids.append(len(V)); V.append(list(B+h*w*0.5+np.array([0,0,-drop*0.25*w/width])))
            outs.append(len(V)); V.append(list(B+h*w+np.array([0,0,-drop*w/width])))
        for k in range(len(js)-1):
            a0,a1=last+js[k],last+js[k+1]
            F.append([a0,mids[k],mids[k+1],a1]); F.append([mids[k],outs[k],outs[k+1],mids[k+1]])
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F); me.validate()
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    # faces point out of the head
    p0=me.polygons[cols+5]; 
    if p0.normal.dot(p0.center-hc)<0:
        t=bmesh.new(); t.from_mesh(me); bmesh.ops.reverse_faces(t,faces=t.faces); t.to_mesh(me); t.free()
    for p in me.polygons: p.use_smooth=True
    return o
o=dome('hair__buzz',0.0025,1.432,1.335)
o['mf_label']='Buzz cut'; o['mf_thick']=0.0015; o.data.materials.append(mat('hair_buzz',(70,50,36),0.9)); items.append(o)
o=dome('hair__beanie',0.009,1.412,1.345)
o['mf_label']='Beanie'; o['mf_thick']=0.003; o.data.materials.append(mat('beanie',(170,40,40),0.95)); items.append(o)
o=dome('hair__cap',0.008,1.418,1.372,brim=(np.radians(78),0.068,0.014))
o['mf_label']='Baseball cap'; o['mf_thick']=0.003; o.data.materials.append(mat('cap',(35,60,120),0.8)); items.append(o)
# ---- weights from the base layers, then extras
REF=None
srcs=[OB[n] for n in ('body__base','top__photo','bottoms__photo','shoes__photo','hair__photo')]
bpy.ops.object.select_all(action='DESELECT')
cps=[]
for s in srcs:
    c=s.copy(); c.data=s.data.copy(); bpy.context.scene.collection.objects.link(c); c.modifiers.clear(); cps.append(c)
for c in cps: c.select_set(True)
bpy.context.view_layer.objects.active=cps[0]; bpy.ops.object.join(); REF=cps[0]; REF.name='REF'
BODYW=OB['body__base']
for o in items:
    mw=o.matrix_world.copy(); o.parent=ARM; o.matrix_world=mw
    for vg in REF.vertex_groups:
        if vg.name not in o.vertex_groups: o.vertex_groups.new(name=vg.name)
    bpy.context.view_layer.objects.active=o
    for x in bpy.data.objects: x.select_set(x==o)
    # clothes take the weights of the skin right under them, so they bend exactly with it (no skin poking out at the shoulders)
    m=o.modifiers.new('dt','DATA_TRANSFER'); m.object=(BODYW if o.name.split('__')[0] in ('top','bottoms') else REF); m.use_vert_data=True; m.data_types_verts={'VGROUP_WEIGHTS'}
    m.vert_mapping='POLYINTERP_NEAREST'; m.layers_vgroup_select_src='ALL'; m.layers_vgroup_select_dst='NAME'
    bpy.ops.object.modifier_apply(modifier='dt')
    # any vertex the transfer left unweighted copies the nearest weighted vertex (else glTF adds a neutral_bone)
    import mathutils
    me=o.data; good=[v for v in me.vertices if sum(g.weight for g in v.groups)>1e-6]
    bad=[v for v in me.vertices if sum(g.weight for g in v.groups)<=1e-6]
    if bad:
        kd=mathutils.kdtree.KDTree(len(good))
        for i,v in enumerate(good): kd.insert(v.co,i)
        kd.balance()
        for v in bad:
            src=good[kd.find(v.co)[1]]
            for g in src.groups: o.vertex_groups[g.group].add([v.index],g.weight,'REPLACE')
        print('filled unweighted',o.name,len(bad))
    am=o.modifiers.new('Armature','ARMATURE'); am.object=ARM
    lay,opt=o.name.split('__'); o['mf_layer']=lay; o['mf_option']=opt; o['mf_default']=False
bpy.data.objects.remove(REF)

# ---- moving check: each clothes vertex is tied to the skin point under it at rest; in every frame of every move
# that skin point must stay at least 4 mm inside the cloth, else the cloth is pushed out there (shoulders when arms come down)
from mathutils.interpolate import poly_3d_calc
def push_out(G, clear=0.004, rounds=2, cap=0.006, flat=False):
    body=OB['body__base']; frames=[(a.name,f) for a in bpy.data.actions for f in range(1,int(a.frame_range[1])+1,4)]
    nv=len(G.data.vertices); adj=[[] for _ in range(nv)]
    for e in G.data.edges: x,y=e.vertices; adj[x].append(y); adj[y].append(x)
    bmw=body.matrix_world; RP=[bmw@v.co for v in body.data.vertices]
    tb=bmesh.new(); tb.from_mesh(body.data); tb.transform(bmw); BR=BVHTree.FromBMesh(tb); tb.free()
    for rnd in range(rounds):
        gmw=G.matrix_world; corr=[]
        for v in G.data.vertices:
            co=gmw@v.co; loc,nn,fi,dd=BR.find_nearest(co,0.06)
            if loc is None: corr.append(None); continue
            pv=list(body.data.polygons[fi].vertices); w=poly_3d_calc([RP[k] for k in pv],loc)
            s0=1.0 if (co-loc).dot(nn)>=0 else -1.0
            out=(co-loc).normalized() if (co-loc).length>1e-3 else nn*s0
            corr.append((fi,pv,w,s0,out))
        need=np.zeros(nv)
        for (act,fr) in frames:
            ARM.data.pose_position='POSE'; ARM.animation_data_create(); ARM.animation_data.action=bpy.data.actions[act]; bpy.context.scene.frame_set(fr)
            bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
            eb=body.evaluated_get(dg); mb=eb.to_mesh(); P=np.empty(len(mb.vertices)*3); mb.vertices.foreach_get('co',P); P=P.reshape(-1,3)
            N=np.empty(len(mb.polygons)*3); mb.polygons.foreach_get('normal',N); N=N.reshape(-1,3); eb.to_mesh_clear()
            M=np.array(bmw); P=P@M[:3,:3].T+M[:3,3]; N=N@M[:3,:3].T
            eg=G.evaluated_get(dg); mg=eg.to_mesh(); Q=np.empty(len(mg.vertices)*3); mg.vertices.foreach_get('co',Q); Q=Q.reshape(-1,3); eg.to_mesh_clear()
            Mg=np.array(gmw); Q=Q@Mg[:3,:3].T+Mg[:3,3]
            for i,c in enumerate(corr):
                if c is None: continue
                fi,pv,w,s0,out=c; p=(P[pv]*np.array(w)[:,None]).sum(0); d=float((Q[i]-p)@N[fi])*s0
                if d<clear: need[i]=max(need[i],min(clear-d,cap))
        ARM.data.pose_position='REST'; ARM.animation_data.action=None; bpy.context.view_layer.update()
        for _ in range(3): need=np.maximum(need,0.7*np.array([max(need[a]) if a else 0 for a in adj]))
        for _ in range(12): need=0.5*need+0.5*np.array([np.mean(need[a]) if a else 0 for a in adj])
        if need.max()<2e-4: break
        mi=gmw.inverted().to_3x3()
        for i,v in enumerate(G.data.vertices):
            if need[i]>0 and corr[i]:
                d=corr[i][4].copy()
                if flat: d.z=0.0   # bottoms only move sideways, so the hems stay one level line
                if d.length>1e-6: v.co=v.co+(mi@d).normalized()*need[i]
        G.data.update(); print('pushed out',G.name,'round',rnd,int((need>1e-4).sum()),'verts, max mm',round(float(need.max())*1000,1))
for o in items:
    if o.name.split('__')[0] in ('top','bottoms') and not os.environ.get('NOPUSH'): push_out(o,flat=o.name.startswith('bottoms__'))
# the sock cuff becomes part of the black sneakers
items.remove(SOCK); bpy.ops.object.select_all(action='DESELECT'); SOCK.modifiers.clear()
OB['shoes__photo'].select_set(True); SOCK.select_set(True); bpy.context.view_layer.objects.active=OB['shoes__photo']; bpy.ops.object.join()
# the waistband becomes part of the photo shorts (one closet item)
items.remove(BAND); bpy.ops.object.select_all(action='DESELECT'); BAND.modifiers.clear()
OB['bottoms__photo'].select_set(True); BAND.select_set(True); bpy.context.view_layer.objects.active=OB['bottoms__photo']; bpy.ops.object.join()
# thickness last, on every piece that is a single surface (modelled clothes, the photo pieces, the cap brim)
PHOTO=[OB[k] for k in ('hair__photo','top__photo','bottoms__photo','shoes__photo')]
LABELS={'hair__photo':"Cohen's hair",'top__photo':'Grey hoodie','bottoms__photo':'Black shorts','shoes__photo':'Black sneakers'}
for o in PHOTO:
    o['mf_label']=LABELS[o.name]; o['mf_default']=True; o['mf_layer'],o['mf_option']=o.name.split('__')
for o in items+PHOTO:
    t=o.get('mf_thick')
    if not t: continue
    bpy.context.view_layer.objects.active=o
    for x in bpy.data.objects: x.select_set(x==o)
    if o.name=='top__photo' and len(o.data.polygons)>40000:   # keep the default outfit under the 300k character limit
        dm=o.modifiers.new('dec','DECIMATE'); dm.ratio=36000/len(o.data.polygons)
        bpy.ops.object.modifier_move_to_index(modifier='dec',index=0); bpy.ops.object.modifier_apply(modifier='dec')
    m=o.modifiers.new('sol','SOLIDIFY'); m.thickness=float(t); m.offset=-1; m.use_rim=True; m.use_even_offset=False
    bpy.ops.object.modifier_move_to_index(modifier='sol',index=0); bpy.ops.object.modifier_apply(modifier='sol')
    del o['mf_thick']
    # the rim meets the outer surface at ~90 degrees: keep it a sharp crease, or the smooth normals bleed the rim
    # into the cloth and show as pale spikes along every hem, cuff and waist
    bm=bmesh.new(); bm.from_mesh(o.data)
    for e in bm.edges:
        if len(e.link_faces)==2 and e.calc_face_angle(0.0)>math.radians(50): e.smooth=False
    bm.to_mesh(o.data); bm.free()
for x in list(bpy.data.objects):
    if x.type=='MESH' and '__' not in x.name: bpy.data.objects.remove(x)
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb','.blend'))
# the photo skin has the sock tops painted round the ankles (dark torn marks above the shoes): paint the bottom of
# each leg with that leg's own skin colour from just above, blended in over 2 cm
def clean_legs():
    # the photo skin has the old shorts hem and sock tops painted on (dark torn marks at the knees and ankles): paint
    # those bands with the leg's own skin colour, weighted per vertex so the blend is smooth (no stepped edge)
    bo=OB['body__base']; me=bo.data; mw=bo.matrix_world; uvl=me.uv_layers.active.data
    img=[n.image for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and n.image][0]
    W,H=img.size; px=np.array(img.pixels[:],dtype=np.float32).reshape(H,W,4)
    Z=np.array([(mw@v.co).z for v in me.vertices]); X=np.array([(mw@v.co).x for v in me.vertices])
    # knees: the scanned leg ends in a torn line where the plain skin under the shorts starts, so the scan fades into
    # that plain skin colour over 6 cm; ankles: painted with the leg's own colour from just above
    bs=[m for m in me.materials if m.name=='body_skin'][0].node_tree.nodes['Principled BSDF'].inputs[0].default_value
    toS=lambda c:np.where(c<=0.0031308,12.92*c,1.055*np.power(np.maximum(c,0),1/2.4)-0.055)
    kcol=toS(np.array(bs[:3],dtype=np.float32))
    WK=np.clip((Z-0.35)/0.075,0,1)*(Z<0.75); WA=np.clip((0.24-Z)/0.045,0,1)
    me.calc_loop_triangles()
    for sg in (1,-1):
        src=[]; acc=np.zeros((H,W),np.float32); acck=np.zeros((H,W),np.float32)
        for t in me.loop_triangles:
            if t.material_index!=0: continue
            vs=list(t.vertices)
            if X[vs].mean()*sg<=0: continue
            uv=np.array([[uvl[li].uv[0]*W,uvl[li].uv[1]*H] for li in t.loops]); zc=Z[vs].mean()
            if 0.25<zc<0.29:
                c=uv.mean(0).astype(int); src.append(px[min(H-1,c[1]),min(W-1,c[0]),:3])
            if max(WA[vs].max(),WK[vs].max())<=0: continue
            lo=np.floor(uv.min(0)).astype(int)-1; hi=np.ceil(uv.max(0)).astype(int)+2
            lo=np.clip(lo,0,[W-1,H-1]); hi=np.clip(hi,1,[W,H])
            gx,gy=np.meshgrid(np.arange(lo[0],hi[0])+0.5,np.arange(lo[1],hi[1])+0.5)
            a,b_,c_=uv; T=np.array([b_-a,c_-a]).T
            if abs(np.linalg.det(T))<1e-9: continue
            l=np.linalg.solve(T,np.stack([gx.ravel()-a[0],gy.ravel()-a[1]]))
            l1,l2=l; l0=1-l1-l2; e=-0.02
            ok=(l0>=e)&(l1>=e)&(l2>=e)
            for w,A in ((WA[vs],acc),(WK[vs],acck)):
                if w.max()<=0: continue
                val=(l0*w[0]+l1*w[1]+l2*w[2]).reshape(gx.shape)*ok.reshape(gx.shape)
                sub=A[lo[1]:hi[1],lo[0]:hi[0]]; np.maximum(sub,val,out=sub)
        if not src: continue
        col=np.median(np.array(src),0)
        px[...,:3]=px[...,:3]*(1-acc[...,None])+col*acc[...,None]
        px[...,:3]=px[...,:3]*(1-acck[...,None])+kcol*acck[...,None]
        print('leg paint side',sg,'colour',col.round(3),'pixels',int((acc>0.5).sum()))
    img.pixels[:]=px.ravel(); img.update(); img.pack()
clean_legs()
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb','.blend'))   # keep the painted skin in the work file too
# one GLB per closet item (armature + that piece), the base GLB with body and hands only, and the closet list
ARM.data.pose_position='POSE'
if ARM.animation_data: ARM.animation_data.action=None
for pb in ARM.pose.bones: pb.location=(0,0,0); pb.rotation_quaternion=(1,0,0,0); pb.scale=(1,1,1)
manifest=[]
ORDER={'hair':0,'top':1,'bottoms':2,'shoes':3}
for o in sorted(PHOTO+items,key=lambda o:(ORDER[o.name.split('__')[0]],0 if o in PHOTO else 1,o.name)):
    lay,opt=o.name.split('__'); fn=f'{AV}/{lay}__{opt}.glb'
    for x in bpy.data.objects: x.select_set(x is ARM or x is o)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUTDIR,fn),export_format='GLB',use_selection=True,export_extras=True,export_animations=False,export_image_format='JPEG',export_jpeg_quality=90)
    manifest.append({'layer':lay,'id':opt,'label':o.get('mf_label',opt),'file':fn,'default':bool(o.get('mf_default',False)),
                     'kind':'photo' if o in PHOTO else 'modelled','tris':sum(len(p.vertices)-2 for p in o.data.polygons)})
    print('item',fn,len(o.data.polygons))
for x in bpy.data.objects: x.select_set(x is ARM or x.name in ('body__base','hands__base'))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUTDIR,AV+'.glb'),export_format='GLB',use_selection=True,export_extras=True,export_animation_mode='ACTIONS',export_image_format='JPEG',export_jpeg_quality=92)
json.dump({'avatar':AV,'note':'Closet: every item is its own GLB on this avatar\'s rig (same bone names). Add an item: build it on the rig, export it with the armature, and list it here.','items':manifest},open(os.path.join(OUTDIR,AV+'.closet.json'),'w'),indent=1)
print('closet items',len(manifest))
