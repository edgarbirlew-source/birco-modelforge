# Quarter scale directly in the slide's model frame. In placement group P00-P07 the slide did not move on the table
# (checked: object-vs-table rotation constant within 1.1 deg), so the slide-solve cameras also see a fixed table.
# Table points: SIFT matches outside the slide cut-out, triangulated with those cameras; plane by RANSAC.
# Quarter outline in each photo back-projected onto that plane; circle fit -> radius in model units.
import pycolmap,numpy as np,cv2,json,sys,itertools
S=sys.argv[1]; G=sys.argv[2].split(','); U=S+'/undist'
rec=pycolmap.Reconstruction(U+'/sparse'); ims={im.name[:3]:im for im in rec.images.values() if im.name[:3] in G}
cam={k:rec.cameras[im.camera_id] for k,im in ims.items()}
def KRt(k):
    T=ims[k].cam_from_world().matrix(); return cam[k].calibration_matrix(),T[:,:3],T[:,3]
sift=cv2.SIFT_create(0,contrastThreshold=0.01); F={}
for k in ims:
    I=cv2.imread(U+'/images/'+k+'.jpg',0); M=cv2.imread(S+'/umask/'+k+'.png',0)
    kp,ds=sift.detectAndCompute(I,(cv2.dilate(M,np.ones((41,41),np.uint8))==0).astype(np.uint8)); F[k]=(np.array([p.pt for p in kp]),ds)
X=[]
bf=cv2.BFMatcher()
for a,b in itertools.combinations(sorted(ims),2):
    (pa,da),(pb,db)=F[a],F[b]; mm=bf.knnMatch(da,db,k=2); mm=[m for m,n in mm if m.distance<0.85*n.distance]
    if len(mm)<20: continue
    xa=pa[[m.queryIdx for m in mm]]; xb=pb[[m.trainIdx for m in mm]]
    Ka,Ra,ta=KRt(a); Kb,Rb,tb=KRt(b); Pa=Ka@np.c_[Ra,ta]; Pb=Kb@np.c_[Rb,tb]
    H=cv2.triangulatePoints(Pa,Pb,xa.T,xb.T); Xw=(H[:3]/H[3]).T
    def rep(P,x): q=(P@np.c_[Xw,np.ones(len(Xw))].T).T; return np.linalg.norm(q[:,:2]/q[:,2:]-x,axis=1),q[:,2]
    ea,za=rep(Pa,xa); eb,zb=rep(Pb,xb); ok=(ea<2)&(eb<2)&(za>0)&(zb>0); X.append(Xw[ok])
X=np.concatenate(X); print('table points',len(X))
OBJ=np.load(S+'/obj_sparse.npy'); ext=np.ptp(OBJ,0).max()
rng=np.random.default_rng(0); best=None
for _ in range(5000):
    p=X[rng.choice(len(X),3,replace=False)]; n=np.cross(p[1]-p[0],p[2]-p[0])
    if np.linalg.norm(n)<1e-12: continue
    n/=np.linalg.norm(n); d=-n@p[0]; k=(np.abs(X@n+d)<0.004*ext).sum()
    if best is None or k>best[0]: best=(k,n,d)
_,n,d=best; inl=np.abs(X@n+d)<0.004*ext; c=X[inl].mean(0); U_,s,Vt=np.linalg.svd(X[inl]-c,full_matrices=False); n=Vt[2]; d=-n@c
res_pl=np.abs(X[inl]@n+d); print('plane inliers',inl.sum(),'rms',np.sqrt((res_pl**2).mean())/ext)
# where does the slide sit relative to the plane? (most slide points on one side, close to it at the base)
so=OBJ@n+d; print('slide side pct',np.percentile(so,[1,5,50,95,99])/ext)
def ray_plane(k,xy):
    K,R,t=KRt(k); C=-R.T@t; r=np.c_[xy,np.ones(len(xy))]@np.linalg.inv(K).T@R; lam=-(C@n+d)/(r@n); return C+lam[:,None]*r
def circfit(Xp):
    c=Xp.mean(0); u=np.cross(n,[1,0,0]); u/=np.linalg.norm(u); v=np.cross(n,u); q=np.c_[(Xp-c)@u,(Xp-c)@v]
    A=np.c_[2*q,np.ones(len(q))]; s=np.linalg.lstsq(A,(q**2).sum(1),rcond=None)[0]; r=np.sqrt(s[2]+s[0]**2+s[1]**2)
    return c+s[0]*u+s[1]*v,r,np.std(np.sqrt(((q-s[:2])**2).sum(1))-r)
def blobs(I,M,box=None):
    if box is None:
        hsv=cv2.cvtColor(I,cv2.COLOR_BGR2HSV); v=hsv[...,2].astype(float); s=hsv[...,1]; tab=np.median(v[(s<40)&(v>150)])
        cand=((v<0.72*tab)&(s<70)&(cv2.dilate(M,np.ones((25,25),np.uint8))==0)).astype(np.uint8); x0=y0=0
    else:
        x0,y0,x1,y1=box; C=I[y0:y1,x0:x1]; lab=cv2.cvtColor(C,cv2.COLOR_BGR2LAB).astype(float)
        bd=np.concatenate([lab[:6].reshape(-1,3),lab[-6:].reshape(-1,3),lab[:,:6].reshape(-1,3),lab[:,-6:].reshape(-1,3)])
        dist=cv2.GaussianBlur(np.linalg.norm(lab-np.median(bd,0),axis=2),(5,5),0)
        _,cand=cv2.threshold(np.uint8(np.clip(dist*3,0,255)),0,1,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
    cand=cv2.morphologyEx(cand,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); cand=cv2.morphologyEx(cand,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    cs,_=cv2.findContours(cand,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); out=[]
    for c in cs:
        a=cv2.contourArea(c)
        if a<300 or len(c)<20: continue
        e=cv2.fitEllipse(c); fill=a/(np.pi*e[1][0]*e[1][1]/4); hull=a/cv2.contourArea(cv2.convexHull(c))
        if fill>0.85 and hull>0.93 and min(e[1])/max(e[1])>0.3: out.append((c[:,0].astype(float)+[x0,y0],e))
    return out
det=[]
for k in ims:
    I=cv2.imread(U+'/images/'+k+'.jpg'); M=cv2.imread(S+'/umask/'+k+'.png',0)
    for c,e in blobs(I,M): ctr,r,sd=circfit(ray_plane(k,c)); det.append((k,ctr,r,sd))
for x in det: print('first pass',x[0],np.round(x[1],3),round(x[2],4),round(x[3]/x[2],3))
# the quarter = detection agreeing with most others in position and size
sc=[sum(np.linalg.norm(a[1]-b[1])<a[2] and abs(a[2]-b[2])<0.15*a[2] for b in det) for a in det]; ref=det[int(np.argmax(sc))]
coin=np.mean([b[1] for b in det if np.linalg.norm(ref[1]-b[1])<ref[2]],0); r0=np.median([b[2] for b in det if np.linalg.norm(ref[1]-b[1])<ref[2]])
final={}; sheet=[]
for k in sorted(ims):
    I=cv2.imread(U+'/images/'+k+'.jpg'); M=cv2.imread(S+'/umask/'+k+'.png',0); K,R,t=KRt(k)
    q=K@(R@coin+t); u,v=q[:2]/q[2]; h=180
    if not(h<u<I.shape[1]-h and h<v<I.shape[0]-h): continue
    box=(int(u-h),int(v-h),int(u+h),int(v+h))
    for c,e in blobs(I,M,box):
        ctr,r,sd=circfit(ray_plane(k,c))
        if np.linalg.norm(ctr-coin)<0.5*r0 and abs(r-r0)<0.2*r0:
            final[k]=dict(radius=float(r),outline_sd_pct=float(100*sd/r),outline_px=len(c))
            Cc=I[box[1]:box[3],box[0]:box[2]].copy(); cv2.ellipse(Cc,((e[0][0]-box[0],e[0][1]-box[1]),e[1],e[2]),(0,0,255),2); sheet.append(Cc)
rs=np.array([v['radius'] for v in final.values()]); mm=24.26/(2*rs.mean())
out=dict(placement_photos=sorted(ims),table_points=int(inl.sum()),coin=final,radius_model_units=float(rs.mean()),
         radius_spread_pct=float(100*rs.std()/rs.mean()),mm_per_model_unit=float(mm),plane_n=n.tolist(),plane_d=float(d))
json.dump(out,open(S+'/scale.json','w'),indent=1); print(json.dumps({k:v for k,v in out.items() if k not in('plane_n','plane_d')},indent=1))
if sheet: cv2.imwrite(S+'/coin_sheet.jpg',np.hstack(sheet))
