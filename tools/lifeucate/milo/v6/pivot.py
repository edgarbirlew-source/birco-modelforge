import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); from gl import *
src,dst=sys.argv[1:3]; NEW=np.array([float(x) for x in sys.argv[3].split(',')])  # new L pivot world; R mirrored about x=-0.003
G0=G(src); g=G0.g; W=G0.worlds(); sk=g['skins'][0]; J=sk['joints']
IB=G0.acc(sk['inverseBindMatrices']).reshape(-1,4,4)
for sd,sg in (('L',1),('R',-1)):
    u=G0.node('upperarm.'+sd); f=G0.node('forearm.'+sd); s=G0.node('shoulder.'+sd)
    old=W[u][:3,3].copy(); new=NEW.copy()
    if sd=='R': new[0]=-0.003-(NEW[0]+0.003)-(W[G0.node('upperarm.L')][0,3]+W[u][0,3]+0.006)*0  # mirror
    if sd=='R': new[0]=W[u][0,3]-(NEW[0]-W[G0.node('upperarm.L')][0,3])
    d=new-old
    g['nodes'][u]['translation']=(np.array(g['nodes'][u]['translation'])+d).tolist()
    g['nodes'][f]['translation']=(np.array(g['nodes'][f]['translation'])-d).tolist()
    k=J.index(u); M=np.linalg.inv(IB[k].T); M[:3,3]=new; IB[k]=np.linalg.inv(M).T
    print(sd,old.round(4),'->',new.round(4))
sk['inverseBindMatrices']=G0.add(IB.reshape(-1,16).astype(np.float32),5126,'MAT4')
G0.save(dst)
