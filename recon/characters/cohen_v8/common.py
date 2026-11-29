import numpy as np, trimesh, open3d as o3d
W,H=375,500           # fit resolution
FFULL=23/43.267*5000  # px at 3000x4000
import os
ORIG='/tmp/claude-0/cohen/out_gpu/app_model.glb'
def load_mesh(path=None):
    path=path or os.environ.get('MESH',ORIG)
    s=trimesh.load(path)
    name=list(s.geometry)[0]; g=s.geometry[name]
    T=s.graph[s.graph.nodes_geometry[0]][0]
    v=trimesh.transform_points(g.vertices,T)
    return g, v, T
def scene_of(v,f):
    sc=o3d.t.geometry.RaycastingScene()
    m=o3d.t.geometry.TriangleMesh(); m.vertex.positions=o3d.core.Tensor(v.astype(np.float32)); m.triangle.indices=o3d.core.Tensor(f.astype(np.int32))
    sc.add_triangles(m); return sc
def cam(p, w=W, h=H):
    yaw,pitch,roll,d,ty,dx,dy=p
    tgt=np.array([0,ty,0.0])
    C=tgt+d*np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),np.cos(yaw)*np.cos(pitch)])
    z=(tgt-C); z/=np.linalg.norm(z)
    x=np.cross(z,[0,1,0]); x/=np.linalg.norm(x)  # right
    y=np.cross(z,x)                                  # down
    R0=np.stack([x,y,z])
    cr,sr=np.cos(roll),np.sin(roll)
    Rr=np.array([[cr,-sr,0],[sr,cr,0],[0,0,1]])
    R=Rr@R0; t=-R@C
    f=FFULL*w/3000
    K=np.array([[f,0,w/2+dx*w],[0,f,h/2+dy*h],[0,0,1]])
    E=np.eye(4); E[:3,:3]=R; E[:3,3]=t
    return K,E,C
def render(sc,p,w=W,h=H):
    K,E,C=cam(p,w,h)
    rays=sc.create_rays_pinhole(o3d.core.Tensor(K),o3d.core.Tensor(E),w,h)
    r=sc.cast_rays(rays)
    return r
def project(P,p,w,h):
    K,E,C=cam(p,w,h)
    Pc=P@E[:3,:3].T+E[:3,3]
    uv=Pc[:,:2]/Pc[:,2:3]*[K[0,0],K[1,1]]+[K[0,2],K[1,2]]
    return uv,Pc[:,2],C
