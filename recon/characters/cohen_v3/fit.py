import sys, json; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
from PIL import Image
from scipy.optimize import minimize
g,v,T=load_mesh(); sc=scene_of(v,g.faces)
def mask(k):
    m=np.asarray(Image.open('/tmp/claude-0/cohen/orig/m%02d.png'%k).resize((W,H)))>127
    return m
def sil(p):
    r=render(sc,p); return np.isfinite(r['t_hit'].numpy())
def iou(p,m,rows=None):
    s=sil(p)
    if rows is not None: s=s[rows[0]:rows[1]]; m=m[rows[0]:rows[1]]
    return (s&m).sum()/max(1,(s|m).sum())
out={}
for k in [int(a) for a in sys.argv[1:]]:
    m=mask(k); ys,xs=np.nonzero(m); hpx=ys.max()-ys.min()
    f=FFULL*W/3000; d0=f*1.5/hpx
    cy=(ys.max()+ys.min())/2/H-0.5; cx=xs.mean()/W-0.5
    best=None
    for yaw0 in np.radians(np.arange(0,360,30)):
        for pitch0 in [0.0,0.3,-0.3]:
            p0=[yaw0,pitch0,0,d0,0.75,cx,cy]
            fun=lambda p: -iou(p,m)
            r=minimize(fun,p0,method='Powell',options={'maxiter':800,'xtol':1e-3,'ftol':1e-4})
            if best is None or r.fun<best.fun: best=r
    p=best.x; print(k,'iou',-best.fun,'yaw',np.degrees(p[0])%360,'pitch',np.degrees(p[1]),'roll',np.degrees(p[2]),'d',p[3]); sys.stdout.flush()
    out[k]={'p':p.tolist(),'iou':-best.fun}
    json.dump(out,open('/tmp/claude-0/cohen/work/fit_%s.json'%'_'.join(sys.argv[1:]),'w'))
