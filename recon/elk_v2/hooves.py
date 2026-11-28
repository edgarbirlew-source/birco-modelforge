"""Cloven elk hooves, lofted: each toe is a D-shaped wedge (pointed toe, sloped front wall, lower heel), the two toes
split by a cleft, plus two dewclaws on the back of the leg. Sized from the leg's own width just above the tip; the axis
follows the leg (planted feet are stood upright on the ground). Raw body coordinates (glTF, before the size node)."""
import numpy as np
from geo import vnormals
TIPS={'hoof_front_right':(0.087,-0.8,0.132),'hoof_front_left':(0.237,-0.802,-0.053),'hoof_rear_left':(-0.566,-0.802,-0.023),'hoof_rear_right':(-0.948,-0.70,0.109)}
GROUND=-0.802
def fit(P,tip):
    tip=np.array(tip); d=np.linalg.norm(P-tip,axis=1)
    near=P[(d<0.16)&(d>0.03)]; c=near.mean(0); u,s,vt=np.linalg.svd(near-c); a=vt[0]
    if np.dot(tip-c,a)<0: a=-a
    ring=P[(d>0.03)&(d<0.05)]; r=np.median(np.linalg.norm(np.cross(ring-c,a),axis=1))
    return a,r,P[d<0.02].mean(0)
def loft(rings):
    K,M,_=rings.shape; X=rings.reshape(-1,3); F=[]
    for k in range(K-1):
        for j in range(M):
            a=k*M+j; b=k*M+(j+1)%M; F+= [[a,b,a+M],[b,b+M,a+M]]
    c0=len(X); X=np.vstack([X,rings[0].mean(0),rings[-1].mean(0)])
    for j in range(M): F.append([c0,(j+1)%M,j]); F.append([c0+1,(K-1)*M+j,(K-1)*M+(j+1)%M])
    return X,np.array(F)
def toe(side,L,Wt,H,M=40,K=10):
    t=np.linspace(0,2*np.pi,M,endpoint=False); hw=Wt/2
    u=0.5*L*np.cos(t); v=hw*0.5*np.sign(np.sin(t))*np.abs(np.sin(t))**0.7
    v=v*(1-0.55*np.clip(u/(0.5*L),0,1)**1.5)          # pointed toe
    v=v+side*hw*0.52; v=np.where(side*v<0.004,side*0.004,v)  # cleft between the toes
    rings=[]
    for k in range(K):
        h=k/(K-1); wtop=H*(0.55+0.45*np.clip((u+0.5*L)/L,0,1))   # heel lower than toe
        sc=1-0.22*h; uu=u*sc-h*0.18*L*np.clip(u/(0.5*L),0,1)       # sloped front wall
        rings.append(np.stack([uu,v*sc+side*hw*0.04*h,-h*wtop],1))
    return loft(np.array(rings))
def claw(L,r):
    t=np.linspace(0,2*np.pi,16,endpoint=False); rings=[]
    for k,(h,s) in enumerate([(0,1),(0.4,0.9),(0.75,0.6),(1,0.15)]): rings.append(np.stack([r*s*np.cos(t)-0.3*L*h,r*s*np.sin(t),np.full_like(t,L*h)],1))
    return loft(np.array(rings))
def build(P):
    meshes={}
    for name,tip in TIPS.items():
        a,r,end=fit(P,tip); planted=tip[1]<-0.79
        down=np.array([0,-1.0,0]); ax=a if not planted else (0.35*a+0.65*down)/np.linalg.norm(0.35*a+0.65*down)
        f=np.array([1.0,0,0]); f=f-np.dot(f,ax)*ax; f/=np.linalg.norm(f); s=np.cross(ax,f)
        W=2*r; L=W*1.4; H=W*0.95
        parts=[toe(sd,L,W*1.18,H) for sd in (-1,1)]
        sole=end+ax*0.004
        placed=[]
        for X,Fi in parts:
            X=X+np.array([L*0.12,0,0])
            placed.append((sole+X[:,0:1]*f+X[:,1:2]*s+X[:,2:3]*ax,Fi))   # w<0 is up the leg
        for sd in (-1,1):
            X,Fi=claw(r*0.55,r*0.2)
            base=sole-ax*(H*1.25)-f*(r*0.85)+s*(sd*r*0.42)
            ca=0.6*ax-0.8*f; ca/=np.linalg.norm(ca); cf=np.cross(s,ca); 
            placed.append((base+X[:,0:1]*cf+X[:,1:2]*s+X[:,2:3]*ca,Fi))
        Pm=np.zeros((0,3)); Fm=np.zeros((0,3),int)
        for X,Fi in placed:
            if planted: X[:,1]=np.maximum(X[:,1],GROUND)
            a_,b_,c_=X[Fi[:,0]],X[Fi[:,1]],X[Fi[:,2]]
            if np.einsum('ij,ij->i',a_-X.mean(0),np.cross(b_-X.mean(0),c_-X.mean(0))).sum()<0: Fi=Fi[:,::-1]
            Fm=np.vstack([Fm,Fi+len(Pm)]); Pm=np.vstack([Pm,X])
        meshes[name]=(Pm,Fm,vnormals(Pm,Fm))
    return meshes
