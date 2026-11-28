# Wardrobe options for the layered avatar: each option is a separate skinned mesh on the same rig.
import os; WORK=os.environ.get('MF_WORK','/tmp/mf_layers')  # private work folder (never committed)
import bpy, bmesh, sys, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from skimage import measure
A=sys.argv[sys.argv.index('--')+1:]
BASE,UBN,OUT=A[0],A[1],A[2]
bpy.ops.wm.open_mainfile(filepath=BASE)
ARM=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; ARM.data.pose_position='REST'
J=json.load(open(os.path.join(WORK,'joints.json')))
OB={o.name:o for o in bpy.data.objects if o.type=='MESH'}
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
# ---- high-tops: sneaker + ankle collar
coll=build('hightop_collar',(-0.26,-0.14,0.04),(0.26,0.14,0.25),[zcut(UBT,(0,0.3)),zcut(LEGT,(0,0.3)),SHOET],0.004,lambda P:np.maximum(0.06-P[:,2],P[:,2]-0.215),target=3000)
hs=OB['shoes__photo'].copy(); hs.data=OB['shoes__photo'].data.copy(); bpy.context.scene.collection.objects.link(hs)
for k in list(hs.keys()): del hs[k]
hs.vertex_groups.clear(); hs.modifiers.clear(); hs.parent=None
hu=[m for m in hs.data.materials if m.name.startswith('shoe_upper')][0]
coll.data.materials.append(hu)
bpy.ops.object.select_all(action='DESELECT'); hs.select_set(True); coll.select_set(True); bpy.context.view_layer.objects.active=hs; bpy.ops.object.join()
for i,m in enumerate(hs.data.materials):
    if m.name=='cohen_skin': hs.data.materials[i]=mat('sock',(30,28,30),0.9)
hs.name='shoes__hightops'; hs.data.name=hs.name; hs['mf_label']='High-top sneakers'
items.append(hs); HTT=tri_world([hs])
# ---- trousers: loose on the legs, snug at the waist (every top goes over it), over sneakers and high-tops
tg=lambda P:np.where(P[:,2]>0.60,0.004+0.009*np.clip((0.66-P[:,2])/0.06,0,1),0.013)
o=build('bottoms__trousers',(-0.27,-0.21,0.09),(0.27,0.21,0.76),[zcut(UBT,(0,0.8)),LEGT,zcut(SHOET,(0.1,0.3)),zcut(HTT,(0.1,0.3))],tg,lambda P:np.maximum(0.118-P[:,2],P[:,2]-0.745),target=10000)
o['mf_label']='Long trousers'; o.data.materials.append(mat('trousers',(45,62,98),0.85)); items.append(o)
TRT=tri_world([o])
# ---- boots: over the sneaker, the ankle and the trouser hem (trousers tuck in)
o=build('shoes__boots',(-0.27,-0.22,-0.01),(0.27,0.14,0.29),[zcut(UBT,(0,0.3)),zcut(LEGT,(0,0.3)),SHOET,zcut(TRT,(0,0.3))],0.005,lambda P:np.maximum(-0.002-P[:,2],P[:,2]-0.255),target=9000)
o['mf_label']='Boots'; m1=mat('boot_leather',(92,58,34),0.6); m2=mat('boot_sole',(28,24,22),0.9); o.data.materials.append(m1); o.data.materials.append(m2)
for p in o.data.polygons: p.material_index=1 if (o.matrix_world@p.center).z<0.028 else 0
items.append(o)
# ---- tops: over both bottoms options
TOPT=[zcut(UBT,(0.5,1.4)),zcut(SHORTT,(0.5,0.8)),zcut(TRT,(0.5,0.8))]
o=build('top__tshirt',(-0.36,-0.2,0.58),(0.36,0.22,1.32),TOPT,0.011,top_clip(smax_up=0.55*UPL),target=10000)
o['mf_label']='T-shirt'; o.data.materials.append(mat('tshirt',(235,235,232),0.85)); items.append(o)
o=build('top__longsleeve',(-0.50,-0.2,0.58),(0.50,0.22,1.32),TOPT+[HANDT],0.011,top_clip(smax_fore=0.93),target=12000)
o['mf_label']='Long-sleeve top'; o.data.materials.append(mat('longsleeve',(40,70,140),0.85)); items.append(o)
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
# buzz cut: hugs the scalp (scalp is ~0-12 mm inside the photo hair)
SCALPB=bvh_from([body],matfilter={'scalp'})
o=shell('hair__buzz',lambda co,dd:0.0)
bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
for v in bm.verts:
    loc,n,i,dd=SCALPB.find_nearest(v.co,0.05)
    if loc is not None: v.co=loc+(loc-hc).normalized()*0.0025
bm.transform(o.matrix_world.inverted()); bm.to_mesh(o.data); bm.free()
o['mf_label']='Buzz cut'; o.data.materials.append(mat('hair_buzz',(70,50,36),0.9)); items.append(o)
o=shell('hair__beanie',lambda co,dd:0.007+0.004*max(0,min(1,(1.40-co.z)/0.03)),zmin=1.365)
o['mf_label']='Beanie'; o.data.materials.append(mat('beanie',(170,40,40),0.95)); items.append(o)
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
def push_out(G, clear=0.004, rounds=2, cap=0.006):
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
            if need[i]>0 and corr[i]: v.co=v.co+(mi@corr[i][4]).normalized()*need[i]
        G.data.update(); print('pushed out',G.name,'round',rnd,int((need>1e-4).sum()),'verts, max mm',round(float(need.max())*1000,1))
for o in items:
    if o.name.split('__')[0] in ('top','bottoms'): push_out(o)
for x in list(bpy.data.objects):
    if x.type=='MESH' and '__' not in x.name: bpy.data.objects.remove(x)
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb','.blend'))
# wardrobe GLB: armature + options only
for x in bpy.data.objects: x.select_set(x is ARM or x in items)
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',use_selection=True,export_extras=True,export_animations=False)
print('wardrobe',[(o.name,len(o.data.polygons)) for o in items])
