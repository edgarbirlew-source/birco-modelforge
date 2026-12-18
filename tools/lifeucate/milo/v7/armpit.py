# armpit: skin under each arm stretches to meet the raised arm (no gap or loose arm end inside the armhole).
# Blends chest -> arm weights on the body skin and the skin patch behind the armhole, as a smooth function of rest position,
# so pieces that touch at rest move together. Face and head untouched (only vertices near the shoulders, below the neck).
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from gl import *
G0=G(sys.argv[1]); g=G0.g; Wd=G0.worlds(); out=sys.argv[2]
TA=float(os.environ.get('TA','-0.05')); TB=float(os.environ.get('TB','0.03')); RAD=float(os.environ.get('RAD','0.10')); YT=float(os.environ.get('YT','0.0'))
jn=[g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
def ss(a,b,x): u=np.clip((x-a)/(b-a),0,1); return u*u*(3-2*u)
prims=[(0,0),(1,2)]; done={}; tot=0
for mi,k in prims:
    p=g['meshes'][mi]['primitives'][k]; pa=p['attributes']['POSITION']
    if pa in done: continue
    B=G0.acc(pa).astype(float); J=G0.acc(p['attributes']['JOINTS_0']).astype(int); W=G0.acc(p['attributes']['WEIGHTS_0']).astype(float)
    D=np.zeros((len(B),len(jn)))
    for c in range(4): np.add.at(D,(np.arange(len(B)),J[:,c]),W[:,c])
    ch=jn.index('chest')
    for sd in 'LR':
        ua=jn.index('upperarm.'+sd); sh=jn.index('shoulder.'+sd); fa=jn.index('forearm.'+sd); hd=jn.index('hand.'+sd)
        piv=Wd[G0.node('upperarm.'+sd)][:3,3]; el=Wd[G0.node('forearm.'+sd)][:3,3]; ax=(el-piv)/np.linalg.norm(el-piv)
        q=B-piv; t=q@ax                      # along the arm (positive = toward the elbow)
        lat=np.abs(B[:,0])-abs(piv[0])       # outward from the shoulder joint
        r=np.linalg.norm(B-piv,axis=1)
        side=(B[:,0]*piv[0])>0
        below=(B[:,1]<piv[1]+YT)             # underside of the shoulder only; top of the shoulder keeps its weights
        zone=side&below&(r<RAD)&((D[:,fa]+D[:,hd])<0.05)
        armshare=D[:,ua]+D[:,sh]
        # target arm share from the field: 0 deep in the torso, 1 out on the arm
        u=ss(TA,TB,np.minimum(t,lat))
        fall=1-ss(RAD*0.7,RAD,r)
        new=armshare+(u-armshare)*fall
        m=zone
        tot+=int(m.sum())
        rest=[j for j in range(len(jn)) if j not in (ua,sh)]
        rs=D[:,rest].sum(1)
        # arm share split between upperarm and shoulder as before (default all upperarm)
        frac=np.where(armshare>1e-6,D[:,ua]/np.maximum(armshare,1e-6),0.85)
        Dn=D.copy()
        Dn[m,ua]=new[m]*frac[m]; Dn[m,sh]=new[m]*(1-frac[m])
        scale=np.where(rs>1e-6,(1-new)/np.maximum(rs,1e-6),0)
        Dn[np.ix_(m,rest)]=D[np.ix_(m,rest)]*scale[m,None]
        nochest=m&(rs<1e-6); Dn[nochest,ch]=1-new[nochest]
        D=Dn
    J2=np.argsort(-D,1)[:,:4]; W2=np.take_along_axis(D,J2,1); W2/=W2.sum(1,keepdims=True)
    wa=G0.add(W2.astype(np.float32),5126,'VEC4',34962); ja=G0.add(J2.astype(np.uint16),5123,'VEC4',34962)
    for m2 in g['meshes']:
        for p2 in m2['primitives']:
            if p2['attributes']['POSITION']==pa: p2['attributes']['WEIGHTS_0']=wa; p2['attributes']['JOINTS_0']=ja
    done[pa]=1
# the round skin plug behind each armhole: pull its ragged rim a little inside the shirt's armhole and give it one smooth normal (no fan shading)
SHR=float(os.environ.get('SHR','1.0'))
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
p=g['meshes'][1]['primitives'][2]; P=G0.acc(p['attributes']['POSITION']).astype(float); I=G0.acc(p['indices']).reshape(-1,3).astype(int); N=G0.acc(p['attributes']['NORMAL']).astype(float); UV=G0.acc(p['attributes']['TEXCOORD_0']).astype(float); INS=float(os.environ.get('INS','0.004'))
n=len(P); deg=np.bincount(I.ravel(),minlength=n)
nc,lab=connected_components(coo_matrix((np.ones(I.size),(I.ravel(),np.roll(I,1,1).ravel())),shape=(n,n)),directed=False)
plugs=0
# clean skin colour for the plugs: texture point of the inner upper arm
p0=g['meshes'][0]['primitives'][0]; B0=G0.acc(p0['attributes']['POSITION']); U0=G0.acc(p0['attributes']['TEXCOORD_0'])
ua=Wd[G0.node('upperarm.L')][:3,3]; fa=Wd[G0.node('forearm.L')][:3,3]; mid=ua*0.5+fa*0.5; mid[0]-=0.02
SKINUV=U0[np.argmin(np.linalg.norm(B0-mid,axis=1))]
for c in np.unique(lab[np.unique(I)]):
    vs=np.where(lab==c)[0]; vs=vs[deg[vs]>0]; ce=vs[deg[vs].argmax()]
    if deg[ce]<40: continue
    rim=vs[vs!=ce]; P[rim]=P[ce]+(P[rim]-P[ce])*SHR
    # ragged spikes on the rim: radius in the plug's plane, clipped to the median of its angular neighbours
    d=P[rim]-P[ce]; d[:,0]=0; ang=np.arctan2(d[:,1],d[:,2]); r=np.linalg.norm(d,axis=1); o=np.argsort(ang); rs=r[o]; K=int(os.environ.get('MK','7'))
    med=np.array([np.median(np.take(rs,range(i-K//2,i+K//2+1),mode='wrap')) for i in range(len(rs))])
    nr=np.minimum(rs,med*float(os.environ.get('MF','1.0'))); f=np.ones(len(rim)); f[o]=nr/np.maximum(rs,1e-9)
    P[rim,1:]=P[ce,1:]+(P[rim,1:]-P[ce,1:])*f[:,None]
    nx=float(os.environ.get('NX','1.0')); ny=float(os.environ.get('NY','0.0')); nn=np.array([np.sign(P[ce,0])*nx,ny,0.0]); N[vs]=nn/np.linalg.norm(nn); UV[vs]=SKINUV; P[vs,0]-=np.sign(P[ce,0])*INS; plugs+=1
p['attributes']['POSITION']=G0.add(P.astype(np.float32),5126,'VEC3',34962,minmax=True); p['attributes']['NORMAL']=G0.add(N.astype(np.float32),5126,'VEC3',34962); p['attributes']['TEXCOORD_0']=G0.add(UV.astype(np.float32),5126,'VEC2',34962)
G0.save(out); print('changed',tot,'plugs',plugs)
