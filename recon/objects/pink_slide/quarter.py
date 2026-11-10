import pycolmap,numpy as np,json,sys,cv2,os
M=sys.argv[1]; QX,QY=int(sys.argv[2]),int(sys.argv[3]); rec=pycolmap.Reconstruction(M+'/undist/sparse'); b=json.load(open(M+'/objbox.json'))
n=np.array(b['n']);d=b['d'];A=np.array(b['axes']);c=np.array(b['c']);H=np.array(b['half'])
p0=c-n*(c@n+d)  # box centre on plane
ext=max(H[0],H[1])*2.2; res=ext*2/1400
os.makedirs(M+'/quarter',exist_ok=True)
rad=[];used=[]
ims=sorted(rec.images.values(),key=lambda i:i.name)
for im in ims[::2]:
    cam=rec.cameras[im.camera_id];K=cam.calibration_matrix();T=im.cam_from_world().matrix();R=T[:,:3];t=T[:,3]
    # plane pixel (u,v) -> world p0 + a1*(u*res-ext) + a2*(ext - v*res)
    G=np.column_stack([A[0]*res, -A[1]*res, p0-A[0]*ext+A[1]*ext])
    Hm=K@np.column_stack([R@G[:,0],R@G[:,1],R@G[:,2]+t])
    cz=R[2]@n
    if abs(cz)<0.45: continue   # need fairly top-down view
    I=cv2.imread(M+'/undist/images/'+im.name)
    O=cv2.warpPerspective(I,np.linalg.inv(Hm),(1400,1400),flags=cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR) if False else cv2.warpPerspective(I,Hm,(1400,1400),flags=cv2.WARP_INVERSE_MAP)
    cx,cy=QX,QY; Pt=O[cy-70:cy+70,cx-70:cx+70]
    if (Pt.sum(2)==0).mean()>0.01: continue
    g=cv2.GaussianBlur(cv2.cvtColor(Pt,cv2.COLOR_BGR2GRAY),(5,5),0)
    hsv=cv2.cvtColor(Pt,cv2.COLOR_BGR2HSV)
    # coin: differs from wood in colour+brightness; use Lab distance from border median
    lab=cv2.cvtColor(Pt,cv2.COLOR_BGR2LAB).astype(float); bd=np.concatenate([lab[:8].reshape(-1,3),lab[-8:].reshape(-1,3),lab[:,:8].reshape(-1,3),lab[:,-8:].reshape(-1,3)])
    dist=np.linalg.norm(lab-np.median(bd,0),axis=2); dist=cv2.GaussianBlur(dist,(7,7),0)
    th=np.uint8(np.clip(dist,0,255)); _,bw=cv2.threshold(th,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
    bw=cv2.morphologyEx(bw,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8)); bw=cv2.morphologyEx(bw,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    cs,_=cv2.findContours(bw,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    best=None
    for ct in cs:
        if len(ct)<20: continue
        (ex,ey),(ma,mi),ang=cv2.fitEllipse(ct)
        dc=np.hypot(ex-70,ey-70); circ=mi/ma; area=cv2.contourArea(ct)
        if dc<40 and circ>0.85 and 8<ma/2<45 and area/(np.pi*ma*mi/4)>0.85:
            if best is None or dc<best[0]: best=(dc,ex,ey,ma,mi)
    if best:
        r=(best[3]+best[4])/4; rad.append(r*res); used.append(im.name)
        cv2.ellipse(Pt,((best[1],best[2]),(best[3],best[4]),0),(0,0,255),1); cv2.imwrite(M+'/quarter/'+os.path.basename(im.name),cv2.resize(Pt,(280,280),interpolation=cv2.INTER_NEAREST))
rad=np.array(rad)
print(len(rad),'radii (units)',np.round(np.sort(rad),4))
med=np.median(rad); keep=np.abs(rad-med)<0.08*med
mm_per_unit=24.26/(2*np.mean(rad[keep]))
json.dump(dict(n_frames=int(keep.sum()),frames=[u for u,k in zip(used,keep) if k],radius_units=float(np.mean(rad[keep])),radius_sd=float(np.std(rad[keep])),mm_per_unit=float(mm_per_unit),scale_sd_pct=float(100*np.std(rad[keep])/np.mean(rad[keep])/np.sqrt(keep.sum()))),open(M+'/scale.json','w'),indent=1)
print(open(M+'/scale.json').read())
