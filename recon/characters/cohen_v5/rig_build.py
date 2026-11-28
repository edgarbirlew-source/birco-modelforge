# Blender: import A-posed static parts, build cohen_avatar_rig (Season 1 humanoid bone names), procedural skin weights, save .blend
import bpy, sys, json, numpy as np
from mathutils import Vector as V
argv=sys.argv[sys.argv.index("--")+1:]
src,jfile,out=argv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
Jg=json.load(open(jfile))
def bl(p): return V((p[0],-p[2],p[1]))
J={k:(bl(a),bl(b)) for k,(a,b) in Jg.items()}
ORDER=['hips','spine','chest','neck','head','upperarm.L','forearm.L','hand.L','upperarm.R','forearm.R','hand.R','thigh.L','shin.L','foot.L','thigh.R','shin.R','foot.R']
PARENT={'spine':'hips','chest':'spine','neck':'chest','head':'neck'}
for s in 'LR': PARENT.update({'upperarm.'+s:'chest','forearm.'+s:'upperarm.'+s,'hand.'+s:'forearm.'+s,'thigh.'+s:'hips','shin.'+s:'thigh.'+s,'foot.'+s:'shin.'+s})
FING=[k for k in Jg if k[:-2].rstrip('123') in ('thumb','index','middle','ring','pinky')]
ORDER=ORDER+FING
for k in FING:
    nm,sd=k[:-2],k[-1]; num=int(nm[-1]); base=nm[:-1]
    PARENT[k]='hand.'+sd if num==1 else '%s%d.%s'%(base,num-1,sd)
CONN={'spine','chest','neck','head','forearm.L','forearm.R','hand.L','hand.R','shin.L','shin.R','foot.L','foot.R'}
ad=bpy.data.armatures.new("cohen_avatar_rig"); arm=bpy.data.objects.new("cohen_avatar_rig",ad); bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
for n in ORDER:
    e=ad.edit_bones.new(n); e.head,e.tail=J[n]; e.align_roll(V((0,-1,0)) if not n.startswith('foot') else V((0,0,1)))
for n in ORDER:
    if n in PARENT: e=ad.edit_bones[n]; e.parent=ad.edit_bones[PARENT[n]]; e.use_connect=(n in CONN)
bpy.ops.object.mode_set(mode='OBJECT')
def ss(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def seg_t(P,a,b):
    a=np.array(a); b=np.array(b); ab=b-a; return np.clip(((P-a)@ab)/(ab@ab),0,1)
meshes=[o for o in bpy.data.objects if o.type=='MESH']
for ob in meshes:
    # apply object transform so vertex coords are world (Blender) coords
    ob.data.transform(ob.matrix_world); ob.matrix_world.identity()
    import bmesh
    bm=bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6); bm.to_mesh(ob.data); bm.free()
    for pp in ob.data.polygons: pp.use_smooth=True
    n=len(ob.data.vertices); co=np.zeros(n*3); ob.data.vertices.foreach_get('co',co); B=co.reshape(-1,3)
    P=np.stack([B[:,0],B[:,2],-B[:,1]],1)   # back to glTF coords: x, y-up, z-forward
    W={}
    name=ob.name
    if name.startswith('hand_'):
        s_=name[-1]; segs=['hand.'+s_]+[k for k in FING if k.endswith('.'+s_)]
        D_=np.stack([np.linalg.norm(P-(np.array(Jg[b][0])+np.clip(((P-np.array(Jg[b][0]))@(np.array(Jg[b][1])-np.array(Jg[b][0])))/max(1e-9,np.sum((np.array(Jg[b][1])-np.array(Jg[b][0]))**2)),0,1)[:,None]*(np.array(Jg[b][1])-np.array(Jg[b][0]))),axis=1) for b in segs],1)
        D_[:,0]+=0.004   # prefer finger bones near the fingers
        E=np.exp(-((D_-D_.min(1,keepdims=True))/0.0035)**2); E/=E.sum(1,keepdims=True)
        for i,b in enumerate(segs): W[b]=E[:,i]
        mat=bpy.data.materials.get('hand_skin')
        if mat is None:
          mat=bpy.data.materials.new('hand_skin'); mat.use_nodes=True; nt=mat.node_tree; bsdf=nt.nodes['Principled BSDF']
          ca=nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name=ob.data.color_attributes[0].name if len(ob.data.color_attributes) else 'Color'
          nt.links.new(ca.outputs['Color'],bsdf.inputs['Base Color']); bsdf.inputs['Metallic'].default_value=0.0; bsdf.inputs['Roughness'].default_value=0.7
        ob.data.materials.clear(); ob.data.materials.append(mat)
    elif name.startswith('sleeve_'):
        s=name[-1]; sh,el=Jg['upperarm.'+s]; wr=Jg['forearm.'+s][1]
        ab=np.array(el)-np.array(sh); L1=np.linalg.norm(ab); t1=(P-np.array(sh))@ab/L1
        wf=ss((t1-(L1-0.04))/0.08); W['upperarm.'+s]=1-wf; W['forearm.'+s]=wf
    elif name.startswith('shoe_'):
        side=np.where(P[:,0]>0,'L','R'); W['foot.L']=(side=='L')*1.0; W['foot.R']=(side=='R')*1.0
    else:  # body
        y=P[:,1]; x=P[:,0]; z=P[:,2]
        def band(lo,hi,h=0.035): return ss((y-(lo-h))/(2*h))*(1-ss((y-(hi-h))/(2*h)))
        legs=1-ss((y-0.60)/0.16)       # 1 below 0.60, 0 above 0.76
        wl=ss((x+0.025)/0.05)          # left-ness
        hoodback=(z<-0.08)&(y<1.36)
        head=ss((y-1.25)/0.05)*np.where(hoodback,0.0,1.0)
        neck=band(1.19,1.27,0.03)*(1-head)
        chest=band(0.99,1.19)*(1-head); chest=np.where(hoodback&(y>1.15),1-neck,chest)
        spine=band(0.85,0.99); hips=band(0.0,0.85)
        tor=np.stack([hips,spine,chest,neck,head],1); tor/=np.maximum(tor.sum(1,keepdims=True),1e-6); tor*=(1-legs)[:,None]
        for k,nm in enumerate(['hips','spine','chest','neck','head']): W[nm]=tor[:,k]
        knee=ss((y-0.37)/0.08)   # 1 above knee
        foot=1-ss((y-0.09)/0.04)
        for s,ws in (('L',wl),('R',1-wl)):
            W['thigh.'+s]=legs*ws*knee; W['shin.'+s]=legs*ws*(1-knee)*(1-foot); W['foot.'+s]=legs*ws*(1-knee)*foot
    # smooth body weights over edges
    if name=='body':
        e=np.zeros(len(ob.data.edges)*2,int); ob.data.edges.foreach_get('vertices',e); e=e.reshape(-1,2)
        import scipy.sparse as sp
        A=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr()
        Dg=np.asarray(A.sum(1)).ravel(); M=sp.diags(1/np.maximum(Dg,1))@A
        keys=list(W); Wm=np.stack([W[k] for k in keys],1)
        for _ in range(8): Wm=0.5*Wm+0.5*(M@Wm)
        Wm/=np.maximum(Wm.sum(1,keepdims=True),1e-6); W={k:Wm[:,i] for i,k in enumerate(keys)}
    for k,w in W.items():
        vg=ob.vertex_groups.get(k) or ob.vertex_groups.new(name=k)
        idx=np.nonzero(w>0.002)[0]
        for i in idx: vg.add([int(i)],float(w[i]),'REPLACE')
# every other part gets a white colour attribute of the same name, so the joined mesh multiplies by 1 outside the hands
cname=None
for o in meshes:
    if o.name.startswith('hand_') and len(o.data.color_attributes): cname=o.data.color_attributes[0].name; dom=o.data.color_attributes[0].domain; typ=o.data.color_attributes[0].data_type
if cname:
    for o in meshes:
        if not o.name.startswith('hand_'):
            for a in list(o.data.color_attributes): o.data.color_attributes.remove(a)
            a=o.data.color_attributes.new(cname,typ,dom); vals=np.ones(len(a.data)*4,np.float32); a.data.foreach_set('color',vals)
# join into geometry_0
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
body=[o for o in meshes if o.name=='body'][0]; bpy.context.view_layer.objects.active=body
bpy.ops.object.join(); body.name='geometry_0'; body.data.name='geometry_0'
for p in body.data.polygons: p.use_smooth=True
for o in [o for o in bpy.data.objects if o.type=='EMPTY']: bpy.data.objects.remove(o)
body.parent=arm; md=body.modifiers.new('Armature','ARMATURE'); md.object=arm
print('faces',len(body.data.polygons),'groups',[g.name for g in body.vertex_groups])
bpy.ops.wm.save_as_mainfile(filepath=out)
