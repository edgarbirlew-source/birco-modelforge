# Head review renderer: exact photo cameras, plain lighting, optional vertex colours. Pure CPU ray casting.
import sys,json,numpy as np,cv2,open3d as o3d; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
O='/tmp/claude-0/cohen/v8/'
heads={int(k):x for k,x in json.load(open('/tmp/claude-0/cohen/work/headfinal.json')).items()}
KF=np.array([[FFULL,0,1500],[0,FFULL,2000],[0,0,1.0]])
def cams():
    F=np.load(O+'face_final.npz'); C={}
    for i,k in enumerate(F['views']):
        R,_=cv2.Rodrigues(F['cams'][i,:3]); C[int(k)]=(R,F['cams'][i,3:].copy())
    # the final face was scaled about camera 11 -> the BA cameras for 9,1,7 need re-solving: do PnP on the final points
    return C
def pnp(X,k,LM):
    P=np.array(LM[str(k)]['P'])
    ok,rv,tv=cv2.solvePnP(X,P,KF,None,flags=cv2.SOLVEPNP_EPNP); ok,rv,tv=cv2.solvePnP(X,P,KF,None,rv,tv,True,cv2.SOLVEPNP_ITERATIVE)
    pr,_=cv2.projectPoints(X,rv,tv,KF,None); e=np.linalg.norm(pr[:,0]-P,axis=1)
    R,_=cv2.Rodrigues(rv); return R,tv.ravel(),e
def head_cam(k):
    K,E,C=cam(heads[k]['p'],3000,4000); return E[:3,:3],E[:3,3]
def render(V,F,R,t,box,scale=1.0,col=None,light='plain',nref=None,mat=None):
    # box: x0,y0,x1,y1 in full-res photo pixels; output (x1-x0)*scale wide
    x0,y0,x1,y1=box; w=int((x1-x0)*scale); h=int((y1-y0)*scale)
    K=KF.copy()*scale; K[2,2]=1; K[0,2]=(1500-x0)*scale; K[1,2]=(2000-y0)*scale
    sc=scene_of(V,F); E=np.eye(4); E[:3,:3]=R; E[:3,3]=t
    r=sc.cast_rays(sc.create_rays_pinhole(o3d.core.Tensor(K),o3d.core.Tensor(E),w,h))
    hit=np.isfinite(r['t_hit'].numpy()); tid=r['primitive_ids'].numpy(); bu=r['primitive_uvs'].numpy()
    m=trimesh.Trimesh(V,F,process=False); vn=m.vertex_normals
    f=F[np.where(hit,tid,0)]; b0=1-bu[...,0]-bu[...,1]
    N=vn[f[...,0]]*b0[...,None]+vn[f[...,1]]*bu[...,0:1]+vn[f[...,2]]*bu[...,1:2]; N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-9
    Ncam=N@R.T   # camera frame: x right, y down, z forward
    L1=np.array([-0.3,-0.4,-1.0]); L1/=np.linalg.norm(L1)
    sh=0.35+0.65*np.clip(-(Ncam@ -L1*-1),0,1) if False else 0.38+0.62*np.clip(Ncam@L1,0,1)
    if col is None: base=np.array([0.80,0.74,0.70])[None,None]*np.ones((h,w,1))
    else:
        base=col[f[...,0]]*b0[...,None]+col[f[...,1]]*bu[...,0:1]+col[f[...,2]]*bu[...,1:2]
        sh=0.97+0.08*np.clip(Ncam@L1,0,1)
        if nref is not None:   # show shape changes (cheeks lifting, creases) as relative shading against the rest pose, painted shading stays
            Nr=nref[f[...,0]]*b0[...,None]+nref[f[...,1]]*bu[...,0:1]+nref[f[...,2]]*bu[...,1:2]; Nr/=np.linalg.norm(Nr,axis=-1,keepdims=True)+1e-9
            la=lambda n: 0.35+0.65*np.clip((n@R.T)@L1,0,1)
            sh=sh*np.clip(la(N)/la(Nr),0.70,1.30)**1.6
    if mat is not None and col is not None:   # skin/lip/eye detail (skin7.py) from rest-pose positions
        import skin7
        ip=lambda A: A[f[...,0]]*b0[...,None]+A[f[...,1]]*bu[...,0:1]+A[f[...,2]]*bu[...,1:2] if A.ndim==2 else A[f[...,0]]*b0+A[f[...,1]]*bu[...,0]+A[f[...,2]]*bu[...,1]
        Pr=ip(mat['rest']); mats={k:ip(mat[k]) for k in ('skin','lip','freck','eye','rosy','hair','lipsd','lipz','skinc','eyu','eyl','eyt','eya','htip') if k in mat}; mats['hrough']=mat.get('hrough',0.5); mats['crown']=mat.get('crown'); mats['lipcol']=mat.get('lipcol')
        cc=-R.T@t; Pw=ip(V); Vd=cc[None,None]-Pw; Vd/=np.linalg.norm(Vd,axis=-1,keepdims=True)+1e-9
        Lw=R.T@L1; Lw=Lw/np.linalg.norm(Lw)
        Lw=(Lw*0.6+Vd*0.4); Lw/=np.linalg.norm(Lw,axis=-1,keepdims=True)
        base=skin7.shade(base,Pr,mats,N,Vd,Lw,mat['ax'])
        if 'lit' in mat:   # parts with no painted shading (ear shells): real light from the geometry, colour stays unbaked
            lt=ip(mat['lit']); Nl=Ncam*np.where(Ncam[...,2:3]>0,-1,1); d=np.clip(Nl@L1,0,1); amb=0.5+0.5*np.clip(-Nl[...,1],-1,1)*0.3
            sh=sh*(1-lt)+(0.50+0.22*amb+0.42*d)*lt
    img=np.where(hit[...,None],base*sh[...,None],np.array([0.91,0.92,0.93]))
    return (np.clip(img,0,1)*255).astype(np.uint8)[...,::-1].copy(), hit
