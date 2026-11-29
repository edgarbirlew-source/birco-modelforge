# Profile shape check independent of head pose: 2D similarity-fit the projected face midline to the
# side-photo silhouette edge, then report what is left (that residual is real shape error).
import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
X=np.load(sys.argv[1] if len(sys.argv)>1 else '/tmp/claude-0/cohen/v7/face_ba.npz')['X']
heads={int(k):x for k,x in json.load(open('/tmp/claude-0/cohen/work/headfinal.json')).items()}
MID=[10,151,9,8,168,6,197,195,5,4,1,19,94,2,164,0,11,12,13,14,15,16,17,18,200,199,175,152]
names={10:'forehead',168:'brow-mid',6:'bridge',4:'nose',1:'tip',2:'under-nose',0:'up-lip',13:'lip-mid',17:'low-lip',200:'chin-dip',152:'chin'}
out={};crops=[]
for k in (2,6):
    im=cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg'%k); m=cv2.imread('/tmp/claude-0/cohen/orig/m%s.png'%('02b' if k==2 else '%02d'%k),0)
    m=(cv2.resize(m,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_NEAREST)>127).astype(np.uint8)
    p=heads[k]['p']; uv,zc,C=project(X,p,3000,4000); mpp=np.median(zc[MID])/FFULL
    s=np.sign(uv[1,0]-uv[[234,454],0].mean())
    cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); ct=max(cs,key=len)[:,0].astype(float)
    # keep only the front edge near the face rows
    y0,y1=uv[10,1]-150,uv[152,1]+60
    ct=ct[(ct[:,1]>y0)&(ct[:,1]<y1)&(np.abs(ct[:,0]-uv[1,0])<500)]
    # front-most per row
    rows={}
    for x,y in ct:
        if y not in rows or (x-rows[y])*s>0: rows[y]=x
    E=np.array([[x,y] for y,x in rows.items()]); tr=cKDTree(E)
    Q=uv[MID]; c0=Q.mean(0)
    def f(a):
        th,tx,ty,sc=a; R=np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]])
        q=(Q-c0)@R.T*sc+c0+[tx,ty]; return tr.query(q)[0]
    a=least_squares(f,[0,s*60,0,1.0],bounds=([-0.4,-400,-300,0.92],[0.4,400,300,1.08]),loss='soft_l1',f_scale=10).x
    th,tx,ty,sc=a; R=np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]]); q=(Q-c0)@R.T*sc+c0+[tx,ty]
    d,j=tr.query(q); sgn=np.sign((E[j,0]-q[:,0])*s)  # + silhouette further out than model
    r=d*sgn*mpp*100; out[k]=r
    print('photo %d fit: rot %.1f deg scale %.3f shift %.1f,%.1f cm'%(k,np.degrees(th),sc,tx*mpp*100,ty*mpp*100))
    print('   ',' '.join('%s %+.1f'%(names[i],v) for i,v in zip(MID,r) if i in names),'cm')
    for x,y in E.astype(int): cv2.circle(im,(x,y),2,(0,255,0),-1)
    for x,y in q.astype(int): cv2.circle(im,(x,y),6,(0,0,255),-1)
    c=q[MID.index(1)].astype(int); crops.append(cv2.resize(im[c[1]-450:c[1]+350,c[0]-400:c[0]+400],(500,500)))
cv2.imwrite('/tmp/claude-0/cohen/v8/prof_icp.jpg',np.hstack(crops))
np.save('/tmp/claude-0/cohen/v8/prof_res.npy',np.array([out[2],out[6]]))
