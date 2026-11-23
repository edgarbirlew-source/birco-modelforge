# Diagnose/fix: torso (jacket) vertices between the hem and the armpit that follow the upper arm and flare out when the arm is raised.
# usage: upperarm_islands.py -- in.blend out.blend [apply]
import bpy, sys, bmesh
from mathutils import Vector as V
argv=sys.argv[sys.argv.index("--")+1:]
src,out=argv[0],argv[1]; apply=len(argv)>2
bpy.ops.wm.open_mainfile(filepath=src)
ob=bpy.data.objects["geometry_0"]; arm=bpy.data.objects["recon_rig"]
J={b.name:(b.head_local.copy(),b.tail_local.copy()) for b in arm.data.bones}
def segdist(p,a,b):
    ab=b-a; t=max(0,min(1,(p-a).dot(ab)/ab.length_squared)); return (p-(a+ab*t)).length
bm=bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
isl=[-1]*len(bm.verts); k=0
for v0 in bm.verts:
    if isl[v0.index]>=0: continue
    st=[v0]; isl[v0.index]=k
    while st:
        a=st.pop()
        for e in a.link_edges:
            b=e.other_vert(a)
            if isl[b.index]<0: isl[b.index]=k; st.append(b)
    k+=1
gi={g.name:g.index for g in ob.vertex_groups}; gn={i:n for n,i in gi.items()}
band={};near={};uaw={}
for v in ob.data.vertices:
    p=v.co
    if 0.66<p.z<0.88:
        s='L' if p.x>0 else 'R'; i=isl[v.index]
        band[i]=band.get(i,0)+1
        if segdist(p,*J['upperarm.'+s])<0.075: near[i]=near.get(i,0)+1
        w=sum(g.weight for g in v.groups if gn[g.group].startswith('upperarm'))
        uaw[i]=uaw.get(i,0)+w
SLEEVE=set()
for i in sorted(band,key=lambda i:-uaw[i])[:25]:
    r=near.get(i,0)/band[i]
    print("ISL",i,"n",band[i],"near",round(r,2),"ua_w",round(uaw[i],1))
    if r>0.5: SLEEVE.add(i)
print("SLEEVE",sorted(SLEEVE))
if apply:
    ss=lambda x:(lambda y:y*y*(3-2*y))(max(0.0,min(1.0,x)))
    n=0
    for v in ob.data.vertices:
        p=v.co
        if p.z>=0.88 or p.z<=0.60 or isl[v.index] in SLEEVE: continue
        s='L' if p.x>0 else 'R'
        if segdist(p,*J['upperarm.'+s])<0.05: continue   # clearly on the arm itself
        w={gn[g.group]:g.weight for g in v.groups}
        ua=[x for x in w if x.startswith('upperarm') or x.startswith('forearm') or x.startswith('hand')]
        if not ua: continue
        f=ss((p.z-0.76)/(0.88-0.76))   # 0 below 0.76 (no arm pull), 1 at the armpit
        for x in ua: w[x]*=f
        tot=sum(w.values())
        if tot<1e-6: w={'chest':1.0}; tot=1
        for g in list(v.groups): ob.vertex_groups[g.group].remove([v.index])
        for x,val in w.items():
            if val/tot>0.01: ob.vertex_groups[gi[x]].add([v.index],val/tot,'REPLACE')
        n+=1
    print("REWEIGHTED",n)
    bpy.ops.wm.save_as_mainfile(filepath=out)
