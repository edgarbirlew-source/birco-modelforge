# upper arm follows the upperarm bone: blend v5's ~50/50 arm/torso weights to full upperarm along the arm axis
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); from gl import *
G0=G(sys.argv[1]); g=G0.g; W_=G0.worlds(); out=sys.argv[2]
T0=float(os.environ.get('T0','0.0')); T1=float(os.environ.get('T1','0.05')); R0=float(os.environ.get('R0','0.06')); R1=float(os.environ.get('R1','0.08'))
jn=[g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
pb=g['meshes'][0]['primitives'][0]; B=G0.acc(pb['attributes']['POSITION']).astype(float)
J=G0.acc(pb['attributes']['JOINTS_0']).astype(int); W=G0.acc(pb['attributes']['WEIGHTS_0']).astype(float)
D=np.zeros((len(B),len(jn)))
for k in range(4): np.add.at(D,(np.arange(len(B)),J[:,k]),W[:,k])
def ss(a,b,x): u=np.clip((x-a)/(b-a),0,1); return u*u*(3-2*u)
n=0
for sd in 'LR':
    ua=jn.index('upperarm.'+sd); fa=jn.index('forearm.'+sd); hd=jn.index('hand.'+sd)
    piv=W_[G0.node('upperarm.'+sd)][:3,3]; el=W_[G0.node('forearm.'+sd)][:3,3]; ax=(el-piv)/np.linalg.norm(el-piv)
    t=(B-piv)@ax; r=np.linalg.norm((B-piv)-t[:,None]*ax,axis=1)
    s=ss(T0,T1,t)*(1-ss(R0,R1,r))*((B[:,0]*piv[0])>0)*((D[:,ua]+D[:,fa]+D[:,hd])>0.1)
    m=s>0; n+=m.sum()
    other=1-D[:,fa]-D[:,hd]; tgt=np.maximum(other,0)
    newua=D[:,ua]+(tgt-D[:,ua])*s
    rest=[j for j in range(len(jn)) if j not in (ua,fa,hd)]
    rs=D[:,rest].sum(1); f=np.where(rs>1e-9,np.maximum(other-newua,0)/np.maximum(rs,1e-9),0)
    D[m][:,rest]; D[np.ix_(m,rest)]*=f[m,None]; D[m,ua]=newua[m]
J2=np.argsort(-D,1)[:,:4]; W2=np.take_along_axis(D,J2,1); W2/=W2.sum(1,keepdims=True)
pb['attributes']['WEIGHTS_0']=G0.add(W2.astype(np.float32),5126,'VEC4',34962)
pb['attributes']['JOINTS_0']=G0.add(J2.astype(np.uint16),5123,'VEC4',34962)
G0.save(out); print('changed',int(n))
