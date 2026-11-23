# Final weight pass for the upper body: no arm weights on the head/cheek fur above the shoulders, then Laplacian-smooth the
# shoulder/neck weights (rigid 1/0 weights tear the jacket at the shoulders). Legs, hips and tail are left alone.
# usage: weights_smooth.py -- in.blend out.blend [iters=6] [zmin=0.70]
import bpy, sys
argv=sys.argv[sys.argv.index("--")+1:]
src,out=argv[0],argv[1]; IT=int(argv[2]) if len(argv)>2 else 6; ZMIN=float(argv[3]) if len(argv)>3 else 0.70
bpy.ops.wm.open_mainfile(filepath=src)
ob=bpy.data.objects["geometry_0"]; vs=ob.data.vertices
gi={g.name:g.index for g in ob.vertex_groups}; gn={i:n for n,i in gi.items()}
ARMB=('upperarm','forearm','hand')
W=[{gn[g.group]:g.weight for g in v.groups} for v in vs]
n=0
for v in vs:
    w=W[v.index]
    if v.co.z<0.985 or not any(k.startswith(ARMB) for k in w): continue
    for k in [k for k in w if k.startswith(ARMB)]: w.pop(k)
    if sum(w.values())<0.05: W[v.index]={'head' if v.co.z>1.02 else 'neck':1.0}
    n+=1
print("HEADFIX",n)
SM={'upperarm.L','upperarm.R','chest','neck','spine','head'}
region=[v.co.z>ZMIN and not any(k.startswith(('tail','thigh','hips')) for k in W[v.index]) and any(k in SM for k in W[v.index]) for v in vs]
nb=[[] for _ in vs]
for e in ob.data.edges:
    a,b=e.vertices; nb[a].append(b); nb[b].append(a)
for it in range(IT):
    NW=list(W)
    for i in range(len(vs)):
        if not region[i] or not nb[i]: continue
        acc={}
        for j in nb[i]:
            for k,x in W[j].items():
                if k in SM: acc[k]=acc.get(k,0)+x/len(nb[i])
        mine={k:x for k,x in W[i].items() if k in SM}; rest={k:x for k,x in W[i].items() if k not in SM}
        tot_sm=sum(mine.values())
        mix={k:0.5*mine.get(k,0)+0.5*acc.get(k,0) for k in set(mine)|set(acc)}
        s=sum(mix.values()) or 1
        new={k:x*tot_sm/s for k,x in mix.items()}; new.update(rest); NW[i]=new
    W=NW
for v in vs:
    items=sorted(W[v.index].items(),key=lambda kv:-kv[1])[:4]; t=sum(x for _,x in items) or 1
    for g in list(v.groups): ob.vertex_groups[g.group].remove([v.index])
    for k,x in items:
        if x/t>0.01: ob.vertex_groups[gi[k]].add([v.index],x/t,'REPLACE')
print("SMOOTHED region verts",sum(region))
bpy.ops.wm.save_as_mainfile(filepath=out)
