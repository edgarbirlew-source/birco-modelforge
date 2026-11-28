# Step C: colour the hand (skin matched to the face texture, pinker palm, nails, knuckle tint, crease occlusion, soft
# mottling), place it at both wrists (right hand = mirror), write v6/hand_{L,R}.npz + v6/finger_joints.json
import numpy as np, json, trimesh, open3d as o3d
C='/tmp/claude-0/cohen/'; OUT=C+'v6/'
m=trimesh.load(OUT+'mh_hand_L.ply',process=False); P=np.asarray(m.vertices); F=np.asarray(m.faces)
Jl=json.load(open(OUT+'mh_joints_local.json')); Jl={k:np.array(v) for k,v in Jl.items()}
n=len(P); N=trimesh.Trimesh(P,F,process=False).vertex_normals
SKIN=np.array([0.62,0.46,0.42]); PALM=np.array([0.68,0.50,0.47]); NAIL=np.array([0.76,0.62,0.60])
col=np.tile(SKIN,(n,1))
# palm side (normal toward +X, the palm) a little pinker and lighter
pal=np.clip((N[:,0]-0.1)/0.6,0,1)*(P[:,1]>0.0); col=col*(1-pal[:,None])+PALM*pal[:,None]
def segd(Q,a,b):
    ab=b-a; t=np.clip((Q-a)@ab/(ab@ab),0,1); return np.linalg.norm(Q-(a+t[:,None]*ab),axis=1),t
# knuckles: redder on the back of each joint
for f,pts in Jl.items():
    for k in range(1,3 if f=='thumb' else 3):
        d=np.linalg.norm(P-pts[k],axis=1); w=np.exp(-(d/0.007)**2)*np.clip(-N[:,0]+0.2,0,1)*0.5
        col=col*(1-w[:,None])+(col*np.array([1.06,0.92,0.92]))*w[:,None]
# nails: on the back of the last segment, outer 55 percent
for f,pts in Jl.items():
    a,b=pts[2],pts[3]; d,t=segd(P,a,b); ax=(b-a)/np.linalg.norm(b-a)
    back=np.array([-1.0,0,0]) if f!='thumb' else np.array([-0.6,0,0.8]); back-=ax*(back@ax); back/=np.linalg.norm(back)
    nm=(t>0.42)&(N@back>0.45)&(d<0.012)
    # the nail is narrower than the finger: keep the middle of the back
    side=np.cross(ax,back); off=np.abs((P-a)@side); nm&=off<0.0048
    col[nm]=NAIL; tip=nm&(t>0.93); col[tip]=NAIL*1.08
# crease / cavity occlusion
mesh=o3d.t.geometry.TriangleMesh(); mesh.vertex.positions=o3d.core.Tensor(P.astype(np.float32)); mesh.triangle.indices=o3d.core.Tensor(F.astype(np.int32))
sc=o3d.t.geometry.RaycastingScene(); sc.add_triangles(mesh)
rng=np.random.default_rng(1); K=48; dirs=rng.normal(size=(K,3)); dirs/=np.linalg.norm(dirs,axis=1,keepdims=True)
occ=np.zeros(n)
for d in dirs:
    s=np.sign(N@d)[:,None]; dd=d[None]*s; o=P+N*0.0004
    r=sc.cast_rays(o3d.core.Tensor(np.hstack([o,dd]).astype(np.float32)))['t_hit'].numpy()
    occ+=(r<0.02)*np.abs(N@d)
occ/= (K/2)
ao=np.clip(1-0.55*occ,0.55,1); col*=ao[:,None]
# soft mottling
nz=np.sin(P[:,0]*310+1.3)*np.sin(P[:,1]*270+0.4)*np.sin(P[:,2]*290+2.1); col*=(1+0.035*nz)[:,None]
col=np.clip(col,0,1)
J=json.load(open(C+'v4/joints_arm.json')); res={}
names={'thumb':'thumb','index':'index','middle':'middle','ring':'ring','pinky':'pinky'}
for side,key in (('L','R'),('R','L')):   # joints_arm uses R for +x (= Cohen's left)
    el=np.array(J['elbow.'+key]); wr=np.array(J['wrist.'+key]); Y=wr-el; Y/=np.linalg.norm(Y)
    sx=1 if side=='L' else -1
    X=np.array([-sx,0,0.0]); X-=Y*(X@Y); X/=np.linalg.norm(X); Z=np.cross(X,Y)
    if Z[2]<0: Z=-Z
    M=np.stack([X,Y,Z],1); T=lambda Q:(np.asarray(Q)@M.T)+wr
    f=F if np.linalg.det(M)>0 else F[:,::-1]
    np.savez(OUT+'hand_%s.npz'%side,v=T(P),f=f,col=col)
    res[side]={'%s%d'%(names[k],i+1):[T(Jl[k][i][None])[0].tolist(),T(Jl[k][i+1][None])[0].tolist()] for k in Jl for i in range(3)}
json.dump(res,open(OUT+'finger_joints.json','w'),indent=1)
print('ok',n,len(F),'occ mean',occ.mean().round(3))
