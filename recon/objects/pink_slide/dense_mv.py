# Measured dense depth: rectified two-view SGBM per ref frame, then multi-view agreement filter.
import pycolmap,numpy as np,cv2,sys,json,os,time
W=sys.argv[1]; U=W+'/undist'; MK=W+'/masks/'
rec=pycolmap.Reconstruction(U+'/sparse')
box=json.load(open(W+'/objbox.json'))   # world-frame: plane n,d ; obb center/axes/half
n=np.array(box['n']);d=box['d'];C0=np.array(box['c']);Ax=np.array(box['axes']);H=np.array(box['half'])
def inbox(P):
    q=(P-C0)@Ax.T; return np.all(np.abs(q)<=H,axis=1)&((P@n+d)>box['above'])
ims=list(rec.images.values()); OBJ=np.load(W+'/obj_sparse.npy')
info={}
for im in ims:
    cam=rec.cameras[im.camera_id]; K=cam.calibration_matrix()
    T=im.cam_from_world().matrix(); R=T[:,:3]; t=T[:,3]
    info[im.image_id]=dict(name=im.name,K=K,R=R,t=t,C=-R.T@t,z=R[2],w=cam.width,h=cam.height)
ids=sorted(info,key=lambda i:info[i]['name'])
def ang(a,b): return np.degrees(np.arccos(np.clip(info[a]['z']@info[b]['z'],-1,1)))
step=int(sys.argv[2]) if len(sys.argv)>2 else 2
NB=int(sys.argv[3]) if len(sys.argv)>3 else 6; MINV=int(sys.argv[4]) if len(sys.argv)>4 else 3
refs=ids[::step]; allpts=[];allcol=[];allsrc=[]
t0=time.time()
for ri,r in enumerate(refs):
    A=info[r]
    cand=[o for o in ids if o!=r and 5<=ang(r,o)<=22]
    cand=[o for o in ids if o!=r and 4<=ang(r,o)<=25]; cand.sort(key=lambda o:abs(ang(r,o)-12)); nb=cand[:NB]
    DM=[]
    I1=cv2.imread(U+'/images/'+A['name']); MA=cv2.imread(MK+A['name'].replace('.jpg','.png'),0)
    if MA is None: continue
    MA=cv2.dilate(MA,np.ones((9,9),np.uint8))
    for o in nb:
        B=info[o]; I2=cv2.imread(U+'/images/'+B['name'])
        Rr=B['R']@A['R'].T; tr=B['t']-Rr@A['t']
        R1,R2,P1,P2,Q,_,_=cv2.stereoRectify(np.ascontiguousarray(A['K'],np.float64),np.zeros(5),np.ascontiguousarray(B['K'],np.float64),np.zeros(5),(A['w'],A['h']),np.ascontiguousarray(Rr,np.float64),tr.reshape(3,1).astype(np.float64),alpha=-1,flags=cv2.CALIB_ZERO_DISPARITY)
        if abs(P2[1,3])>abs(P2[0,3]):  # vertical rig: skip (keep code simple)
            continue
        m1=cv2.initUndistortRectifyMap(A['K'],np.zeros(5),R1,P1,(A['w'],A['h']),cv2.CV_32FC1)
        m2=cv2.initUndistortRectifyMap(B['K'],np.zeros(5),R2,P2,(A['w'],A['h']),cv2.CV_32FC1)
        r1=cv2.remap(I1,*m1,cv2.INTER_LINEAR); r2=cv2.remap(I2,*m2,cv2.INTER_LINEAR); rm=cv2.remap(MA,*m1,cv2.INTER_NEAREST)
        flip=P2[0,3]>0
        col=r1.copy()
        if flip: r1,r2=cv2.flip(r1,1),cv2.flip(r2,1)
        # disparity range from object box corners
        cs=OBJ
        pc=(R1@(A['R']@cs.T+A['t'][:,None])).T
        f=P1[0,0]; bl=abs(P2[0,3]/P2[0,0])
        dd=f*bl/np.clip(pc[:,2],1e-6,None)
        dmin=max(0,int(np.percentile(dd,0.5)*0.85)); dmax=int(np.percentile(dd,99.5)*1.15)+16
        nd=int(np.ceil((dmax-dmin)/16)*16)
        if nd>768 or nd<=0: print('skip nd',nd); continue
        g1=cv2.cvtColor(r1,cv2.COLOR_BGR2GRAY); g2=cv2.cvtColor(r2,cv2.COLOR_BGR2GRAY)
        sg=cv2.StereoSGBM_create(minDisparity=dmin,numDisparities=nd,blockSize=5,P1=8*3*25,P2=32*3*25,uniquenessRatio=10,speckleWindowSize=100,speckleRange=2,disp12MaxDiff=1,mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)
        D=sg.compute(g1,g2).astype(np.float32)/16
        if flip: D=cv2.flip(D,1)
        ok=(D>dmin)&(rm>0)
        ys,xs=np.nonzero(ok); dv=D[ys,xs]
        Z=f*bl/dv; X=(xs-P1[0,2])*Z/f; Y=(ys-P1[1,2])*Z/f
        Pr=np.stack([X,Y,Z],1); Pc=Pr@R1   # rect->ref cam
        Pw=(Pc-A['t'])@A['R']
        # splat into ref pixel grid
        q=(A['K']@Pc.T).T; u=np.round(q[:,0]/q[:,2]).astype(int); v=np.round(q[:,1]/q[:,2]).astype(int); zc=Pc[:,2]
        ok2=(u>=0)&(u<A['w'])&(v>=0)&(v<A['h'])&(zc>0)
        dm=np.full((A['h'],A['w']),np.inf,np.float32); np.minimum.at(dm,(v[ok2],u[ok2]),zc[ok2]); dm[np.isinf(dm)]=np.nan
        DM.append(dm)
    if len(DM)>=MINV:
        St=np.stack(DM); med=np.nanmedian(St,0); good=np.abs(St-med)<=0.006*med
        cnt=good.sum(0); avg=np.where(good,St,0).sum(0)/np.maximum(cnt,1)
        okp=(cnt>=MINV)&(MA>0)
        vv,uu=np.nonzero(okp); z=avg[vv,uu]; Kinv=np.linalg.inv(A['K'])
        Pc=(Kinv@np.stack([uu*z,vv*z,z])).T; Pw=(Pc-A['t'])@A['R']
        k=inbox(Pw)
        allpts.append(Pw[k]);allcol.append(I1[vv[k],uu[k]][:,::-1]);allsrc.append(np.full(k.sum(),ri,np.int32))
    if ri%10==0: print(ri,len(refs),sum(len(p) for p in allpts),round(time.time()-t0),flush=True)
P=np.concatenate(allpts);Cc=np.concatenate(allcol);S=np.concatenate(allsrc)
np.savez_compressed(W+'/dense_mv.npz',P=P,C=Cc,S=S)
print('raw',len(P))
