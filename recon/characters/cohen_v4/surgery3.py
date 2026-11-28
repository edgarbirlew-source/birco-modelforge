import trimesh, numpy as np, json
D='/tmp/claude-0/cohen/v4/'
body=trimesh.load(D+'body.ply',process=False)
print('body boundary edges', (np.unique(np.sort(body.edges,1),axis=0,return_counts=True)[1]==1).sum())
J={}
J['shoulder.R']=np.array([0.150,1.165,-0.030]); J['shoulder.L']=np.array([-0.150,1.165,-0.030])
J['elbow.R']=np.array([0.207,0.955,-0.040]); J['elbow.L']=np.array([-0.205,0.955,-0.040])
J['wrist.R']=np.array([0.222,0.745,0.000]); J['wrist.L']=np.array([-0.214,0.745,0.004])
def frame(d):
    d=d/np.linalg.norm(d); a=np.array([0,0,1.0]) if abs(d[2])<0.9 else np.array([1.0,0,0])
    u=np.cross(d,a); u/=np.linalg.norm(u); w=np.cross(d,u); return u,w
def sleeve(S,E,W,side):
    # centreline: shoulder ball centre slightly inside the shoulder, through elbow to cuff
    pts=[]; rad=[]
    n1,n2=22,22
    for i in range(n1): s=i/n1; pts.append(S+(E-S)*s); rad.append(0.060-0.004*s)
    for i in range(n2+1): s=i/n2; pts.append(E+(W-E)*s); rad.append(0.056-0.006*s)
    pts=np.array(pts); rad=np.array(rad)
    # smooth centreline
    for _ in range(10): pts[1:-1]=0.5*pts[1:-1]+0.25*(pts[:-2]+pts[2:])
    # cuff band: last 9% narrows to 0.040 then wrist 0.034
    L=len(pts); k=np.arange(L)/(L-1)
    rad=np.where(k>0.91,0.042,rad); rad[-1]=0.036
    # soft folds
    rad=rad*(1+0.025*np.sin(k*np.pi*9)*np.clip((k-0.45)*3,0,1))
    seg=36; V=[]; F=[]
    for i,(p,r) in enumerate(zip(pts,rad)):
        d=pts[min(i+1,L-1)]-pts[max(i-1,0)]; u,w=frame(d)
        for j in range(seg):
            a=2*np.pi*j/seg; V.append(p+r*(np.cos(a)*u+np.sin(a)*w))
    for i in range(L-1):
        for j in range(seg):
            a=i*seg+j; b=i*seg+(j+1)%seg; c=a+seg; dd=b+seg
            F+= [[a,c,b],[b,c,dd]]
    V=np.array(V)
    # shoulder dome cap
    d0=pts[0]-pts[1]; d0/=np.linalg.norm(d0); u,w=frame(-d0); base=len(V); rings=6
    for rI in range(1,rings+1):
        th=np.pi/2*rI/rings; rr=rad[0]*np.cos(th); h=rad[0]*np.sin(th)
        for j in range(seg):
            a=2*np.pi*j/seg; V=np.vstack([V,pts[0]+d0*h+rr*(np.cos(a)*u+np.sin(a)*w)])
    prev=np.arange(seg)
    for rI in range(rings):
        cur=base+rI*seg+np.arange(seg)
        for j in range(seg):
            F+=[[prev[j],prev[(j+1)%seg],cur[j]],[prev[(j+1)%seg],cur[(j+1)%seg],cur[j]]]
        prev=cur
    tip=len(V); V=np.vstack([V,pts[0]+d0*rad[0]])
    for j in range(seg): F.append([prev[j],prev[(j+1)%seg],tip])
    # wrist end cap
    last=(L-1)*seg+np.arange(seg); ctr=len(V); V=np.vstack([V,pts[-1]])
    for j in range(seg): F.append([last[j],ctr,last[(j+1)%seg]])
    m=trimesh.Trimesh(V,np.array(F),process=False); trimesh.repair.fix_normals(m)
    return m
parts={'body':body}
parts['sleeve.R']=sleeve(J['shoulder.R']+np.array([0.004,-0.016,0]),J['elbow.R'],J['wrist.R'],1)
parts['sleeve.L']=sleeve(J['shoulder.L']+np.array([-0.004,-0.016,0]),J['elbow.L'],J['wrist.L'],-1)
for i in range(2):
    h=trimesh.load(D+'armpiece_%d.ply'%i,process=False)
    parts['hand.R' if h.centroid[0]>0 else 'hand.L']=h
for k,p in parts.items(): print(k,len(p.faces),p.is_watertight)
json.dump({k:v.tolist() for k,v in J.items()},open(D+'joints_arm.json','w'))
for k,p in parts.items(): p.export(D+'part_%s.ply'%k)
