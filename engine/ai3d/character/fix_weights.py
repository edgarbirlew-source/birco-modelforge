# 1) small belt-level accessory pieces -> rigid to hips; 2) thigh weights fade out above the hip joint (jacket hems, belt)
# usage: fix_weights.py -- in.blend out.blend
import bpy,sys,bmesh
from mathutils import Vector as V
argv=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=argv[0])
ob=bpy.data.objects["geometry_0"]; me=ob.data
VG={g.name:g for g in ob.vertex_groups}; NAME={g.index:g.name for g in ob.vertex_groups}
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
pid=[-1]*len(bm.verts); pcs=[]
for v in bm.verts:
    if pid[v.index]>=0: continue
    st=[v]; pid[v.index]=len(pcs); comp=[]
    while st:
        x=st.pop(); comp.append(x.index)
        for e in x.link_edges:
            y=e.other_vert(x)
            if pid[y.index]<0: pid[y.index]=len(pcs); st.append(y)
    pcs.append(comp)
def wts(i): return {NAME[g.group]:g.weight for g in me.vertices[i].groups if g.weight>0}
def setw(i,d):
    for n in list(VG):
        if n in d: VG[n].add([i],d[n],'REPLACE')
        else: VG[n].remove([i])
rig=0
for k,c in enumerate(pcs):
    co=[me.vertices[i].co for i in c]
    mn=V((min(p.x for p in co),min(p.y for p in co),min(p.z for p in co))); mx=V((max(p.x for p in co),max(p.y for p in co),max(p.z for p in co)))
    ctr=sum(co,V())/len(co); size=max(mx-mn)
    acc={}
    for i in c:
        for n,w in wts(i).items(): acc[n]=acc.get(n,0)+w
    if any(n.startswith('tail') for n in acc if acc[n]/len(c)>0.3): continue
    if len(c)<=400 and size<0.17 and 0.50<=ctr.z<=0.76 and abs(ctr.x)<0.27:
        for i in c: setw(i,{'hips':1.0})
        rig+=1; print("RIGID pc%d n=%d ctr=(%.3f,%.3f,%.3f) was %s"%(k,len(c),*ctr,sorted(((n,round(w/len(c),2)) for n,w in acc.items()),key=lambda t:-t[1])[:3]))
fade=0
for v in me.vertices:
    z=v.co.z
    if z<=0.50: continue
    f=max(0.0,min(1.0,(0.58-z)/0.08))
    d=wts(v.index); moved=0
    for n in list(d):
        if n.startswith('thigh') or n.startswith('shin'):
            nw=d[n]*f; moved+=d[n]-nw; d[n]=nw
    if moved>1e-4:
        d['hips']=d.get('hips',0)+moved; d={n:w for n,w in d.items() if w>1e-4}
        s=sum(d.values()); d={n:w/s for n,w in d.items()}; setw(v.index,d); fade+=1
print("RIGID pieces",rig,"faded verts",fade)
bpy.ops.wm.save_as_mainfile(filepath=argv[1])
