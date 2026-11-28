# Assemble and write the private preview GLB
import sys, io, os
from base import *
from gltfw import GLB
from scipy.spatial.transform import Rotation as Rot
OUT=sys.argv[1] if len(sys.argv)>1 else W+'cohen_face_v1.glb'
V3,UV3,F3,tex3=load_v3()
Z=np.load(W+'smooth.npz'); S=Z['S']; inv=Z['inv']
pz=np.load(W+'patch.npz',allow_pickle=True); X=pz['X']; loops=[np.array(l) for l in pz['loops']]
fp=np.load(W+'face_prim.npz'); Vf=fp['V']; Ff=fp['F']; UVf=fp['UV']; n=int(fp['n']); nb=int(fp['nb']); B=fp['B']
az=np.load(W+'assembled.npz'); fa_ids=az['fa_ids']
rg=np.load(W+'rig.npz'); NAMES=list(rg['names']); Dface=rg['Dface']; Dav=rg['Davatar']; skin=set(rg['skin_ids'].tolist())
fwd,upv,rgt=rg['fwd'],rg['upv'],rg['rgt']; mc=rg['mc']; piv=rg['piv_w']; JAW=float(rg['JAW']); R=rg['R']; sc=float(rg['sc'])
K=len(NAMES)
# relaxed rest lids: the upper lids sit a little lower (as in the clip); blink still closes fully
bl=[NAMES.index('eyeBlinkLeft'),NAMES.index('eyeBlinkRight')]
REST=0.30
Vf=Vf+REST*(Dface[bl[0]]+Dface[bl[1]]); S=S+REST*(Dav[bl[0]]+Dav[bl[1]])
Dface=Dface.copy(); Dav=Dav.copy()
for j in bl: Dface[j]*=(1-REST); Dav[j]*=(1-REST)
# ---------- welded normals over avatar + face (bridge verts shared) ----------
NA=len(S); extra=len(Vf)-nb   # face verts that are not bridge
gid=np.zeros(len(Vf),np.int64); nonb=np.r_[np.arange(n),np.arange(n+nb,len(Vf))]
gid[nonb]=NA+np.arange(len(nonb)); gid[n:n+nb]=B
Fav=inv[F3[fa_ids]]
def normals(Pa,Pf):
    G=np.zeros((NA+len(nonb),3)); G[:NA]=Pa; G[NA:]=Pf[nonb]
    FF=np.concatenate([Fav,gid[Ff]])
    m=trimesh.Trimesh(G,FF,process=False); return np.asarray(m.vertex_normals)
N0=normals(S,Vf)
def nface(P): return P   # placeholder
# ---------- split avatar faces: head skin (moves) vs body (static) ----------
fav=F3[fa_ids]; moving=np.array([any(inv[v] in skin for v in f) for f in fav])
def sub(faces):
    u,ix=np.unique(faces,return_inverse=True); return u,ix.reshape(-1,3)
g=GLB()
buf=io.BytesIO(); tex3.save(buf,'JPEG',quality=92); t_body=g.image(buf.getvalue())
buf=io.BytesIO(); Image.open(W+'face_tex.png').save(buf,'JPEG',quality=93); t_face=g.image(buf.getvalue())
m_body=g.material('cohen_skin_cloth',tex=t_body,rough=0.85)
m_face=g.material('cohen_face',tex=t_face,rough=0.62)
nodes_head=[]
ub,Fb=sub(fav[~moving]); mb=g.mesh('body',S[inv[ub]],Fb,N0[inv[ub]],UV3[ub],m_body)
us,Fs=sub(fav[moving])
# targets
tg_skin=[];tg_face=[]
for k in range(K):
    Pa=S+Dav[k]; Pf=Vf+Dface[k]; Nk=normals(Pa,Pf)
    tg_skin.append({'POSITION':Dav[k][inv[us]],'NORMAL':(Nk-N0)[inv[us]]})
    tg_face.append({'POSITION':Dface[k],'NORMAL':(Nk-N0)[gid]})
ms=g.mesh('head_skin',S[inv[us]],Fs,N0[inv[us]],UV3[us],m_body,tg_skin,NAMES)
mf=g.mesh('face',Vf,Ff,N0[gid],np.stack([UVf[:,0],1-UVf[:,1]],1),m_face,tg_face,NAMES)
print('body tris',len(Fb),'head_skin tris',len(Fs),'face tris',len(Ff))
# ---------- mouth interior ----------
def frame(P): return mc+P[:,0:1]*rgt+P[:,1:2]*upv+P[:,2:3]*fwd
def ellipsoid(c,r,nu=32,nv=20,inward=False):
    th=np.linspace(0,np.pi,nv); ph=np.linspace(0,2*np.pi,nu,endpoint=False)
    T,Pp=np.meshgrid(th,ph,indexing='ij'); P=np.stack([np.sin(T)*np.cos(Pp)*r[0],np.cos(T)*r[1],np.sin(T)*np.sin(Pp)*r[2]],-1).reshape(-1,3)+c
    F=[]
    for i in range(nv-1):
        for j in range(nu):
            a=i*nu+j; b=i*nu+(j+1)%nu; c_=(i+1)*nu+j; d=(i+1)*nu+(j+1)%nu; F+=[[a,c_,b],[b,c_,d]]
    F=np.array(F)[:,::-1]   # outward by default
    if inward: F=F[:,::-1]
    return P,F
def arch_slab(y0,y1,zoff,half=0.0215,k=17.0,th=0.0025,nx=40,ny=6):
    xs=np.linspace(-half,half,nx); ys=np.linspace(y1,y0,ny)
    Pf=[];Pb=[]
    for yy in ys:
        for xx in xs:
            zz=zoff-k*xx*xx; Pf.append([xx,yy,zz]); Pb.append([xx*0.93,yy,zz-th])
    P=np.array(Pf+Pb); F=[]; o=len(Pf)
    for i in range(ny-1):
        for j in range(nx-1):
            a=i*nx+j;b=a+1;c=a+nx;d=c+1
            F+=[[a,b,c],[b,d,c],[o+a,o+c,o+b],[o+b,o+c,o+d]]
    for j in range(nx-1):   # edges top/bottom
        for row in (0,ny-1):
            a=row*nx+j;b=a+1; F+=[[a,o+a,b],[b,o+a,o+b]] if row==0 else [[a,b,o+a],[b,o+b,o+a]]
    # tooth gaps shading via UV u across x
    U=np.stack([np.r_[(np.tile(xs,ny)-(-half))/(2*half),(np.tile(xs,ny)-(-half))/(2*half)],np.r_[np.repeat(np.linspace(0,1,ny),nx),np.repeat(np.linspace(0,1,ny),nx)]],1)
    return P,np.array(F),U
lw=float(rg['lipw'])
up_P,up_F,up_U=arch_slab(0.0075,-0.0012,-0.0050)
lo_P,lo_F,lo_U=arch_slab(-0.0006,-0.0095,-0.0078,half=0.019)
to_P,to_F=ellipsoid(np.array([0,-0.0115,-0.024]),np.array([0.0165,0.0055,0.019]))
cv_P,cv_F=ellipsoid(np.array([0,-0.006,-0.027]),np.array([0.029,0.026,0.027]),inward=True)
# teeth texture: separations between incisors
tw=np.ones((64,512,3),np.float32)*np.array([236,230,214])
ux=np.linspace(0,1,512); gaps=np.zeros(512)
for e in np.cumsum([0,0.09,0.11,0.12,0.12,0.12,0.12,0.11,0.09])[1:-1]: gaps+=np.exp(-((ux-e)/0.004)**2)
tw*=(1-0.35*gaps)[None,:,None]; tw[:,:]*=np.linspace(0.92,1.0,64)[:,None,None]
buf=io.BytesIO(); Image.fromarray(tw.astype(np.uint8)).save(buf,'PNG'); t_teeth=g.image(buf.getvalue(),'image/png')
m_teeth=g.material('teeth',tex=t_teeth,rough=0.35); m_tongue=g.material('tongue',(0.46,0.20,0.21,1),rough=0.55); m_cav=g.material('mouth_inside',(0.10,0.035,0.035,1),rough=0.95)
Rw=lambda ang: R@Rot.from_rotvec([ang,0,0]).as_matrix()@R.T
def jaw_targets(P):
    out=[]
    for nm in NAMES:
        d=np.zeros_like(P)
        if nm=='jawOpen': d=(piv+(P-piv)@Rw(JAW).T)-P
        if nm=='jawLeft': d[:]=rgt*0.35*sc
        if nm=='jawRight': d[:]=-rgt*0.35*sc
        if nm=='mouthClose': pass
        out.append({'POSITION':d})
    return out
import open3d as o3d
_sk=o3d.t.geometry.RaycastingScene(); NSK=len(Ff)-sum(int(c)*2 for _,_,c in fp['rims']); FfS=Ff[:NSK]
_sk.add_triangles(o3d.core.Tensor(Vf.astype(np.float32)),o3d.core.Tensor(FfS.astype(np.uint32)))
_sk.add_triangles(o3d.core.Tensor(S.astype(np.float32)),o3d.core.Tensor(Fav.astype(np.uint32)))
_skm=trimesh.Trimesh(np.concatenate([Vf,S]),np.concatenate([FfS,Fav+len(Vf)]),process=False); _skn=np.asarray(_skm.face_normals)
_rs=o3d.t.geometry.RaycastingScene(); _rs.add_triangles(o3d.core.Tensor(Vf.astype(np.float32)),o3d.core.Tensor(Ff.astype(np.uint32))); _rs.add_triangles(o3d.core.Tensor(S.astype(np.float32)),o3d.core.Tensor(Fav.astype(np.uint32)))
def behind(Pw,margin):
    if margin<0: return Pw,0
    for it in range(40):
        rays=np.concatenate([Pw,np.repeat(fwd[None],len(Pw),0)],1).astype(np.float32)
        th=_rs.cast_rays(o3d.core.Tensor(rays))['t_hit'].numpy()
        bad=~(th>margin)
        if it==0: print('   visible-from-front verts',bad.sum(),'of',len(Pw))
        if not bad.any(): return Pw,it
        Pw=Pw-fwd*0.0005
    return Pw,it
def mk(name,P,F,mat,U=None,moving=False,margin=0.0015):
    Pw,it=behind(frame(P),margin); print(name,'pushed back',np.round(np.linalg.norm((Pw-frame(P))[0])*1000,1),'mm'); m=trimesh.Trimesh(Pw,F,process=False)
    return g.mesh(name,Pw,F,np.asarray(m.vertex_normals),U,mat,jaw_targets(Pw) if moving else None,NAMES if moving else None)
mi_up=mk('teeth_upper',up_P,up_F,m_teeth,up_U); mi_lo=mk('teeth_lower',lo_P,lo_F,m_teeth,lo_U,True)
mi_to=mk('tongue',to_P,to_F,m_tongue,None,True); mi_cv=mk('mouth_inside',cv_P,cv_F,m_cav,margin=-1)
# ---------- eyes ----------
ph=np.asarray(Image.open(W+'photos/front_u.png').convert('RGB')).astype(float); Lp=np.load(W+'photo_lm.npy')
def iris_colour(ci,ring):
    c=Lp[ci,:2]; r=np.linalg.norm(Lp[ring,:2]-c,axis=1).mean()
    yy,xx=np.mgrid[int(c[1]-r):int(c[1]+r)+1,int(c[0]-r):int(c[0]+r)+1]; d=np.hypot(xx-c[0],yy-c[1])
    px=ph[yy[(d<r*0.85)&(d>r*0.35)],xx[(d<r*0.85)&(d>r*0.35)]]; b=px.mean(1); sel=(b>np.percentile(b,30))&(b<np.percentile(b,85))
    return px[sel].mean(0)
ic=np.array([62.,72.,80.])*0.8  # measured on clip frame 1 (photo irises are ~10 px)
print('iris colour from photo',ic.round(0))
ES=512; yy,xx=np.mgrid[0:ES,0:ES]; rr=np.hypot(xx-ES/2+0.5,yy-ES/2+0.5)/(ES/2)
r_iris=5.9/11.8; r_pup=2.0/11.8
rng=np.random.default_rng(3); ang=np.arctan2(yy-ES/2,xx-ES/2)
fib=0.85+0.15*np.sin(ang*60+rng.normal(0,1,(ES,ES))*0.5)*np.sin(ang*23)
irisC=ic
img=np.zeros((ES,ES,3)); scl=np.array([214,206,200.])
img[:]=scl*(1-0.30*np.clip((rr-0.45)/0.55,0,1)[...,None])*(1-0.22*np.clip((-(yy-ES/2)/(ES/2)-0.15)/0.6,0,1))[...,None]
t=np.clip((rr/r_iris),0,1)
iris=irisC*(0.55+0.55*t[...,None])*fib[...,None]
limb=np.clip((rr-r_iris*0.86)/(r_iris*0.14),0,1)[...,None]
iris=iris*(1-0.65*limb)*(1-0.25*np.clip((-(yy-ES/2)/(ES/2))/0.5,0,1))[...,None]
img=np.where((rr<r_iris)[...,None],iris,img)
img=np.where((rr<r_pup)[...,None],np.array([14,12,12.]),img)
edge=np.exp(-((rr-r_iris)/0.012)**2)[...,None]; img=img*(1-0.5*edge)
buf=io.BytesIO(); Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save(buf,'PNG'); t_eye=g.image(buf.getvalue(),'image/png')
m_eye=g.material('eye',tex=t_eye,rough=0.22)
eye_nodes={}
for k,side in enumerate(('L','R')):
    e=rg['eyes'][k]; ctr=e[:3]; r=e[3]; gz=e[4:7]
    P,F=ellipsoid(np.zeros(3),np.array([r,r,r]),48,32)
    # ellipsoid() puts poles on y; rotate so the pole is +z (front)
    P=P@Rot.from_rotvec([np.pi/2,0,0]).as_matrix().T
    U=np.stack([0.5+P[:,0]/r*0.5,0.5-P[:,1]/r*0.5],1); U[P[:,2]<0]=[0.02,0.5]
    nn=P/np.linalg.norm(P,axis=1,keepdims=True)
    me=g.mesh('eyeball.'+side,P,F,nn,U,m_eye)
    # rest orientation: +z -> gaze, keeping head up as up
    zax=gz; xax=np.cross(upv,zax); xax/=np.linalg.norm(xax); yax=np.cross(zax,xax)
    q=Rot.from_matrix(np.stack([xax,yax,zax],1)).as_quat()
    nE=g.node('eyeball.'+side+'.mesh',mesh=me)
    eye_nodes[side]=g.node('eye.'+side,children=[nE],t=ctr,r=q,extras={'rest':list(map(float,q))})
# ---------- nodes ----------
nb_=g.node('body',mesh=mb)
kids=[g.node('head_skin',mesh=ms),g.node('face',mesh=mf),g.node('teeth_upper',mesh=mi_up),g.node('teeth_lower',mesh=mi_lo),g.node('tongue',mesh=mi_to),g.node('mouth_inside',mesh=mi_cv),eye_nodes['L'],eye_nodes['R']]
head=g.node('head',children=kids)
root=g.node('cohen_face_preview',children=[nb_,head],root=True,extras={'faceRig':{'targets':NAMES,'eyes':['eye.L','eye.R'],'morphNodes':['head_skin','face','teeth_lower','tongue'],'up':[float(x) for x in upv],'right':[float(x) for x in rgt],'source':'ModelForge face rig v1 on cohen_avatar_v3 (private preview)'}})
NODE={nm:i for i,nm in enumerate([n['name'] for n in g.j['nodes']])}
# ---------- animations ----------
if os.path.exists(W+'anims.npz'):
    A=np.load(W+'anims.npz',allow_pickle=True)
    for name in A['names']:
        t=A[name+'_t']; Wt=A[name+'_w']  # (T,K) in NAMES order
        eL=A[name+'_eL']; eR=A[name+'_eR']   # (T,2) yaw,pitch degrees (yaw + = toward subject's left)
        ch=[]
        for nm in ('head_skin','face','teeth_lower','tongue'): ch.append((NODE[nm],'weights',t,Wt.reshape(-1),'LINEAR'))
        for side,E in (('L',eL),('R',eR)):
            rest=Rot.from_quat(g.j['nodes'][NODE['eye.'+side]]['rotation'])
            # rotate in the head frame: yaw about up axis, pitch about right axis
            qs=[]
            for yaw,pit in E:
                Rh=Rot.from_rotvec(upv*np.radians(yaw))*Rot.from_rotvec(-rgt*np.radians(pit))
                qs.append((Rh*rest).as_quat())
            qs=np.array(qs)
            for i in range(1,len(qs)):
                if (qs[i]*qs[i-1]).sum()<0: qs[i]*=-1
            ch.append((NODE['eye.'+side],'rotation',t,qs,'LINEAR'))
        g.animation(str(name),ch)
g.save(OUT); print('wrote',OUT,os.path.getsize(OUT)//1024,'KB')
