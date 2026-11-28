import numpy as np
d=np.load('v5.npz'); V,F,mat=d['V'],d['F'],d['mat']; C=V[F].mean(1); cls=np.load('cls.npy').copy()
x,y,z=C.T
def fit_boundary(sel,up,lo,cx,cy,nb=48,sm=3):
    th=np.arctan2(y[sel]-cy,x[sel]-cx); bi=((th+np.pi)/(2*np.pi)*nb).astype(int)%nb
    zz=z[sel]; isup=(cls[sel]==up); h=np.zeros(nb)
    for k in range(nb):
        m=bi==k
        if m.sum()<5: h[k]=np.nan; continue
        cand=np.sort(zz[m]); best=None
        for t in np.linspace(cand.min(),cand.max(),60):
            err=((zz[m]>t)!=isup[m]).sum()
            if best is None or err<best[0]: best=(err,t)
        h[k]=best[1]
    ok=~np.isnan(h); h[~ok]=np.interp(np.where(~ok)[0],np.where(ok)[0],h[ok])
    # circular median+mean smooth
    hh=np.concatenate([h,h,h]); 
    hm=np.array([np.median(hh[nb+i-sm:nb+i+sm+1]) for i in range(nb)])
    hh=np.concatenate([hm,hm,hm]); hs=np.array([hh[nb+i-sm:nb+i+sm+1].mean() for i in range(nb)])
    # continuous interpolation
    tc=(np.arange(nb)+0.5)/nb*2*np.pi-np.pi
    thf=np.arctan2(y[sel]-cy,x[sel]-cx)
    hv=np.interp(thf,np.concatenate([tc-2*np.pi,tc,tc+2*np.pi]),np.concatenate([hs,hs,hs]))
    out=np.where(zz>hv,up,lo); cls[np.where(sel)[0]]=out
    return hs
SK=mat==0
# head centre
hm=SK&(z>1.3); hcx,hcy=x[hm].mean(),y[hm].mean()
# neck zone: radius rule first
nk=SK&(z>1.12)&(z<1.34); ncx,ncy=x[SK&(z>1.22)&(z<1.26)&(cls==0)].mean(),y[SK&(z>1.22)&(z<1.26)&(cls==0)].mean()
rad=np.hypot(x-ncx,y-ncy)
print('neck centre',ncx,ncy, 'head',hcx,hcy)
# neck radius from skin faces at z 1.22-1.26
rn=np.percentile(rad[SK&(z>1.21)&(z<1.25)&(cls==0)],60); print('neck r',rn)
chin=(y<ncy-0.05)&(z>1.235)
cls[nk&(z<1.30)&(rad>rn+0.02)&(cls!=1)&~chin]=2

inner=nk&(rad<=rn+0.02)&(z<1.30)&(cls!=1)
cls[inner&np.isin(cls,[0,2])]=np.where(cls[inner&np.isin(cls,[0,2])]==1,1,cls[inner&np.isin(cls,[0,2])])
hs=fit_boundary(inner&np.isin(cls,[0,2]),0,2,ncx,ncy); print('collar',hs.round(3))
cls[nk&(z<1.262)&(rad>rn+0.008)&(cls==0)&~chin]=2
rn2=np.percentile(rad[SK&(z>1.24)&(z<1.26)&(cls==0)],50)
cls[nk&(z<1.245)&(rad>rn2+0.004)&(cls==0)&~chin]=2
cls[nk&(z<1.222)&(cls==0)&~chin]=2
print('rn2',rn2)
_N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); _N/=np.linalg.norm(_N,axis=1)[:,None]+1e-12
_r=np.hypot(x,y-0.02); flap=SK&(cls==0)&~((y<-0.03)&(np.abs(x)<0.045))&(((z<1.272)&((_r>0.076)|(_N[:,2]>0.35)))|((z<1.295)&(_r>0.083)))
cls[flap]=2; print('flap',flap.sum())
# hair vs skin on head (z>1.24, exclude top class)
hz=SK&(z>1.24)&np.isin(cls,[0,1])&(rad<0.2)
hs=fit_boundary(hz,1,0,hcx,hcy,nb=64,sm=2)
# robust: clip hairline height, refit assignment with clipped curve
hs=np.minimum(hs,1.415); nb=64
tc=(np.arange(nb)+0.5)/nb*2*np.pi-np.pi
hh=np.concatenate([hs,hs,hs]); hs=np.array([hh[nb+i-3:nb+i+4].mean() for i in range(nb)])
th=np.arctan2(y[hz]-hcy,x[hz]-hcx); hv=np.interp(th,np.concatenate([tc-2*np.pi,tc,tc+2*np.pi]),np.concatenate([hs,hs,hs]))
cls[np.where(hz)[0]]=np.where(z[hz]>hv,1,0); print('hairline',hs.round(3))
# legs
for sx in (1,-1):
    lg=SK&(z>0.3)&(z<0.72)&(x*sx>0.02)&np.isin(cls,[3,4,2])&~((z>0.62)&(cls==2))
    lcx=np.median(x[lg&(z<0.4)]); lcy=np.median(y[lg&(z<0.4)])
    hs=fit_boundary(lg&np.isin(cls,[3,4]),3,4,lcx,lcy,nb=36,sm=2); print('hem',sx,hs.round(3))
    hemz=hs.max()
    rl=np.hypot(x-lcx,y-lcy); lr=np.percentile(rl[lg&(z<0.42)&(z>0.38)],70)
    cls[lg&(z<hemz+0.03)&(z>hs.min()-0.02)&(rl>lr+0.025)]=3
    cls[SK&(x*sx>0.0)&(cls==4)&(z>hemz+0.012)]=3
    ak=SK&(z<0.3)&(x*sx>0.02)&np.isin(cls,[4,5])
    hs=fit_boundary(ak,4,5,lcx,lcy,nb=24,sm=2); print('sock',sx,hs.round(3))
cls[SK&np.isin(cls,[0,4])&(z>0.62)&(z<1.15)]=2
tz=SK&(z>0.58)&(z<0.78)&np.isin(cls,[2,3])&(np.abs(x)<0.25)
hs=fit_boundary(tz,2,3,0.0,0.0,nb=48,sm=3); print('waist',hs.round(3))
cls[SK&(cls==0)&(z<0.62)]=4
np.save('cls2.npy',cls)
pal=np.array([[230,180,150],[120,70,30],[140,140,160],[30,30,90],[240,140,110],[200,0,200],[255,220,0],[0,160,0]],np.uint8)
np.savez('vis.npz',V=V,F=F,FC=pal[cls]); print(np.bincount(cls))
