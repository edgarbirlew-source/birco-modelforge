# v21: tail3 left hairline slits in the skin along the rear panel's side edges (x = +-0.73): small boundary loops (< MAXN verts)
# there. Each is closed with a constrained Delaunay fill of the loop (in its best-fit plane), wound like its neighbours.
import numpy as np, sys, triangle as tr
s=np.load(sys.argv[1]); V,F,c=s['V'],s['F'],s['cls']; MAXN=int(sys.argv[3]) if len(sys.argv)>3 else 60
E=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]; key=np.sort(E,1); u,inv,cnt=np.unique(key,axis=0,return_inverse=True,return_counts=True)
bd=E[cnt[inv]==1]                                     # directed boundary edges (face winding)
nxt={a:b for a,b in bd}; seen=set(); add=[]; addc=[]
for a0 in list(nxt):
    if a0 in seen: continue
    loop=[a0]; seen.add(a0); a=nxt[a0]
    while a!=a0 and a in nxt and a not in seen and len(loop)<5000: loop.append(a); seen.add(a); a=nxt[a]
    if a!=a0 or len(loop)>MAXN or len(loop)<3: continue
    P=V[loop]
    if not (np.all(np.abs(np.abs(P[:,0])-0.73)<0.006) and P[:,2].min()>1.8 and P[:,1].max()<0.75): continue
    cen=P.mean(0); _,_,vt=np.linalg.svd(P-cen); uv=(P-cen)@vt[:2].T
    n=len(loop); seg=np.c_[np.arange(n),(np.arange(n)+1)%n]
    try: T=tr.triangulate({'vertices':uv,'segments':seg},'p')
    except Exception as e: print('skip',e); continue
    if len(T['vertices'])!=n: print('skip: steiner pts'); continue
    t=T['triangles']
    # boundary edge a->b belongs to an existing face with that direction; the fill must use b->a
    fl=np.array(loop)[t]
    dirs={(fl[i,k],fl[i,(k+1)%3]) for i in range(len(fl)) for k in range(3)}
    if (loop[0],loop[1]) in dirs: fl=fl[:,::-1]
    add.append(fl); addc.append(np.full(len(fl),0))
    print('filled slit',n,'verts',len(fl),'tris, y %.3f-%.3f'%(P[:,1].min(),P[:,1].max()))
F2=np.r_[F,*add] if add else F; c2=np.r_[c,*addc] if add else c
E=np.sort(np.r_[F2[:,[0,1]],F2[:,[1,2]],F2[:,[2,0]]],1); u,cnt=np.unique(E,axis=0,return_counts=True); print('non-manifold',int((cnt>2).sum()))
np.savez(sys.argv[2],V=V,F=F2,cls=c2)
