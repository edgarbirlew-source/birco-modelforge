# tank top: keep the strap tops off the arm bone, and smooth the neckline / armhole / bottom edges + their hem tube
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); from gl import *; from eyedata import loops
G0=G(sys.argv[1]); g=G0.g; ps=g['meshes'][1]['primitives']; out=sys.argv[2]
RA0=float(os.environ.get('RA0','0.006')); RA1=float(os.environ.get('RA1','0.03')); IT=int(os.environ.get('IT','30'))
jn=[g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
# 1) weights: near each armhole the shirt rides on the skin it is glued to (same weights as the nearest body skin)
pb=g['meshes'][0]['primitives'][0]; PB=G0.acc(pb['attributes']['POSITION']).astype(float)
JB=G0.acc(pb['attributes']['JOINTS_0']).astype(int); WB=G0.acc(pb['attributes']['WEIGHTS_0']).astype(float)
NJ=len(jn); DB=np.zeros((len(PB),NJ)); np.put_along_axis(DB,JB,0,1)
for k in range(4): np.add.at(DB,(np.arange(len(PB)),JB[:,k]),WB[:,k])
armw=(DB[:,[jn.index(x) for x in ['upperarm.L','upperarm.R','shoulder.L','shoulder.R','forearm.L','forearm.R']]].sum(1)>0.05)
PBa=PB[armw]; DBa=DB[armw]
FULL=os.environ.get('FULL')=='1'
P0=G0.acc(ps[0]['attributes']['POSITION']).astype(float)
_k=np.round(P0*2e4).astype(np.int64); _,_w=np.unique(_k,axis=0,return_inverse=True); _w=_w.ravel()
_T=_w[G0.acc(ps[0]['indices']).reshape(-1,3).astype(int)]; _E=np.sort(np.vstack([_T[:,[0,1]],_T[:,[1,2]],_T[:,[2,0]]]),1); _E=_E[_E[:,0]!=_E[:,1]]
_u,_c=np.unique(_E,axis=0,return_counts=True); _Pw=np.zeros((_w.max()+1,3)); _Pw[_w]=P0
AH=[]
for L in loops(_u[_c==1]):
    if abs(_Pw[L,0].mean())>0.05: AH.append(_Pw[L])
AH=np.vstack(AH); print('armhole points',len(AH))
for p in ps:
    P=G0.acc(p['attributes']['POSITION']).astype(float); J=G0.acc(p['attributes']['JOINTS_0']).astype(int); Wt=G0.acc(p['attributes']['WEIGHTS_0']).astype(float)
    D=np.zeros((len(P),NJ))
    for k in range(4): np.add.at(D,(np.arange(len(P)),J[:,k]),Wt[:,k])
    dah=np.min(np.linalg.norm(P[:,None]-AH[None],axis=2),1)
    a=np.clip(1-(dah-RA0)/(RA1-RA0),0,1); a=a*a*(3-2*a)
    if g['materials'][p['material']]['name']=='armpit_skin': a[:]=1
    if FULL:
        a[:]=1; sel=(PB[:,1]>P[:,1].min()-0.03)&(PB[:,1]<P[:,1].max()+0.03); Wd=G0.worlds()
        for sd in 'LR':
            pv=Wd[G0.node('upperarm.'+sd)][:3,3]; el=Wd[G0.node('forearm.'+sd)][:3,3]; ax=(el-pv)/np.linalg.norm(el-pv)
            tt=(PB-pv)@ax; rr=np.linalg.norm((PB-pv)-tt[:,None]*ax,axis=1); sel&=~((tt>float(os.environ.get('TX','0.005')))&(rr<0.075)&(PB[:,0]*pv[0]>0))
        Pc=PB[sel]; Dc=DB[sel]; Dn=np.zeros((len(P),NJ))
        for c0 in range(0,len(P),400):
            d=np.linalg.norm(P[c0:c0+400,None]-Pc[None],axis=2); i3=np.argsort(d,1)[:,:4]; w3=1/np.maximum(np.take_along_axis(d,i3,1),1e-4)**2; w3/=w3.sum(1,keepdims=True)
            Dn[c0:c0+400]=(Dc[i3]*w3[:,:,None]).sum(1)
    else:
        d=np.linalg.norm(P[:,None]-PBa[None],axis=2); i3=np.argsort(d,1)[:,:4]; w3=1/np.maximum(np.take_along_axis(d,i3,1),1e-4)**2; w3/=w3.sum(1,keepdims=True)
        Dn=(DBa[i3]*w3[:,:,None]).sum(1)
    D=(1-a)[:,None]*D+a[:,None]*Dn
    J2=np.argsort(-D,1)[:,:4]; W2=np.take_along_axis(D,J2,1); W2/=W2.sum(1,keepdims=True)
    p['attributes']['WEIGHTS_0']=G0.add(W2.astype(np.float32),5126,'VEC4',34962)
    p['attributes']['JOINTS_0']=G0.add(J2.astype(np.uint16),5123,'VEC4',34962)
    print(g['materials'][p['material']]['name'],'verts riding the skin',int((a>0).sum()))
# 2) edges: smooth shell boundary loops along the loop, carry hem tube with nearest boundary point
p0=ps[0]; P=G0.acc(p0['attributes']['POSITION']).astype(float); T=G0.acc(p0['indices']).reshape(-1,3).astype(int)
key=np.round(P*2e4).astype(np.int64); _,wid=np.unique(key,axis=0,return_inverse=True); wid=wid.ravel(); nw=wid.max()+1
Pw=np.zeros((nw,3)); Pw[wid]=P; Tw=wid[T]
E=np.sort(np.vstack([Tw[:,[0,1]],Tw[:,[1,2]],Tw[:,[2,0]]]),1); E=E[E[:,0]!=E[:,1]]; eu,ec=np.unique(E,axis=0,return_counts=True)
Ls=loops(eu[ec==1]); Pn=Pw.copy()
for L in Ls:
    L=np.array(L); 
    if len(L)<8: continue
    X=Pw[L].copy(); n0=len(L)
    for it in range(IT):
        X=0.5*X+0.25*(np.roll(X,1,0)+np.roll(X,-1,0))
    # keep the loop the same size (undo shrink about centroid)
    c=Pw[L].mean(0); k=np.linalg.norm(Pw[L]-c,axis=1).mean()/np.linalg.norm(X-c,axis=1).mean(); X=c+(X-c)*k
    Pn[L]=X; print('edge loop',n0,'max move mm',np.round(1000*np.linalg.norm(X-Pw[L],axis=1).max(),1))
bl=np.unique(eu[ec==1]); D=Pn-Pw
# second ring follows half way
E2=np.vstack([Tw[:,[0,1]],Tw[:,[1,2]],Tw[:,[2,0]]]); isb=np.zeros(nw,bool); isb[bl]=True
acc=np.zeros((nw,3)); cnt=np.zeros(nw)
m=isb[E2[:,0]]&~isb[E2[:,1]]; np.add.at(acc,E2[m,1],D[E2[m,0]]); np.add.at(cnt,E2[m,1],1)
m=isb[E2[:,1]]&~isb[E2[:,0]]; np.add.at(acc,E2[m,0],D[E2[m,1]]); np.add.at(cnt,E2[m,0],1)
r1=cnt>0; Pn[r1]+=0.5*acc[r1]/cnt[r1][:,None]
P2=Pn[wid]
for p in ps[:2]: p['attributes']['POSITION']=G0.add(P2.astype(np.float32),5126,'VEC3',34962,True)
# armpit skin: points sitting on the shell boundary move with it
for p in [ps[2],ps[3]]:
    Q=G0.acc(p['attributes']['POSITION']).astype(float)
    d=np.linalg.norm(Q[:,None,:]-Pw[bl][None],axis=2); j=d.argmin(1); dm=d.min(1)
    wgt=np.clip(1-(dm-0.004)/0.01,0,1) if p is ps[2] else np.ones(len(Q))
    Q2=Q+D[bl][j]*wgt[:,None]; print(g['materials'][p['material']]['name'],'moved',int((wgt>0).sum()),'max mm',np.round(1000*np.abs(D[bl][j]*wgt[:,None]).max(),1))
    p['attributes']['POSITION']=G0.add(Q2.astype(np.float32),5126,'VEC3',34962,True)
# normals of shell recompute where moved
N=G0.acc(p0['attributes']['NORMAL']).astype(float)
fn=np.cross(Pn[Tw[:,1]]-Pn[Tw[:,0]],Pn[Tw[:,2]]-Pn[Tw[:,0]]); Nw=np.zeros((nw,3))
for k in range(3): np.add.at(Nw,Tw[:,k],fn)
Nw/=np.maximum(np.linalg.norm(Nw,axis=1,keepdims=True),1e-12)
mv=(isb|r1)[wid]; N[mv]=Nw[wid][mv]*np.sign((Nw[wid][mv]*N[mv]).sum(1,keepdims=True)+1e-9)
ps[0]['attributes']['NORMAL']=G0.add(N.astype(np.float32),5126,'VEC3',34962)
NL=G0.acc(ps[1]['attributes']['NORMAL']).astype(float); NL[mv]=-N[mv] if np.mean((NL*G0.acc(p0['attributes']['NORMAL'])).sum(1))<0 else N[mv]
ps[1]['attributes']['NORMAL']=G0.add(NL.astype(np.float32),5126,'VEC3',34962)
G0.save(out); print('saved',out)
