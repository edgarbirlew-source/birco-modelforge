# Plane-sweep multi-view stereo (CPU). Per reference photo: fronto-parallel depth planes, NCC against up to NB neighbour
# photos, score = mean of best TOPK neighbours (tolerates occlusion), sub-plane refinement. Depth comes only from photo agreement.
import pycolmap,numpy as np,cv2,sys,json,time,os
S=sys.argv[1]; SC=float(sys.argv[2]); NB=int(sys.argv[3]); TOPK=int(sys.argv[4]); ND=int(sys.argv[5]); WIN=int(sys.argv[6])
only=sys.argv[7].split(',') if len(sys.argv)>7 else None
U=S+'/undist'; rec=pycolmap.Reconstruction(U+'/sparse'); os.makedirs(S+'/depth',exist_ok=True)
info={}; pts={}
for im in rec.images.values():
    cam=rec.cameras[im.camera_id]; K=cam.calibration_matrix().copy(); K[:2]*=SC; T=im.cam_from_world().matrix()
    info[im.image_id]=dict(name=im.name,K=K,R=T[:,:3],t=T[:,3],C=-T[:,:3].T@T[:,3],w=int(round(cam.width*SC)),h=int(round(cam.height*SC)))
    pts[im.image_id]=set(p.point3D_id for p in im.points2D if p.has_point3D())
X={pid:p.xyz for pid,p in rec.points3D.items()}
def ang(a,b):
    P=np.array([X[p] for p in list(pts[a]&pts[b])[:200]]) if pts[a]&pts[b] else None
    c=P.mean(0) if P is not None else np.zeros(3)
    u=info[a]['C']-c; v=info[b]['C']-c; return np.degrees(np.arccos(np.clip(u@v/np.linalg.norm(u)/np.linalg.norm(v),-1,1)))
def box(x): return cv2.blur(x,(WIN,WIN))
gray={i:cv2.resize(cv2.imread(U+'/images/'+info[i]['name'],0),(info[i]['w'],info[i]['h']),interpolation=cv2.INTER_AREA).astype(np.float32)/255 for i in info}
log={}
for r in sorted(info,key=lambda i:info[i]['name']):
    A=info[r]
    if only and A['name'][:3] not in only: continue
    t0=time.time()
    cand=[(len(pts[r]&pts[o]),o) for o in info if o!=r and len(pts[r]&pts[o])>=10]
    cand=[(n,o) for n,o in cand if 4<=ang(r,o)<=60]; cand.sort(reverse=True); nb=[o for n,o in cand[:NB]]
    if len(nb)<2: log[A['name']]='too few neighbours'; continue
    P=np.array([X[p] for p in pts[r]]); z=(P@A['R'].T+A['t'])[:,2]; zmin,zmax=np.percentile(z,1)*0.85,np.percentile(z,99)*1.15
    inv=np.linspace(1/zmin,1/zmax,ND); Ka=A['K']; Kai=np.linalg.inv(Ka); g=gray[r]
    ma=box(g); va=box(g*g)-ma*ma
    vol=np.empty((ND,A['h'],A['w']),np.float16)
    for di,iv in enumerate(inv):
        d=1/iv; sc=[]
        for o in nb:
            B=info[o]; R=B['R']@A['R'].T; t=B['t']-R@A['t']
            H=B['K']@(R+np.outer(t,[0,0,1])/d)@Kai
            w=cv2.warpPerspective(gray[o],H,(A['w'],A['h']),flags=cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR,borderValue=-1)
            valid=box((w<0).astype(np.float32))==0; w=np.maximum(w,0)
            mb=box(w); vb=box(w*w)-mb*mb; cov=box(g*w)-ma*mb
            n=cov/np.sqrt(np.maximum(va*vb,1e-8)); n[~valid|(vb<1e-5)]=-1; sc.append(n)
        sc=np.sort(np.stack(sc),0)[-TOPK:].mean(0); vol[di]=sc
    best=np.argmax(vol,0); bs=np.take_along_axis(vol,best[None],0)[0].astype(np.float32)
    i0=np.clip(best-1,0,ND-1); i2=np.clip(best+1,0,ND-1)
    s0=np.take_along_axis(vol,i0[None],0)[0].astype(np.float32); s2=np.take_along_axis(vol,i2[None],0)[0].astype(np.float32)
    den=s0-2*bs+s2; off=np.where(np.abs(den)>1e-6,0.5*(s0-s2)/den,0); off=np.clip(off,-0.5,0.5)
    off[(best==0)|(best==ND-1)]=0
    ivf=np.interp(best+off,np.arange(ND),inv); depth=1/ivf
    edge=(best==0)|(best==ND-1)
    np.savez_compressed(S+'/depth/'+A['name'][:3]+'.npz',depth=depth.astype(np.float32),score=bs,edge=edge,K=Ka,R=A['R'],t=A['t'],nb=[info[o]['name'] for o in nb])
    log[A['name']]=dict(neighbours=[info[o]['name'] for o in nb],secs=round(time.time()-t0,1))
    print(A['name'],len(nb),round(time.time()-t0,1),flush=True)
json.dump(log,open(S+'/sweep_log.json','w'),indent=1)
