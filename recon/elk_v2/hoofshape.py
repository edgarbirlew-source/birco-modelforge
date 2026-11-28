"""Shape each leg end of the elk into a cloven hoof by moving the body's own vertices (no separate parts):
flare toward a flat sole about 11 cm long and 9 cm wide (bull elk track ~4-4.5 in long), a pointed toe, a vertical cleft
between the two toes at the front, and two small dewclaw bumps on the back of the pastern. Also returns, for any point,
how much it belongs to a hoof (for colouring) and to a dewclaw."""
import numpy as np
from hooves import fit, TIPS, GROUND
SOLE_L, SOLE_W, HH = 0.092, 0.074, 0.052     # raw units (x1.204 = metres): 11.1 cm, 8.9 cm, 6.3 cm
def frames(V):
    out=[]
    for name,tip in TIPS.items():
        a,r,end=fit(V,np.array(tip)); planted=tip[1]<-0.79
        down=np.array([0,-1.0,0]); ax=a if not planted else (0.3*a+0.7*down)/np.linalg.norm(0.3*a+0.7*down)
        f=np.array([1.0,0,0]); f=f-np.dot(f,ax)*ax; f/=np.linalg.norm(f); s=np.cross(ax,f)
        rel=V-end; h=-(rel@ax); u=rel@f; v=rel@s; rad=np.hypot(u,v)
        near=(h>-0.01)&(h<0.03)&(rad<0.06)
        uc,vc=np.median(u[near]),np.median(v[near])
        sec=(h>0.005)&(h<0.02)&(rad<0.06); L0=np.ptp(u[sec]); W0=np.ptp(v[sec])
        out.append(dict(name=name,ax=ax,f=f,s=s,end=end,uc=uc,vc=vc,L0=L0,W0=W0,planted=planted))
    return out
def local(fr,X):
    rel=X-fr['end']; return -(rel@fr['ax']),rel@fr['f']-fr['uc'],rel@fr['s']-fr['vc']
def sstep(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def deform(V,frs):
    X=V.copy()
    for fr in frs:
        h,u,v=local(fr,V); zone=(h>-0.02)&(h<HH*2.6)&(np.hypot(u,v)<0.07)
        t=sstep(1-h/HH)*zone                              # 1 at the sole, 0 at the coronet
        ku=max(SOLE_L/fr['L0']-1,0); kv=max(SOLE_W/fr['W0']-1,0)
        u2=u*(1+t*(ku*np.where(u>0,1.25,0.75))); v2=v*(1+t*kv)
        u2=u2+t*0.006                                       # toe set slightly forward
        # cleft between the toes at the front, up to ~75% of the hoof wall
        # pointed toes: pull each toe's front toward its own centre line
        tv=np.sign(v2)*0.019; v2=v2+(tv-v2)*0.35*t*sstep(u2/(0.5*SOLE_L))
        # cleft between the toes, open down to the sole, at the front and at the heel
        g=0.010; cl=np.clip(1-np.abs(v2)/g,0,1)**1.5*sstep((0.85*HH-h)/(0.2*HH))*zone
        front=sstep(u2/0.01); back=sstep(-u2/0.01)
        u2=u2-cl*(0.012+0.010*t)*front+cl*0.010*back
        v2=v2+np.sign(v2)*cl*0.003*t
        # coronet: hairline overhangs the hoof wall a little
        cr=np.exp(-((h-HH-0.004)/0.004)**2)*zone; rr=np.hypot(u2,v2); u2=u2+cr*0.003*u2/np.maximum(rr,1e-6); v2=v2+cr*0.003*v2/np.maximum(rr,1e-6)
        h2=np.where(h<0.010,0.010*np.clip(h,0,None)/0.010*0.35,h-0.0065*sstep(1-(h-0.010)/0.01))*zone+h*(~zone)   # flat sole
        h2=np.where(zone,h2,h)
        sg=np.clip(1-np.abs(v2)/0.008,0,1)**1.5*sstep((0.012-h)/0.008)*zone; h2=h2+sg*0.007   # groove across the sole between the toes
        # dewclaws: two small bumps on the back of the pastern
        for side in (-1,1):
            pu,pv,ph=-0.03, side*0.014, HH*1.9
            d2=((u-pu)**2+(v-pv)**2*2.5+(h-ph)**2*1.5)
            bump=np.exp(-d2/(0.011**2))*zone*(u<0)
            n=np.stack([u,v],1); nn=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
            u2=u2+bump*0.016*nn[:,0]; v2=v2+bump*0.016*nn[:,1]
        dX=(np.outer(u2-u,fr['f'])+np.outer(v2-v,fr['s'])-np.outer(h2-h,fr['ax']))
        X=X+dX*zone[:,None]
        if fr['planted']:
            m=zone&(X[:,1]<GROUND); X[m,1]=GROUND
    return X
def hoof_weight(fr,X):
    h,u,v=local(fr,X); rad=np.hypot(u,v)
    w=sstep((HH+0.002-h)/0.003)*(h>-0.03)*(rad<0.075)
    dw=np.zeros_like(h)
    for side in (-1,1):
        d2=((u+0.03)**2+(v-side*0.014)**2*2.5+(h-HH*1.9)**2*1.5); dw=np.maximum(dw,np.exp(-d2/(0.010**2))*(u<0)*(rad<0.07))
    return np.maximum(w,np.clip(dw*1.6,0,1)),u,v,h
