import sys;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)));from load import *
from scipy.spatial.transform import Rotation as R
def pose(g,acc,clip,tf):
    a=[x for x in g['animations'] if x['name']==clip][0]
    loc={i:{'t':np.array(n.get('translation',[0,0,0]),float),'r':np.array(n.get('rotation',[0,0,0,1]),float),'s':np.array(n.get('scale',[1,1,1]),float)} for i,n in enumerate(g['nodes'])}
    for ch in a['channels']:
        s=a['samplers'][ch['sampler']]; T=acc(s['input']); V=acc(s['output']); t=T[0]+tf*(T[-1]-T[0])
        k=np.searchsorted(T,t); k=min(max(k,1),len(T)-1); u=(t-T[k-1])/max(T[k]-T[k-1],1e-9)
        p=ch['target']['path']; nd=ch['target']['node']
        if p=='rotation':
            from scipy.spatial.transform import Slerp
            v=Slerp([0,1],R.from_quat([V[k-1],V[k]]))(u).as_quat()
        else: v=V[k-1]*(1-u)+V[k]*u
        loc[nd].__setitem__({'translation':'t','rotation':'r','scale':'s'}[p],np.array(v,float))
    Wm={}
    def M(i):
        L=loc[i]; m=np.eye(4); m[:3,:3]=R.from_quat(L['r']).as_matrix()*L['s']; m[:3,3]=L['t']; return m
    def rec(i,p):
        Wm[i]=p@M(i)
        for c in g['nodes'][i].get('children',[]): rec(c,Wm[i])
    for r in g['scenes'][0]['nodes']: rec(r,np.eye(4))
    return Wm
def skinned(path,clip,tf):
    g,B,P,J,Wt,I,acc=load(path); sk=g['skins'][0]; ibm=acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    Wm=pose(g,acc,clip,tf); Ms=np.array([Wm[j]@ibm[k] for k,j in enumerate(sk['joints'])])
    Ph=np.c_[P,np.ones(len(P))]
    out=np.zeros((len(P),3))
    for k in range(4):
        out+=Wt[:,k:k+1]*np.einsum('nij,nj->ni',Ms[J[:,k]],Ph)[:,:3]
    return P,out,J,Wt,g,I,Ms
