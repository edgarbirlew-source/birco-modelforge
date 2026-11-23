# Build Recon armature (game bone names), skin weights via heat on a voxel proxy, region cleanup.
import bpy, sys, bmesh, mathutils
from mathutils import Vector
argv=sys.argv[sys.argv.index("--")+1:]
src,out=argv[0],argv[1]
bpy.ops.wm.open_mainfile(filepath=src)
ob=bpy.data.objects["geometry_0"]
V=Vector
J={ # joint positions, Blender coords (model faces -Y, its right is -X), metres, H=1.37
 'hips':(V((0,0.01,0.50)),V((0,0.01,0.62))),
 'spine':(V((0,0.01,0.62)),V((0,0.0,0.77))),
 'chest':(V((0,0.0,0.77)),V((0,0.0,0.95))),
 'neck':(V((0,0.0,0.95)),V((0,-0.01,1.02))),
 'head':(V((0,-0.01,1.02)),V((0,-0.01,1.30))),
}
for s,sx in (('L',1),('R',-1)):
    J['upperarm.'+s]=(V((sx*0.20,0.0,0.85)),V((sx*0.275,0.03,0.70)))
    J['forearm.'+s]=(V((sx*0.275,0.03,0.70)),V((sx*0.29,-0.03,0.565)))
    J['hand.'+s]=(V((sx*0.29,-0.03,0.565)),V((sx*0.295,-0.05,0.43)))
    J['thigh.'+s]=(V((sx*0.11,0.0,0.50)),V((sx*0.125,-0.012,0.30)))
    J['shin.'+s]=(V((sx*0.125,-0.012,0.30)),V((sx*(0.14 if s=='L' else 0.15),0.02,0.12)))
    J['foot.'+s]=(J['shin.'+s][1],V((sx*(0.165 if s=='L' else 0.185),-0.16,0.035)))
J['tail1']=(V((0.02,0.11,0.47)),V((0.035,0.31,0.28)))
J['tail2']=(J['tail1'][1],V((0.12,0.44,0.10)))
J['tail3']=(J['tail2'][1],V((0.36,0.37,0.20)))
PARENT={'spine':'hips','chest':'spine','neck':'chest','head':'neck','tail1':'hips','tail2':'tail1','tail3':'tail2'}
for s in 'LR':
    PARENT.update({'upperarm.'+s:'chest','forearm.'+s:'upperarm.'+s,'hand.'+s:'forearm.'+s,'thigh.'+s:'hips','shin.'+s:'thigh.'+s,'foot.'+s:'shin.'+s})
CONN={'spine','chest','forearm.L','forearm.R','hand.L','hand.R','shin.L','shin.R','foot.L','foot.R','tail2','tail3','head'}
ad=bpy.data.armatures.new("recon_rig"); arm=bpy.data.objects.new("recon_rig",ad); bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
order=['hips','spine','chest','neck','head','upperarm.L','forearm.L','hand.L','upperarm.R','forearm.R','hand.R','thigh.L','shin.L','foot.L','thigh.R','shin.R','foot.R','tail1','tail2','tail3']
for n in order:
    e=ad.edit_bones.new(n); e.head,e.tail=J[n]
    e.align_roll(V((0,-1,0)) if n not in('foot.L','foot.R') else V((0,0,1)))
for n in order:
    if n in PARENT:
        e=ad.edit_bones[n]; e.parent=ad.edit_bones[PARENT[n]]; e.use_connect=(n in CONN)
bpy.ops.object.mode_set(mode='OBJECT')
# --- proxy for heat weights
bpy.ops.object.select_all(action='DESELECT')
px=ob.copy(); px.data=ob.data.copy(); px.name="proxy"; bpy.context.scene.collection.objects.link(px)
m=px.modifiers.new("rm",'REMESH'); m.mode='VOXEL'; m.voxel_size=0.006
bpy.context.view_layer.objects.active=px; px.select_set(True); bpy.ops.object.modifier_apply(modifier="rm")
print("PROXY verts",len(px.data.vertices))
px.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
print("PROXY groups",len(px.vertex_groups))
# --- transfer to real mesh
for n in order: ob.vertex_groups.new(name=n)
dt=ob.modifiers.new("dt",'DATA_TRANSFER'); dt.object=px; dt.use_vert_data=True; dt.data_types_verts={'VGROUP_WEIGHTS'}
dt.vert_mapping='POLYINTERP_NEAREST'; dt.layers_vgroup_select_src='ALL'; dt.layers_vgroup_select_dst='NAME'
bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=ob; ob.select_set(True)
bpy.ops.object.modifier_apply(modifier="dt")
bpy.data.objects.remove(px)
# --- region cleanup
def segdist(p,a,b):
    ab=b-a; t=max(0,min(1,(p-a).dot(ab)/ab.length_squared)); return (p-(a+ab*t)).length,t
gi={g.name:g.index for g in ob.vertex_groups}; gn={i:n for n,i in gi.items()}
ARM={s:['upperarm.'+s,'forearm.'+s,'hand.'+s] for s in 'LR'}
TAIL=['tail1','tail2','tail3']
stats={'tail':0,'armonly':0,'noarm':0}
# UV islands -> decide per island (below elbow height) whether it is part of an arm
bm=bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
island=[-1]*len(bm.verts); k=0
for v0 in bm.verts:
    if island[v0.index]>=0: continue
    st=[v0]; island[v0.index]=k
    while st:
        a=st.pop()
        for e in a.link_edges:
            b=e.other_vert(a)
            if island[b.index]<0: island[b.index]=k; st.append(b)
    k+=1
def armdist(p,side):
    return min(segdist(p,*J[n])[0] for n in ('forearm.'+side,'hand.'+side))
low={};inside={}
for v in ob.data.vertices:
    if v.co.z<0.70:
        i=island[v.index]; side='L' if v.co.x>0 else 'R'
        low[i]=low.get(i,0)+1
        if armdist(v.co,side)<0.065: inside[i]=inside.get(i,0)+1
ARMISL={i for i in low if inside.get(i,0)/low[i]>0.4}
for i in sorted(low):
    r=inside.get(i,0)/low[i]
    if r>0.05: print("ISL",i,low[i],round(r,2))
print("ARM ISLANDS",len(ARMISL),"of",k)
for v in ob.data.vertices:
    p=v.co; w={gn[g.group]:g.weight for g in v.groups if g.weight>1e-4}
    best=min(order,key=lambda n:segdist(p,*J[n])[0])
    side='L' if p.x>0 else 'R'
    if p.y>0.09 and p.z<0.52 and best in TAIL and island[v.index] not in ARMISL:
        d={n:segdist(p,*J[n])[0] for n in TAIL+['hips']}
        w={n:1.0/(d[n]**4+1e-9) for n in d}
        if best!='tail1': w.pop('hips')
        stats['tail']+=1
    else:
        for n in TAIL: w.pop(n,None)
        if p.z<0.70 and island[v.index] in ARMISL:
            w={n:x for n,x in w.items() if n in ARM[side]}
            if not w: w={'hand.'+side if p.z<0.565 else 'forearm.'+side:1.0}
            stats['armonly']+=1
        elif p.z<0.70:
            w={n:x for n,x in w.items() if n not in ARM['L']+ARM['R']}
            stats['noarm']+=1
        if not w:
            cand=[n for n in order if n not in TAIL and not (p.z<0.70 and n in ARM['L']+ARM['R'])]
            w={min(cand,key=lambda n:segdist(p,*J[n])[0]):1.0}
    # keep top 4, normalise
    items=sorted(w.items(),key=lambda kv:-kv[1])[:4]; s=sum(x for _,x in items)
    for g in list(v.groups): ob.vertex_groups[g.group].remove([v.index])
    for n,x in items:
        if x/s>0.01: ob.vertex_groups[gi[n]].add([v.index],x/s,'REPLACE')
print("STATS",stats)
ob.parent=arm; am=ob.modifiers.new("Armature",'ARMATURE'); am.object=arm
bpy.ops.wm.save_as_mainfile(filepath=out)
