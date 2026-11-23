# Smooth skin weights through space (not along edges) around the shoulders and upper arms.
# Why: the image-to-3D mesh is many separate pieces (jacket, sleeves, cuffs). Edge-based weights let touching pieces get
# different weights, so they pull apart into torn shards when the arms rise. Averaging over a small ball in space makes
# pieces that touch move together, like cloth.
# usage: spatial_smooth.py -- in.blend out.blend [radius=0.022] [iters=10] [zmin=0.62] [zmax=1.0]
import bpy, sys, mathutils
argv=sys.argv[sys.argv.index("--")+1:]
src,out=argv[0],argv[1]
RAD=float(argv[2]) if len(argv)>2 else 0.022; IT=int(argv[3]) if len(argv)>3 else 10
ZMIN=float(argv[4]) if len(argv)>4 else 0.62; ZMAX=float(argv[5]) if len(argv)>5 else 1.0
bpy.ops.wm.open_mainfile(filepath=src)
ob=bpy.data.objects["geometry_0"]; vs=ob.data.vertices
gn={g.index:g.name for g in ob.vertex_groups}
W=[{gn[g.group]:g.weight for g in v.groups if g.weight>0} for v in vs]
UP=('upperarm','forearm','chest','spine','neck')
def inreg(i):
    v=vs[i]; w=W[i]
    if not (ZMIN<v.co.z<ZMAX): return False
    if any(k.startswith(('tail','thigh','shin','foot','hand')) for k in w): return False
    if w.get('head',0)>0.5: return False
    return any(k.startswith(UP) for k in w)
reg=[inreg(i) for i in range(len(vs))]
kd=mathutils.kdtree.KDTree(len(vs))
for i,v in enumerate(vs): kd.insert(v.co,i)
kd.balance()
NB=[[j for (_,j,_) in kd.find_range(vs[i].co,RAD)] if reg[i] else [] for i in range(len(vs))]
print("REGION",sum(reg))
for it in range(IT):
    NW=list(W)
    for i in range(len(vs)):
        if not reg[i] or len(NB[i])<2: continue
        acc={}
        for j in NB[i]:
            for k,x in W[j].items(): acc[k]=acc.get(k,0)+x
        n=len(NB[i]); avg={k:x/n for k,x in acc.items()}
        mix={k:0.5*W[i].get(k,0)+0.5*avg.get(k,0) for k in set(W[i])|set(avg)}
        # only upper-body bones may spread here
        mix={k:x for k,x in mix.items() if k.startswith(UP) or k=='head'}
        top=sorted(mix.items(),key=lambda kv:-kv[1])[:4]; s=sum(x for _,x in top)
        if s>0: NW[i]={k:x/s for k,x in top if x/s>0.01}
    W=NW
for g in ob.vertex_groups:
    idx=[i for i in range(len(vs)) if reg[i]]
    g.remove(idx)
for i in range(len(vs)):
    if not reg[i]: continue
    for k,x in W[i].items(): ob.vertex_groups[k].add([i],x,'REPLACE')
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SMOOTHED",sum(reg),"r",RAD,"it",IT)
