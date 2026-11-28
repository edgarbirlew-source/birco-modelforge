# render textured mesh views (raycast) : view.py tex.png out.jpg [mode]
import sys; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
g,v,T=load_mesh(); sc=scene_of(v,g.faces)
mode=sys.argv[3] if len(sys.argv)>3 else 'new'
if mode=='new':
    Z=np.load('/tmp/claude-0/cohen/work/uv.npz'); uvf=Z['uvs'][Z['ind']]; tex=np.asarray(Image.open(sys.argv[1]).convert('RGB'))
    flip=False
else:
    uvo=np.asarray(g.visual.uv); uvf=uvo[g.faces].copy(); uvf[...,1]=1-uvf[...,1]; tex=np.asarray(g.visual.material.baseColorTexture.convert('RGB'))
th,tw=tex.shape[:2]
def shot(yaw,pitch,ty,d,w,h,f):
    tgt=np.array([0,ty,0.0]); C=tgt+d*np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),np.cos(yaw)*np.cos(pitch)])
    z=tgt-C; z/=np.linalg.norm(z); x=np.cross(z,[0,1,0]); x/=np.linalg.norm(x); y=np.cross(z,x)
    E=np.eye(4); E[:3,:3]=np.stack([x,y,z]); E[:3,3]=-E[:3,:3]@C
    K=np.array([[f,0,w/2],[0,f,h/2],[0,0,1.0]])
    r=sc.cast_rays(sc.create_rays_pinhole(o3d.core.Tensor(K),o3d.core.Tensor(E),w,h))
    hit=np.isfinite(r['t_hit'].numpy()); pid=r['primitive_ids'].numpy().astype(np.int64); bu=r['primitive_uvs'].numpy()
    out=np.full((h,w,3),(40,48,64),np.uint8)
    p=pid[hit]; b1=bu[hit][:,0]; b2=bu[hit][:,1]; b0=1-b1-b2
    uv=uvf[p,0]*b0[:,None]+uvf[p,1]*b1[:,None]+uvf[p,2]*b2[:,None]
    c=tex[np.clip((uv[:,1]*th).astype(int),0,th-1),np.clip((uv[:,0]*tw).astype(int),0,tw-1)].astype(float)
    n=r['primitive_normals'].numpy()[hit]; L=-z; sh=0.55+0.45*np.clip((n@L),0,1)
    out[hit]=np.clip(c*sh[:,None],0,255)
    return out
views=[]
row1=[shot(np.radians(a),0.05,0.78,3.2,300,560,1000) for a in (0,45,90,180,270)]
row2=[shot(np.radians(a),0.05,1.36,0.75,300,560,1000) for a in (0,30,90,180,330)]
Image.fromarray(np.concatenate([np.concatenate(row1,1),np.concatenate(row2,1)],0)).save(sys.argv[2],quality=90)
