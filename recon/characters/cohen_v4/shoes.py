import numpy as np, trimesh
D='/tmp/claude-0/cohen/v4/'
L=0.245
def wf(u):   # half width of footprint
    w=np.interp(u,[0,0.15,0.4,0.7,0.85,1.0],[0.039,0.040,0.037,0.046,0.044,0.034])
    return w
def endscale(u):
    h=np.clip(u/0.13,0,1); t=np.clip((1-u)/0.10,0,1)
    return np.sqrt(1-(1-h)**2)*np.sqrt(1-(1-t)**2)
def loft(nu,nv,y0f,y1f,wadd,nb,nt):
    u=np.linspace(0,1,nu); V=[]
    for ui in u:
        es=max(endscale(ui),0.02); w=(wf(ui)+wadd)*(0.35+0.65*es) if True else 0
        y0=y0f(ui); y1=y0+(y1f(ui)-y0)*(0.3+0.7*es); yc=(y0+y1)/2; a=(y1-y0)/2
        zz=ui*L
        for j in range(nv):
            th=2*np.pi*j/nv; c,s=np.cos(th),np.sin(th)
            n=nb if s<0 else nt
            x=w*np.sign(c)*abs(c)**(2/n); y=yc+a*np.sign(s)*abs(s)**(2/n)
            V.append([x,y,zz])
    V=np.array(V); F=[]
    for i in range(nu-1):
        for j in range(nv):
            a=i*nv+j; b=i*nv+(j+1)%nv; c=a+nv; d=b+nv; F+=[[a,b,c],[b,d,c]]
    for end,base in ((0,0),(1,(nu-1)*nv)):
        ctr=len(V); V=np.vstack([V,V[base:base+nv].mean(0)])
        for j in range(nv):
            a=base+j; b=base+(j+1)%nv
            F.append([a,ctr,b] if end==0 else [b,ctr,a])
    m=trimesh.Trimesh(V,np.array(F),process=False); trimesh.repair.fix_normals(m); return m
top=lambda u: np.interp(u,[0,0.12,0.26,0.38,0.5,0.75,0.9,1.0],[0.105,0.118,0.112,0.116,0.098,0.068,0.052,0.040])
sole=loft(64,28,lambda u:0.0,lambda u:0.026,0.004,6,6)
upper=loft(64,40,lambda u:0.018,top,0.0,3,2.4)
# lace bars across the instep
laces=[]
for k,u in enumerate(np.linspace(0.47,0.70,5)):
    y=np.interp(u,[0.38,0.5,0.75],[0.118,0.098,0.068])+0.0005; w=wf(u)*0.5
    c=trimesh.creation.cylinder(radius=0.0028,height=2*w,sections=8)
    c.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,1,0])); c.apply_translation([0,y,u*L]); laces.append(c)
# tongue: slim raised pad on the instep
tg=trimesh.creation.box([0.030,0.006,0.07]); tg.apply_transform(trimesh.transformations.rotation_matrix(np.radians(32),[1,0,0])); tg.apply_translation([0,0.112,0.40*L])
parts={'sole':sole,'upper':trimesh.util.concatenate([upper]+laces)}
ank={'R':(0.150,-0.042),'L':(-0.142,-0.049)}
outm={'sole':[],'upper':[]}
for side,(ax,az) in ank.items():
    yaw=np.radians(10)*(1 if side=='R' else -1)
    T=trimesh.transformations.rotation_matrix(yaw,[0,1,0]); T[:3,3]=[ax,0,az]
    for k,p in parts.items():
        q=p.copy(); q.apply_translation([0,0,-0.30*L]); q.apply_transform(T); outm[k].append(q)
for k in outm:
    m=trimesh.util.concatenate(outm[k]); m.export(D+'p_shoe_%s.ply'%k); print(k,len(m.faces))
