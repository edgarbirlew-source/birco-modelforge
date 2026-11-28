import trimesh, numpy as np, json
from scipy import ndimage as nd
from PIL import Image
sc = trimesh.load('boss/app_model.glb'); m = sc.to_geometry()
uv = m.visual.uv; tex = np.asarray(m.visual.material.baseColorTexture.convert('RGB')).astype(float); H, W = tex.shape[:2]
fuv = uv[m.faces].mean(1)
col = tex[np.clip(((1-fuv[:,1])*H).astype(int),0,H-1), np.clip((fuv[:,0]*W).astype(int),0,W-1)]
br = col.mean(1); c = m.triangles_center; n = m.face_normals; F = len(c)
cls = np.zeros(F, int)  # 0 body,1 glass,2 tyre,3 rim,4 chrome,5 lamp_front,6 lamp_rear,7 black trim,8 underbody
WH = [(-1.444,0.318,-1),(-1.431,0.298,1),(1.324,0.315,-1),(1.318,0.311,1)]
for cx,cy,zs in WH:
    r = np.hypot(c[:,0]-cx, c[:,1]-cy); side = c[:,2]*zs > 0.5
    tyre = side & (r < 0.322)
    cls[tyre] = 2
    cls[tyre & (r < 0.252) & (np.abs(c[:,2]) > 0.70)] = 3
# glass: side projection masks
RES = 0.01
def mask2d(sel, a, b, close=6):
    A = ((a - a.min())/RES).astype(int); B = ((b - b.min())/RES).astype(int)
    g = np.zeros((A.max()+1, B.max()+1), bool); g[A[sel], B[sel]] = True
    g = nd.binary_closing(g, iterations=close); g = nd.binary_fill_holes(g); g = nd.binary_opening(g, iterations=2)
    lab, k = nd.label(g); sizes = nd.sum(g, lab, range(1, k+1))
    from scipy.spatial import ConvexHull
    from matplotlib.path import Path
    out = np.zeros(len(a), bool)
    for i in np.where(sizes > 400)[0]:
        pts = np.argwhere(lab == i+1); hull = ConvexHull(pts)
        poly = Path(pts[hull.vertices] + 0.5)
        out |= poly.contains_points(np.c_[A, B] + 0.5, radius=-1.5)
    return out
bright = (br > 120) & (cls == 0)
greenhouse = c[:,1] > 0.80
for zs in (-1, 1):
    sidef = (n[:,2]*zs > 0.45) & (c[:,2]*zs > 0) & greenhouse
    inm = mask2d(sidef & bright, c[:,0], c[:,1], close=12)
    cls[sidef & inm & (cls==0)] = 1
topf = (n[:,1] > 0.3) & greenhouse & ~((np.abs(n[:,2]) > 0.45))
inm = mask2d(topf & bright, c[:,0], c[:,2], close=8)
cls[topf & inm & (cls==0)] = 1

# majority smoothing of glass edges in the greenhouse
adj = m.face_adjacency
for it in range(4):
    g = (cls==1).astype(float); cnt = np.zeros(F); tot = np.zeros(F)
    np.add.at(cnt, adj[:,0], g[adj[:,1]]); np.add.at(cnt, adj[:,1], g[adj[:,0]])
    np.add.at(tot, adj[:,0], 1); np.add.at(tot, adj[:,1], 1)
    fr = cnt/np.maximum(tot,1)
    cls[(cls==0) & greenhouse & (fr>=0.67)] = 1
    cls[(cls==1) & (fr<=0.34)] = 0
free = cls==0
x,y,z = c[:,0],c[:,1],c[:,2]; az=np.abs(z)
# front
cls[free & (x<-2.05) & (y>0.43) & (y<0.57)] = 4
grille = free & (x<-2.12) & (y>=0.57) & (y<0.80) & (n[:,0]<-0.4)
cls[grille] = 7
for zs in (-1,1):
    q = (x<-2.0)&(br>120)&(y>0.55)&(y<0.78)&(z*zs>0.45)
    yc, zc = np.median(y[q]), np.median(z[q]); print('headlamp', zs, round(yc,3), round(zc,3))
    cls[(cls==0)|(cls==7)] = cls[(cls==0)|(cls==7)]
    lamp = (x<-2.0)&(n[:,0]<-0.3)&(np.hypot(y-yc, z-zc)<0.085)&((cls==0)|(cls==7))
    cls[lamp] = 5
# rear
free = cls==0
cls[free & (x>2.2) & (y>0.48) & (y<0.61)] = 4
panel = free & (x>2.2) & (y>=0.61) & (y<0.84) & (n[:,0]>0.5)
cls[panel] = 0   # tail panel takes the body paint (Perceptifx PFX-M04)
for zc in (0.32,0.45,0.58):
    for zs in (-1,1):
        cls[panel & (np.abs(z-zs*zc)<0.05) & (y>0.655) & (y<0.775)] = 6
# underbody
free = cls==0
cls[free & (((n[:,1]<-0.5)&(y<0.30)) | ((y<0.17)&(n[:,1]<-0.2)))] = 8
# mode filter: crisp edges between paint and trim/chrome/lamps (wheels/tyres/glass stay)
nb=[[] for _ in range(F)]
for a,b in adj: nb[a].append(b); nb[b].append(a)
nb=[np.array(v,dtype=int) for v in nb]
for it in range(6):
    new=cls.copy()
    for f in np.where(np.isin(cls,[0,4,5,6,7,8]))[0]:
        l=cls[nb[f]]; l=l[np.isin(l,[0,4,5,6,7,8])]
        if len(l)<2: continue
        v,cn=np.unique(l,return_counts=True); k=v[cn.argmax()]
        if k!=cls[f] and cn.max()>len(l)/2: new[f]=k
    cls=new
np.save('boss/cls.npy', cls)
for k in range(9): print(k, (cls==k).sum())
