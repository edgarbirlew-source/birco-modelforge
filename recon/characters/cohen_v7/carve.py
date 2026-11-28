# Trim the back of the head/neck to the photo outlines (side + back photos): any skull point that lands outside
# the person's outline in a photo is pulled back inside, with a smoothed displacement. Face patch is held.
import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
G=dict(np.load(O+'head_geo.npz',allow_pickle=True)); V=G['V'].copy(); F=G['F']; nS=int(G['nS'])
C=np.load(O+'paint_cams.npy',allow_pickle=True).item()
VIEWS=[(2,'m02b'),(6,'m06'),(3,'m03'),(4,'m04'),(5,'m05')]
D={}
for k,mf in VIEWS:
    m=cv2.imread('/tmp/claude-0/cohen/orig/%s.png'%mf,0); m=(cv2.resize(m,(3000,4000),interpolation=cv2.INTER_NEAREST)>127).astype(np.uint8)
    out=cv2.distanceTransform(1-m,cv2.DIST_L2,5)          # px outside the outline
    gx=cv2.Sobel(out,cv2.CV_32F,1,0,ksize=5); gy=cv2.Sobel(out,cv2.CV_32F,0,1,ksize=5)
    D[k]=(out,gx,gy)
lock=np.zeros(len(V),bool); lock[nS:]=True             # face patch
nb=[set() for _ in range(len(V))]
for f in F:
    for a in f: nb[a].update(f)
nb=[np.array(sorted(q-{i}),dtype=int) for i,q in enumerate(nb)]
has=np.array([len(x)>0 for x in nb])
def samp(img,uv):
    x=np.clip(uv[:,0].astype(int),0,2999); y=np.clip(uv[:,1].astype(int),0,3999); return img[y,x]
V0=V.copy()
for it in range(25):
    disp=np.zeros_like(V); tot=0
    for k,mf in VIEWS:
        R,t=C[k]; pc=V@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]
        out,gx,gy=D[k]; d=samp(out,uv); g2=np.c_[samp(gx,uv),samp(gy,uv)]; g2/=np.linalg.norm(g2,axis=1,keepdims=True)+1e-9
        mv=-(g2[:,0:1]*R[0]+g2[:,1:2]*R[1])*(d*pc[:,2]/FFULL)[:,None]   # image-plane step back to the outline, in metres
        sel=d>1.5; disp[sel]+=mv[sel]; tot+=sel.sum()
    disp*=np.clip((1.44-V[:,1])/0.04,0,1)[:,None]   # base of the head and neck only; crown untouched
    disp[lock]=0
    for s in range(6):
        disp[has]=0.5*disp[has]+0.5*np.array([disp[n].mean(0) for n in np.array(nb,dtype=object)[has]])
        disp[lock]=0
    V+=0.6*disp
    if it%5==4: print('iter',it,'points outside (sum over photos)',tot,'max move mm %.1f'%(np.linalg.norm(V-V0,axis=1).max()*1000))
# relax the moved region a little so it stays smooth
# smooth the carved area (Taubin keeps volume) and the under-jaw step between face and trimmed neck
mv=np.linalg.norm(V-V0,axis=1)
from scipy.spatial import cKDTree
fy=G['ya']; jaw=V[nS:][((V[nS:]-V[nS:].mean(0))@fy)<-0.03]
dj=cKDTree(jaw).query(V)[0]
Dd=V-V0
for s_ in range(30):
    Dd[has]=0.5*Dd[has]+0.5*np.array([Dd[n].mean(0) for n in np.array(nb,dtype=object)[has]]); Dd[lock]=0
V=V0+Dd; mv=np.linalg.norm(Dd,axis=1)
zone=np.where((dj<0.025)&has)[0]
facefree=np.zeros(len(V),bool); facefree[nS:]=dj[nS:]<0.012     # let the lowest face rim ease into the neck
zone=np.unique(np.r_[zone,np.where(facefree&has)[0]])
wz=np.ones(len(zone)); wz[lock[zone]]=0.35
for s in range(40):
    for lam in (0.5,-0.53):
        L=np.array([V[nb[i]].mean(0) for i in zone])-V[zone]; V[zone]+=lam*wz[:,None]*L
G['V']=V; np.savez(O+'head_geo_c.npz',**G)
print('moved verts',len(zone),'max move mm %.1f'%(mv.max()*1000))
