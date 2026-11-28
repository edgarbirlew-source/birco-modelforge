import sys, json, glob, time, os; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
from PIL import Image
import cv2
Image.MAX_IMAGE_PIXELS=None
S=int(sys.argv[1]) if len(sys.argv)>1 else 4096
PH=[int(a) for a in sys.argv[2].split(',')] if len(sys.argv)>2 else None
g,v,T=load_mesh(); f=g.faces
sc=scene_of(v,f)
vn=np.asarray(trimesh.Trimesh(g.vertices,g.faces,process=False).vertex_normals)
uvold=np.asarray(g.visual.uv) if not os.environ.get('MESH') else None; told=None if os.environ.get('MESH') else np.asarray(g.visual.material.baseColorTexture.convert('RGB')).astype(np.float32)
Z=np.load('/tmp/claude-0/cohen/work/uv.npz'); vmap,ind,uvs=Z['vmap'],Z['ind'],Z['uvs']
assert len(ind)==len(f)
# 1. rasterize triangle ids in uv space
t0=time.time()
ids=np.full((S,S),-1,np.int32)
P=np.round(uvs*S*16-8).astype(np.int32)   # pixel centres at +0.5, shift 4 bits
idimg=np.full((S,S),-1.0,np.float32)
for i,tri in enumerate(ind):
    cv2.fillConvexPoly(idimg,P[tri],float(i),lineType=8,shift=4)
ids=idimg.astype(np.int32); del idimg
rr,cc=np.nonzero(ids>=0); fi=ids[rr,cc]
print('raster',time.time()-t0,'texels',len(fi)); sys.stdout.flush()
# barycentrics
q=np.stack([(cc+0.5)/S,(rr+0.5)/S],1)
a=uvs[ind[fi,0]]; b=uvs[ind[fi,1]]; c=uvs[ind[fi,2]]
v0=b-a; v1=c-a; v2=q-a
d00=(v0*v0).sum(1); d01=(v0*v1).sum(1); d11=(v1*v1).sum(1); d20=(v2*v0).sum(1); d21=(v2*v1).sum(1)
den=d00*d11-d01*d01; den[np.abs(den)<1e-20]=1e-20
l1=(d11*d20-d01*d21)/den; l2=(d00*d21-d01*d20)/den; l0=1-l1-l2
L=np.clip(np.stack([l0,l1,l2],1),0,None); L/=L.sum(1,keepdims=True)+1e-12
Ls=L*0.8+0.2/3   # shrunk toward centroid for old-texture lookup
F=f[fi]
Pw=(v[F]*L[:,:,None]).sum(1)
Nw=(vn[F]*L[:,:,None]).sum(1); Nw/=np.linalg.norm(Nw,axis=1,keepdims=True)+1e-9
# old colour
if os.environ.get('MESH'):
    go,vo,_=load_mesh(ORIG); so=scene_of(vo,go.faces)
    cp=so.compute_closest_points(o3d.core.Tensor(Pw.astype(np.float32)))
    pid=cp['primitive_ids'].numpy().astype(np.int64); bu=cp['primitive_uvs'].numpy()
    Lo=np.stack([1-bu[:,0]-bu[:,1],bu[:,0],bu[:,1]],1); Lo=np.clip(Lo,0,None); Lo=Lo*0.8+0.2/3
    uvold=np.asarray(go.visual.uv); told=np.asarray(go.visual.material.baseColorTexture.convert('RGB')).astype(np.float32)
    uo=(uvold[go.faces[pid]]*Lo[:,:,None]).sum(1)
else:
    uo=(uvold[F]*Ls[:,:,None]).sum(1)
ho,wo=told.shape[:2]
oc=told[np.clip(((1-uo[:,1])*ho).astype(int),0,ho-1),np.clip((uo[:,0]*wo).astype(int),0,wo-1)]
np.savez('/tmp/claude-0/cohen/work/texels_%d.npz'%S,rr=rr,cc=cc,Pw=Pw.astype(np.float32),Nw=Nw.astype(np.float32),oc=oc.astype(np.uint8),fi=fi)
print('texels saved',time.time()-t0)
