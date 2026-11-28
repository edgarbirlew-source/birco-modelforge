import numpy as np, trimesh, pygltflib, io
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
W='/home/claude/work/'
def load_v3():
    g=pygltflib.GLTF2().load(W+'cohen_avatar_v3.glb'); b=g.binary_blob()
    def acc(i):
        a=g.accessors[i]; bv=g.bufferViews[a.bufferView]; n={'SCALAR':1,'VEC2':2,'VEC3':3}[a.type]
        dt={5126:np.float32,5125:np.uint32,5123:np.uint16}[a.componentType]
        return np.frombuffer(b,dt,a.count*n,bv.byteOffset+(a.byteOffset or 0)).reshape(a.count,n) if n>1 else np.frombuffer(b,dt,a.count,bv.byteOffset+(a.byteOffset or 0))
    p=g.meshes[0].primitives[0]
    V=acc(p.attributes.POSITION).astype(np.float64); UV=acc(p.attributes.TEXCOORD_0).astype(np.float64); F=acc(p.indices).reshape(-1,3).astype(np.int64)
    M=np.array(g.nodes[0].matrix).reshape(4,4).T
    V=V@M[:3,:3].T+M[:3,3]
    bv=g.bufferViews[g.images[0].bufferView]; tex=Image.open(io.BytesIO(b[bv.byteOffset:bv.byteOffset+bv.byteLength])).convert('RGB')
    return V,UV,F,tex
def weld(V,eps=1e-6):
    q=np.round(V/eps).astype(np.int64); _,idx,inv=np.unique(q,axis=0,return_index=True,return_inverse=True)
    return idx,inv.ravel()
def cam_rays(target,yaw,d,fov,w,h,pitch=0.0):
    t=np.array(target,float); y=np.radians(yaw); p=np.radians(pitch)
    C=t+d*np.array([np.sin(y)*np.cos(p),np.sin(p),np.cos(y)*np.cos(p)])
    z=t-C; z/=np.linalg.norm(z); x=np.cross(z,[0,1,0]); x/=np.linalg.norm(x); up=np.cross(x,z)
    f=(h/2)/np.tan(np.radians(fov)/2)
    return C,x,up,z,f
def pix_dirs(uv,C,x,up,z,f,w,h):
    D=(uv[:,0:1]-w/2)/f*x+(-(uv[:,1:2]-h/2))/f*up+z
    return D/np.linalg.norm(D,axis=1,keepdims=True)
def project(P,C,x,up,z,f,w,h):
    R=P-C; dz=R@z
    return np.stack([R@x/dz*f+w/2, -(R@up)/dz*f+h/2],1), dz
