# raycast render of a multi-part GLB: rview.py in.glb out.jpg '[[yaw_deg,pitch,ty,d,w,h,f],...]'
import sys, json, numpy as np, trimesh, open3d as o3d
from PIL import Image
s=trimesh.load(sys.argv[1])
V=[];F=[];UV=[];COL=[];TEXI=[];texs=[];N=[];off=0
for name,g in s.geometry.items():
    T=s.graph[[n for n in s.graph.nodes_geometry if s.graph[n][1]==name][0]][0]
    v=trimesh.transform_points(g.vertices,T); V.append(v); F.append(g.faces+off); N.append(trimesh.Trimesh(v,g.faces,process=False).vertex_normals)
    mat=g.visual.material
    if getattr(mat,'baseColorTexture',None) is not None:
        texs.append(np.asarray(mat.baseColorTexture.convert('RGB'))); UV.append(np.asarray(g.visual.uv)); COL.append(np.zeros((len(v),3))); TEXI.append(np.full(len(g.faces),len(texs)-1))
    else:
        c=np.array(mat.baseColorFactor[:3],float)*(255 if np.max(mat.baseColorFactor[:3])<=1.0 else 1); UV.append(np.zeros((len(v),2))); COL.append(np.tile(c,(len(v),1))); TEXI.append(np.full(len(g.faces),-1))
    off+=len(v)
V=np.concatenate(V);F=np.concatenate(F);UV=np.concatenate(UV);COL=np.concatenate(COL);TEXI=np.concatenate(TEXI);N=np.concatenate(N)
sc=o3d.t.geometry.RaycastingScene(); m=o3d.t.geometry.TriangleMesh(); m.vertex.positions=o3d.core.Tensor(V.astype(np.float32)); m.triangle.indices=o3d.core.Tensor(F.astype(np.int32)); sc.add_triangles(m)
def shot(yaw,pitch,ty,d,w,h,fo):
    yaw=np.radians(yaw); tgt=np.array([0,ty,0.0]); C=tgt+d*np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),np.cos(yaw)*np.cos(pitch)])
    z=tgt-C; z/=np.linalg.norm(z); x=np.cross(z,[0,1,0]); x/=np.linalg.norm(x); y=np.cross(z,x)
    E=np.eye(4); E[:3,:3]=np.stack([x,y,z]); E[:3,3]=-E[:3,:3]@C
    K=np.array([[fo,0,w/2],[0,fo,h/2],[0,0,1.0]])
    r=sc.cast_rays(sc.create_rays_pinhole(o3d.core.Tensor(K),o3d.core.Tensor(E),w,h))
    hit=np.isfinite(r['t_hit'].numpy()); pid=r['primitive_ids'].numpy().astype(np.int64)[hit]; bu=r['primitive_uvs'].numpy()[hit]
    b=np.stack([1-bu[:,0]-bu[:,1],bu[:,0],bu[:,1]],1); fv=F[pid]
    n=(N[fv]*b[...,None]).sum(1); n/=np.linalg.norm(n,axis=1,keepdims=True)
    c=(COL[fv]*b[...,None]).sum(1); ti=TEXI[pid]
    for k,tx in enumerate(texs):
        sel=ti==k; uv=(UV[fv[sel]]*b[sel][...,None]).sum(1); th,tw=tx.shape[:2]
        c[sel]=tx[np.clip(((uv[:,1])*th).astype(int),0,th-1) if False else np.clip(((1-uv[:,1])*th).astype(int),0,th-1),np.clip((uv[:,0]*tw).astype(int),0,tw-1)]
    L=-z+np.array([0,0.6,0]); L/=np.linalg.norm(L); sh=0.45+0.55*np.clip(n@L,0,1)
    out=np.full((h,w,3),(58,64,78),np.uint8); out[hit]=np.clip(c*sh[:,None],0,255); return out
spec=json.loads(sys.argv[3])
Image.fromarray(np.concatenate([shot(*a) for a in spec],1)).save(sys.argv[2],quality=90)
