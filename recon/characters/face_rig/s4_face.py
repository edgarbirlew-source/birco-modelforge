# Face primitive (patch + bridge + lid/lip rims), cylindrical UVs, 2048 px face texture from the front photo + v3 fallback
from base import *
import open3d as o3d, json, cv2
from scipy.ndimage import distance_transform_edt, gaussian_filter
V3,UV3,F3,tex3=load_v3(); T3=np.asarray(tex3).astype(np.float32)
Z=np.load(W+'smooth.npz'); S=Z['S']; Fw=Z['Fw']
pz=np.load(W+'patch.npz',allow_pickle=True); X=pz['X']; FP=pz['F']; loops=[np.array(l) for l in pz['loops']]; R=pz['R']; Cs=pz['Cs']; P=pz['P']
import scipy.sparse as sp
Sop=sp.csr_matrix((pz['Sop_data'],pz['Sop_ind'],pz['Sop_ptr']),tuple(pz['Sop_shape']))
az=np.load(W+'assembled.npz'); Fa=az['Fa']; B=az['B']; br=az['bridge']
n=len(X); nb=len(B)
X=X+trimesh.Trimesh(X,FP,process=False).vertex_normals*0.0003
ax_x,ax_y,ax_z=R[:,0],R[:,1],R[:,2]
# --- vertices: patch, bridge copies
Vf=np.concatenate([X,S[B]]); bmap={v:n+i for i,v in enumerate(B)}
FB=np.array([[ (t[3+k] if t[k]==0 else bmap[t[3+k]]) for k in range(3)] for t in br],dtype=np.int64).reshape(-1,3)
Ff=np.concatenate([FP,FB])
# orient bridge like the patch (normals forward-ish, away from head centre)
hc=X[loops[0]].mean(0)-ax_z*0.07
def fixo(V,F):
    nn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); c=V[F].mean(1)
    bad=((c-hc)*nn).sum(1)<0; F=F.copy(); F[bad]=F[bad][:,::-1]; return F,bad.sum()
_m=trimesh.Trimesh(Vf,np.concatenate([FP,FB]),process=False); trimesh.repair.fix_winding(_m); Ff=np.array(_m.faces)
if not (Ff[0]==FP[0]).all() and not (np.roll(Ff[0],1)==FP[0]).all() and not (np.roll(Ff[0],2)==FP[0]).all(): Ff=Ff[:,::-1]
FB=Ff[len(FP):]; nbad=0; print('flipped bridge',nbad, 'winding ok',trimesh.Trimesh(Vf,Ff,process=False).is_winding_consistent)
# --- rims: lids (2.5 mm in) and lips (inner lip surface, 5 mm in)
mesh=trimesh.Trimesh(Vf,Ff,process=False); VN=mesh.vertex_normals
rim_info=[]
def add_rim(loop,depth,toward,kind):
    global Vf,Ff
    c=Vf[loop].mean(0); tw=(c-Vf[loop])*toward
    if kind=='lip':
        lat=(Vf[loop]-c)@ax_x; hw=np.abs(lat).max(); tap=np.clip(1-(np.abs(lat)/hw)**3,0.15,1)
        tw=np.outer((c-Vf[loop])@ax_y,ax_y)*toward*tap[:,None]; depth=depth*tap[:,None]
    new=Vf[loop]-VN[loop]*depth+tw
    base=len(Vf); Vf=np.concatenate([Vf,new]); k=len(loop); F=[]
    for i in range(k):
        a,b=loop[i],loop[(i+1)%k]; a2,b2=base+i,base+(i+1)%k
        F+=[[a,b,b2],[a,b2,a2]]
    F=np.array(F)
    # orient: rim faces should face toward the opening centre
    nn=np.cross(Vf[F[:,1]]-Vf[F[:,0]],Vf[F[:,2]]-Vf[F[:,0]]); cc=Vf[F].mean(1)
    if (((c-cc)*nn).sum(1)<0).mean()>0.5: F=F[:,::-1]
    Ff=np.concatenate([Ff,F]); rim_info.append((kind,base,k,list(loop)))
add_rim(loops[1],0.0025,0.08,'lid'); add_rim(loops[2],0.0025,0.08,'lid'); add_rim(loops[3],0.005,0.10,'lip')
nall=len(Vf)
# --- UVs: cylindrical about a vertical axis behind the face
q=Vf-hc; th=np.arctan2(q@ax_x,q@ax_z); hy=q@ax_y
u=th; v=hy; u0,u1=u[:n+nb].min(),u[:n+nb].max(); v0,v1=v[:n+nb].min(),v[:n+nb].max()
U=np.zeros((nall,2)); U[:,0]=0.02+0.96*(u-u0)/(u1-u0); U[:,1]=0.08+0.90*(v-v0)/(v1-v0)
# rim UVs -> solid swatches in the bottom strip
SW={'lid':(0.1,0.03),'lip':(0.3,0.03)}
for kind,base,k,_ in rim_info: U[base:base+k]=SW[kind]
for kind,base,k,loop in rim_info: pass
# --- rasterise face triangles (patch+bridge only) into UV space
TS=2048
Fr=Ff[:len(FP)+len(FB)]
tid=np.full((TS,TS),-1,np.int64); bary=np.zeros((TS,TS,3),np.float32)
Up=U*[TS,TS]; Up[:,1]=TS-Up[:,1]   # image rows top-down (v up)
for k,f in enumerate(Fr):
    p=Up[f]; mn=np.floor(p.min(0)).astype(int); mx=np.ceil(p.max(0)).astype(int)
    xs=np.arange(max(mn[0],0),min(mx[0]+1,TS)); ys=np.arange(max(mn[1],0),min(mx[1]+1,TS))
    if not len(xs) or not len(ys): continue
    gx,gy=np.meshgrid(xs+0.5,ys+0.5); a,b,c=p
    den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
    if abs(den)<1e-12: continue
    l0=((b[1]-c[1])*(gx-c[0])+(c[0]-b[0])*(gy-c[1]))/den; l1=((c[1]-a[1])*(gx-c[0])+(a[0]-c[0])*(gy-c[1]))/den; l2=1-l0-l1
    m=(l0>=-1e-4)&(l1>=-1e-4)&(l2>=-1e-4)
    yy,xx=(gy[m]-0.5).astype(int),(gx[m]-0.5).astype(int)
    tid[yy,xx]=k; bary[yy,xx]=np.stack([l0[m],l1[m],l2[m]],1)
from scipy.ndimage import map_coordinates
def samp(img,x,y,order):
    return np.stack([map_coordinates(img[...,c],[y,x],order=order,mode='nearest') for c in range(3)],1)
cov=tid>=0; ti=tid[cov]; bb=bary[cov]
def interp(A): return (A[Fr[ti]]*bb[:,:,None]).sum(1)
Pt=interp(Vf); Nt=interp(trimesh.Trimesh(Vf,Ff,process=False).vertex_normals); Nt/=np.linalg.norm(Nt,axis=1,keepdims=True)
print('texels',cov.sum())
# --- v3 colour at the closest point of the original v3 surface
sc3=o3d.t.geometry.RaycastingScene(); sc3.add_triangles(o3d.core.Tensor(V3.astype(np.float32)),o3d.core.Tensor(F3.astype(np.uint32)))
r=sc3.compute_closest_points(o3d.core.Tensor(Pt.astype(np.float32)))
pid=r['primitive_ids'].numpy().astype(np.int64); puv=r['primitive_uvs'].numpy()
uvv=UV3[F3[pid,0]]*(1-puv[:,0:1]-puv[:,1:2])+UV3[F3[pid,1]]*puv[:,0:1]+UV3[F3[pid,2]]*puv[:,1:2]
th3,tw3=T3.shape[:2]
col3=samp(T3,uvv[:,0]*tw3-0.5,uvv[:,1]*th3-0.5,1)
# --- photo colour, registered camera + landmark residual warp
ph=np.asarray(Image.open(W+'photos/front_u.png').convert('RGB')).astype(np.float32)
cz=np.load(W+'photo_cam.npz'); K,Rc,tc=cz['K'],cz['R'],cz['t']
def proj(Pw): pc=Pw@Rc.T+tc; return (pc[:,:2]/pc[:,2:3])*[K[0,0],K[1,1]]+[K[0,2],K[1,2]], pc
Lp=np.load(W+'photo_lm.npy')[:468,:2]; pp,_=proj(P); res=Lp-pp
res_v=np.zeros((nall,2)); res_v[:n]=Sop@res   # bridge/rims: no correction
uvp,pc=proj(Pt); uvp+= (res_v[Fr[ti]]*bb[:,:,None]).sum(1)
C=-Rc.T@tc; vdir=C-Pt; vdir/=np.linalg.norm(vdir,axis=1,keepdims=True); ndv=(Nt*vdir).sum(1)
# visibility per vertex by ray cast to the camera (patch + head)
scH=o3d.t.geometry.RaycastingScene(); scH.add_triangles(o3d.core.Tensor(S.astype(np.float32)),o3d.core.Tensor(Fa.astype(np.uint32))); scH.add_triangles(o3d.core.Tensor(Vf.astype(np.float32)),o3d.core.Tensor(Ff.astype(np.uint32)))
dv=C-Vf; L_=np.linalg.norm(dv,axis=1); rays=np.concatenate([Vf+dv/L_[:,None]*0.002,dv/L_[:,None]],1).astype(np.float32)
hit=scH.cast_rays(o3d.core.Tensor(rays))['t_hit'].numpy(); visv=(hit>=L_-0.01).astype(float)
vis=(visv[Fr[ti]]*bb).sum(1)
colp=samp(ph,uvp[:,0],uvp[:,1],3)
# boundary ramp: weight 0 at the patch oval, 1 from ~12 mm inside
ovd=np.full(nall,1.0); dpt=trimesh.proximity.closest_point(trimesh.Trimesh(Vf[loops[0]],np.zeros((0,3),int),process=False),Vf[:1]) if False else None
from scipy.spatial import cKDTree
dO=cKDTree(Vf[loops[0]]).query(Vf)[0]; dO[n:n+nb]=0
ramp_v=np.clip((dO-0.004)/0.012,0,1); ramp=(ramp_v[Fr[ti]]*bb).sum(1)
wp=np.clip((ndv-0.08)/0.42,0,1)**1.2*vis*ramp
# exposure match photo -> v3 on well-seen texels
sel=wp>0.8
gain=np.median(col3[sel],0)/np.maximum(np.median(colp[sel],0),1); print('photo gain',gain)
colp=colp*gain
# harmonise v3 colour to the photo with a smooth difference field (removes the two-tone side), fading out at the oval
def gsm(vals,w,sig):
    A=np.zeros((TS,TS,3),np.float32); Wt=np.zeros((TS,TS),np.float32); A[cov]=vals*w[:,None]; Wt[cov]=w
    A=np.stack([gaussian_filter(A[...,c],sig) for c in range(3)],-1); Wt=gaussian_filter(Wt,sig); return (A/np.maximum(Wt,1e-6)[...,None])[cov], Wt[cov]
wd=(wp>0.3).astype(np.float32)
D1,w1=gsm(colp-col3,wd,40); D2,_=gsm(colp-col3,wd,160)
Dm=np.where((w1>0.02)[:,None],D1,D2)
hr=np.clip((dO-0.002)/0.015,0,1); hr=(hr[Fr[ti]]*bb).sum(1)
col3=col3+Dm*hr[:,None]
col=col3*(1-wp[:,None])+colp*wp[:,None]
img=np.zeros((TS,TS,3),np.float32); img[cov]=col
# swatches: lid rim = skin near eyes, lip rim = inner lip colour
eyeband=wp>0.5
skin=np.median(col[eyeband],0)
lipc=np.array([150,85,85.])
img[TS-int(0.06*TS):,:int(0.2*TS)]=skin*0.8; img[TS-int(0.06*TS):,int(0.2*TS):int(0.4*TS)]=lipc*0.7
# pad uncovered texels
m=~cov; m[TS-int(0.06*TS):,:int(0.4*TS)]=False
_,ind=distance_transform_edt(m,return_indices=True); img=img[ind[0],ind[1]]
Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save(W+'face_tex.png')
np.savez(W+'face_prim.npz',V=Vf,F=Ff,UV=U,n=n,nb=nb,B=B,rims=np.array([(0 if k=='lid' else 1,b,c) for k,b,c,_ in rim_info]),hc=hc)
print('face prim verts',len(Vf),'tris',len(Ff))
