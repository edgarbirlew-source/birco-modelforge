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
_nt=int((tag==2).sum()); _u=np.linspace(-1,1,_nt); _v=np.zeros(_nt)
_tc=np.array([0.74,0.70,0.63])[None]*(1-0.55*np.abs(_u)**2)[:,None]*(1-0.18*_v)[:,None]
_tc*=(0.82+0.18*np.abs(np.cos(_u*np.pi*3.5)))[:,None]
_tc=M['tcol'] if 'tcol' in M.files else _tc
COL=np.r_[col0[:nA],np.tile([0.20,0.07,0.07],(int((tag==1).sum()),1)),_tc,col0[nA:]]
GAIN={'mouthSmileLeft':1.8,'mouthSmileRight':1.8,'eyeSquintLeft':1.3,'eyeSquintRight':1.3}
# ---- eyes: clean procedural eyeballs (sclera, iris in his colour from photo 11, pupil) instead of smeared photo paint ----
import cv2,json as _js
EY=G['eyes']
import trimesh as _tm
_sp=_tm.creation.icosphere(6,1.0); nE=len(_sp.vertices)
eyeV=np.concatenate([_sp.vertices*EY[e,3]+EY[e,:3] for e in range(2)]); eyeF=np.concatenate([_sp.faces+e*nE for e in range(2)])
F=np.r_[G['F'],M['F'],eyeF+len(Vm)]
COL=np.r_[COL[:len(COL)-len(G['eyeV'])],np.zeros((len(eyeV),3))]
_X=np.load(O+'face_final.npz')['X']; _C=np.load(O+'paint_cams.npy',allow_pickle=True).item()
_R,_t=_C[11]; _pc=_X@_R.T+_t; _uv=_pc[:,:2]/_pc[:,2:]*2658.08+[1500,2000]
_im=cv2.imread('/tmp/claude-0/cohen/orig/o11.jpg')[...,::-1].astype(float)/255
_cols=[]
for ic,ring in ((468,range(469,473)),(473,range(474,478))):
    c=_uv[ic]; r=np.mean([np.linalg.norm(_uv[j]-c) for j in ring])
    yy,xx=np.mgrid[int(c[1]-r):int(c[1]+r)+1,int(c[0]-r):int(c[0]+r)+1]; d=np.hypot(xx-c[0],yy-c[1]); m=(d>r*0.45)&(d<r*0.85)
    _cols.append(np.median(_im[yy[m],xx[m]],0))
IRIS_MEAS=np.mean(_cols,0); IRIS=np.array([0.30,0.37,0.43])   # blue-grey, as in his photos (measured ring is shadowed by lashes)
ECOL=[]
for e in range(2):
    ctr,Re,ic_,ri=EY[e,:3],EY[e,3],EY[e,4:7],EY[e,7]
    P=eyeV[e*nE:(e+1)*nE]; g=(ic_-ctr)/np.linalg.norm(ic_-ctr); ca=((P-ctr)/Re)@g; rr=np.sqrt(np.clip(1-ca*ca,0,1))*Re
    upc=((P-ctr)/Re)@G['ya']; sclera=np.array([0.54,0.50,0.48])*(0.80+0.12*np.clip(ca,0,1)-0.22*np.clip(upc,0,1))[:,None]
    iris=IRIS[None]*(1.15-0.45*np.clip(rr/ri,0,1)**2)[:,None]
    col=np.where(((ca>0)&(rr<ri))[:,None],iris,sclera)
    col=np.where(((ca>0)&(rr<ri*0.30))[:,None],np.array([0.04,0.04,0.05]),col)
    limb=(ca>0)&(rr>=ri*0.88)&(rr<ri*1.06); col[limb]*=0.55
    col*= (1-0.55*np.clip((upc+0.15)/0.40,0,1))[:,None]   # upper lid and lash shadow
    ECOL.append(col)
COL[-len(eyeV):]=np.concatenate(ECOL)
_fz=np.arange(nS,nS+int(G['nface']))
_near=[_fz[np.linalg.norm(Vm[_fz]-EY[e,:3],axis=1)<EY[e,3]+0.008] for e in range(2)]
def posed(w):
    V=Vm.copy()
    for k,v in w.items():
        if v: V=V+Dm[names.index(k)]*v*GAIN.get(k,1.0)
    # closed lids never sink into the eyeball
    for e in range(2):
        ids=_near[e]; d=V[ids]-EY[e,:3]; r=np.linalg.norm(d,axis=1); lim=EY[e,3]+0.0007
        m=r<lim; V[ids[m]]=EY[e,:3]+d[m]/r[m,None]*lim
    return np.r_[V,eyeV]
