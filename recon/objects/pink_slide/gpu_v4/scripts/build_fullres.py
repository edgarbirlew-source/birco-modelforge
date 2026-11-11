# Full-resolution camera model for the GPU depth run: the checked v3 solve (34 photos) plus the 9 photos localised by PnP,
# cameras scaled x2 (2000 -> 4000 px), written as a COLMAP text model. New photos see the solved points that project
# inside their cut-out, so PatchMatch can set each photo's depth range.
import numpy as np,json,sys,os,cv2,pycolmap
from scipy.spatial.transform import Rotation as Rot
S,O=sys.argv[1],sys.argv[2]; os.makedirs(O,exist_ok=True); K=2.0
rec=pycolmap.Reconstruction(S+'/sparse/0'); loc=json.load(open(S+'/localized.json'))
cam0=list(rec.cameras.values())[0]
def scaled(w,h,p): p=list(p); p[0]*=K;p[1]*=K;p[2]*=K;p[3]*=K; return int(w*K),int(h*K),p
cams={1:scaled(cam0.width,cam0.height,cam0.params)}; imgs=[]   # (id,name,camid,R,t,[(x,y,pid)])
pid_list=list(rec.points3D.keys()); X=np.array([rec.points3D[i].xyz for i in pid_list])
for im in rec.images.values():
    T=im.cam_from_world().matrix(); obs=[(p.xy[0]*K,p.xy[1]*K,p.point3D_id) for p in im.points2D if p.has_point3D()]
    imgs.append([im.name,1,T[:,:3],T[:,3],obs])
for n,d in sorted(loc.items()):
    if d['status']!='ok': continue
    c=d['camera']; cid=1
    if c['width']!=cam0.width: cid=max(cams)+1; cams[cid]=scaled(c['width'],c['height'],c['params'])
    R=np.array(d['R']); t=np.array(d['t']); cc=pycolmap.Camera(model='OPENCV',width=c['width'],height=c['height'],params=c['params']) if cid>1 else cam0
    Xc=X@R.T+t; uv=np.asarray(cc.img_from_cam(Xc)); m=cv2.imread(S+'/mask/'+n+'.png',0)
    ok=(Xc[:,2]>0)&(uv[:,0]>=0)&(uv[:,1]>=0)&(uv[:,0]<c['width']-1)&(uv[:,1]<c['height']-1)
    ok[ok]&=m[uv[ok,1].astype(int),uv[ok,0].astype(int)]>0
    imgs.append([n+'.jpg',cid,R,t,[(uv[i,0]*K,uv[i,1]*K,pid_list[i]) for i in np.where(ok)[0]]])
imgs.sort(key=lambda r:r[0]); tracks={}
with open(O+'/cameras.txt','w') as f:
    for cid,(w,h,p) in cams.items(): f.write('%d OPENCV %d %d %s\n'%(cid,w,h,' '.join('%.10g'%v for v in p)))
with open(O+'/images.txt','w') as f:
    for iid,(n,cid,R,t,obs) in enumerate(imgs,1):
        q=Rot.from_matrix(R).as_quat()   # x y z w
        f.write('%d %.12g %.12g %.12g %.12g %.12g %.12g %.12g %d %s\n'%(iid,q[3],q[0],q[1],q[2],t[0],t[1],t[2],cid,n))
        f.write(' '.join('%.4f %.4f %d'%o for o in obs)+'\n')
        for k,o in enumerate(obs): tracks.setdefault(o[2],[]).append((iid,k))
with open(O+'/points3D.txt','w') as f:
    for pid in pid_list:
        if pid not in tracks: continue
        p=rec.points3D[pid]; c=p.color
        f.write('%d %.12g %.12g %.12g %d %d %d 0 %s\n'%(pid,*p.xyz,*c,' '.join('%d %d'%tr for tr in tracks[pid])))
r=pycolmap.Reconstruction(O); print(len(r.images),len(r.cameras),len(r.points3D),[(c.width,c.height) for c in r.cameras.values()])
