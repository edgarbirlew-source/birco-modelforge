import sys;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)));from fk import *
for f in sys.argv[1:]:
  for clip,tf in [('Run',0.25),('Run',0.75),('Wave',0.4),('Cheer',0.4),('Walk',0.3)]:
    P,Q,J,Wt,g,I,Ms=skinned(f,clip,tf)
    names=[g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
    ch=names.index('chest'); Pc=(np.c_[P,np.ones(len(P))]@Ms[ch].T)[:,:3]
    dev=np.linalg.norm(Q-Pc,axis=1)
    tor=(np.abs(P[:,0])<0.15)&(P[:,1]>0.0)&(P[:,1]<0.28)
    T=I.reshape(-1,3)
    def area(X): return np.linalg.norm(np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]),axis=1)
    a0=area(P); a1=area(Q); r=a1/np.maximum(a0,1e-12); upper=(P[T[:,0],1]>-0.3)&(P[T[:,0],1]<0.31)
    print(f'{f:22s} {clip:5s} torso p99 {np.percentile(dev[tor],99):.3f} max {dev[tor].max():.3f} | collapsed<0.25: {int(((r<0.25)&upper).sum())} stretched>3: {int(((r>3)&upper).sum())}')
