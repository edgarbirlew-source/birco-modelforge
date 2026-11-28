# sample the outer envelope of the v16 shell as r(theta, z) around a section centre (0, YC), right half (x>=0)
import numpy as np, trimesh
d=np.load('../v16/s16h_cls.npz'); V,F=d['V'],d['F']
m=trimesh.Trimesh(V,F,process=False)
YC=0.55; zs=np.arange(-2.28,2.29,0.01); th=np.radians(np.arange(-90,90.01,1.0))  # -90 = straight down, +90 = straight up
R=np.full((len(zs),len(th)),np.nan)
for i,z in enumerate(zs):
    s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
    if s is None: continue
    segs=s.discrete if hasattr(s,'discrete') else []
    P=np.concatenate([np.asarray(p)[:,:2] for p in segs]) if len(segs) else None
    if P is None: continue
    # segments as consecutive point pairs
    A=np.concatenate([np.asarray(p)[:-1,:2] for p in segs]); B=np.concatenate([np.asarray(p)[1:,:2] for p in segs])
    c=np.array([0,YC]); dA=A-c; dB=B-c
    for j,t in enumerate(th):
        u=np.array([np.cos(t),np.sin(t)])          # x = cos, y = sin
        # ray c + s u vs segment A + w (B-A)
        e=B-A; den=u[0]*e[:,1]-u[1]*e[:,0]
        ok=np.abs(den)>1e-12
        w=np.where(ok,(u[0]*(-dA[:,1])-u[1]*(-dA[:,0]))/np.where(ok,den,1),-1)  # solve
        sp=np.where(ok,(e[:,0]*(-dA[:,1])-e[:,1]*(-dA[:,0]))/np.where(ok,den,1),-1)
        hit=ok&(w>=0)&(w<=1)&(sp>0)
        if hit.any(): R[i,j]=sp[hit].max()
np.savez('rth.npz',R=R,zs=zs,th=th,YC=YC)
print(np.isnan(R).mean())
