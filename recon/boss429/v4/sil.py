"""side / top / front silhouettes: photo build (red) vs model (blue outline), orthographic"""
import sys; sys.path.insert(0,'/home/claude/b4/v4')
from common import *
from PIL import Image, ImageDraw
p=photo(); p.vertices[:,1]-=0.059
M=parts(sys.argv[1]); allm=trimesh.util.concatenate(list(M.values()))
def img(pts, ax, rng, s=200):
    (a0,a1),(b0,b1)=rng; W=int((a1-a0)*s); H=int((b1-b0)*s); im=np.zeros((H,W),bool)
    u=((pts[:,ax[0]]-a0)*s).astype(int); v=(H-1-(pts[:,ax[1]]-b0)*s).astype(int); k=(u>=0)&(u<W)&(v>=0)&(v<H); im[v[k],u[k]]=True
    from scipy.ndimage import binary_closing, binary_fill_holes
    return binary_fill_holes(binary_closing(im,iterations=3))
Pp=trimesh.sample.sample_surface_even(p,800000)[0]; Pm=trimesh.sample.sample_surface_even(allm,800000)[0]
views=[('side',(1,2),((-2.6,2.6),(-0.05,1.45))),('top',(1,0),((-2.6,2.6),(-1.05,1.05))),('front',(0,2),((-1.05,1.05),(-0.05,1.45)))]
tiles=[]
for nm,ax,rng in views:
    a=img(Pp,ax,rng); b=img(Pm,ax,rng)
    from scipy.ndimage import binary_erosion
    rgb=np.full(a.shape+(3,),255,np.uint8); rgb[a]=(240,170,170); rgb[b&~binary_erosion(b,iterations=2)]=(20,60,200)
    iou=(a&b).sum()/(a|b).sum(); im=Image.fromarray(rgb); ImageDraw.Draw(im).text((8,8),f'{nm}  IoU {iou:.3f}',fill=(0,0,0)); tiles.append(im)
    print(nm, round(float(iou),3))
W=max(t.width for t in tiles); H=sum(t.height for t in tiles); out=Image.new('RGB',(W,H),'white'); y=0
for t in tiles: out.paste(t,(0,y)); y+=t.height
out.save(sys.argv[2])
