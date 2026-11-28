import sys; sys.path.insert(0,'/home/claude/b4/v4')
from common import *
import json
p=photo(); p.vertices[:,1]-=0.059; pq=trimesh.proximity.ProximityQuery(p); INCH=0.0254
P=parts(sys.argv[1]); rows={}
for n,m in sorted(P.items()):
    if not n.startswith('body_shell') or 'floor' in n: continue
    key=n.split('_')[2:]; key='_'.join(k for k in key if not (len(k)==6 and all(c in '0123456789abcdef' for c in k)))
    v=m.vertices[::5]; nv=m.vertex_normals[::5]
    W=[(0.745,1.370,0.32),(0.745,-1.373,0.32)]; k=nv[:,2]>-0.4
    for wx,wy,wz in W: k&=~((np.hypot(v[:,1]-wy,v[:,2]-wz)<0.37)&(np.abs(v[:,0])>0.55))
    cp,d,_=pq.on_surface(v[k]); r=rows.setdefault(key,[]); r.append(d)
out={}
for k,ds in rows.items():
    d=np.concatenate(ds)/INCH; out[k]=dict(median=round(float(np.median(d)),2),p95=round(float(np.percentile(d,95)),2),max=round(float(d.max()),2))
    print(f"{k:18s} median {out[k]['median']:5.2f}  p95 {out[k]['p95']:5.2f}  max {out[k]['max']:5.2f} in")
if len(sys.argv)>2: json.dump(out,open(sys.argv[2],'w'),indent=1)
