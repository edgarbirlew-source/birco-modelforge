import sys, json, glob; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
from PIL import Image
from scipy.optimize import minimize
g,v,T=load_mesh(); sc=scene_of(v,g.faces)
fits={}
for fn in glob.glob('/tmp/claude-0/cohen/work/fit_*.json'): fits.update({int(k):x for k,x in json.load(open(fn)).items()})
Wh,Hh=750,1000
out={}
for k in [int(a) for a in sys.argv[1:]]:
    m=np.asarray(Image.open('/tmp/claude-0/cohen/orig/m%02d.png'%k))>127
    p0=np.array(fits[k]['p'])
    uv,_,_=project(np.array([[0,1.2,0.0]]),p0,Wh,Hh); neck=int(np.clip(uv[0,1],0,Hh-1))
    ys=np.nonzero(m.any(1))[0]; top=max(0,ys.min()-20)
    def fun(q):
        p=p0.copy(); p[0]+=q[0]; p[1]+=q[1]; p[2]+=q[2]; p[3]*=np.exp(q[3]); p[4]+=q[4]; p[5]+=q[5]; p[6]+=q[6]
        r=render(sc,p,Wh,Hh); s=np.isfinite(r['t_hit'].numpy())[top:neck]; mm=m[top:neck]
        return -(s&mm).sum()/max(1,(s|mm).sum())
    r=minimize(fun,np.zeros(7),method='Powell',options={'maxiter':1500,'xtol':1e-4,'ftol':1e-5})
    q=r.x; p=p0.copy(); p[0]+=q[0]; p[1]+=q[1]; p[2]+=q[2]; p[3]*=np.exp(q[3]); p[4]+=q[4]; p[5]+=q[5]; p[6]+=q[6]
    print(k,'head iou',-fun(np.zeros(7)),'->',-r.fun,'dyaw',np.degrees(q[0])); sys.stdout.flush()
    out[k]={'p':p.tolist(),'iou':-r.fun}
    json.dump(out,open('/tmp/claude-0/cohen/work/head_%s.json'%'_'.join(sys.argv[1:]),'w'))
