# Posed v7 head: weights dict -> vertices; scene assembly shared by tests and the video retarget.
import sys,numpy as np; sys.path.insert(0,'/tmp/claude-0/cohen/src')
O='/tmp/claude-0/cohen/v8/'
G=np.load(O+'head_geo_c.npz',allow_pickle=True); M=np.load(O+'mouth7.npz')
names=list(M['names']); Dm=M['D']; Vm=M['V']; nA=int(M['nA'])
# seal the closed mouth at rest: each inner-lip point meets its partner on the other lip (no slit to see teeth through)
from scipy.spatial import cKDTree
nS=int(G['nS']); lp=np.array(G['loops'][3],int)+nS; Vm=Vm.copy()
_d,_i=cKDTree(Vm[lp]).query(Vm[lp],k=2); _m=(Vm[lp]+Vm[lp[_i[:,1]]])/2; Vm[lp]=_m
eyeV=G['eyeV']; eyeF=G['eyeF']; col0=np.load(O+'head_col.npy')
F=np.r_[G['F'],M['F'],eyeF+len(Vm)]
tag=M['tag']
_nt=int((tag==2).sum()); _u=np.r_[np.tile(np.linspace(-1,1,40),2),np.tile(np.linspace(-1,1,40),2)][:_nt]; _v=np.r_[np.zeros(40),np.ones(40),np.ones(40),np.zeros(40)][:_nt]
_tc=np.array([0.74,0.70,0.63])[None]*(1-0.55*np.abs(_u)**2)[:,None]*(1-0.18*_v)[:,None]
_tc*=(0.82+0.18*np.abs(np.cos(_u*np.pi*3.5)))[:,None]
COL=np.r_[col0[:nA],np.tile([0.20,0.07,0.07],(int((tag==1).sum()),1)),_tc,col0[nA:]]
GAIN={'mouthSmileLeft':1.8,'mouthSmileRight':1.8,'eyeSquintLeft':1.3,'eyeSquintRight':1.3}
def posed(w):
    V=Vm.copy()
    for k,v in w.items():
        if v: V=V+Dm[names.index(k)]*v*GAIN.get(k,1.0)
    return np.r_[V,eyeV]
