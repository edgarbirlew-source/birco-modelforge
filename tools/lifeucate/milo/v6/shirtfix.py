# tank top: torso joints only (no arm joints) so the shirt body can't split when an arm lifts; drop the armpit_skin patch
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); from gl import *
G0=G(sys.argv[1]); g=G0.g; out=sys.argv[2]
jn=[g['nodes'][j]['name'] for j in g['skins'][0]['joints']]; NJ=len(jn)
arm=[i for i,n in enumerate(jn) if n.split('.')[0] in ('upperarm','forearm','hand')]
keep=float(os.environ.get('KEEP','0.0'))
m=g['meshes'][1]
DROP={'armpit_skin','top_liner'}  # liner: inside face of the shirt, hidden once the skin torso sits inside (pays for the torso under the 100k LOD0 limit, R8)
prims=[p for p in m['primitives'] if g['materials'][p['material']].get('name','') not in DROP and p.get('extras',{}).get('name','') not in DROP]
print('prims',len(m['primitives']),'->',len(prims) if len(prims)<len(m['primitives']) else 'name check failed')
done={}
for p in m['primitives']:
    a=p['attributes']; key=(a['JOINTS_0'],a['WEIGHTS_0'])
    if key in done: a['JOINTS_0'],a['WEIGHTS_0']=done[key]; continue
    J=G0.acc(a['JOINTS_0']).astype(int); W=G0.acc(a['WEIGHTS_0']).astype(float)
    D=np.zeros((len(J),NJ))
    for k in range(4): np.add.at(D,(np.arange(len(J)),J[:,k]),W[:,k])
    am=D[:,arm].sum(1); D[:,arm]*=keep
    lost=D.sum(1)<1e-6; D[lost,jn.index('chest')]=1
    J2=np.argsort(-D,1)[:,:4]; W2=np.take_along_axis(D,J2,1); W2/=W2.sum(1,keepdims=True)
    print('verts',len(J),'had arm weight',(am>0.01).sum(),'max',am.max().round(2))
    done[key]=(G0.add(J2.astype(np.uint16),5123,'VEC4',34962),G0.add(W2.astype(np.float32),5126,'VEC4',34962)); a['JOINTS_0'],a['WEIGHTS_0']=done[key]
m['primitives']=prims
# hem tube copies the weights of the nearest shirt-shell vertex so the hem and shell edge never separate
def mname(p): return g['materials'][p['material']].get('name','')
sh=[p for p in prims if mname(p)=='top_plain'][0]; hm=[p for p in prims if mname(p)=='top_hem'][0]
Ps=G0.acc(sh['attributes']['POSITION']).astype(float); Ph=G0.acc(hm['attributes']['POSITION']).astype(float)
Js=G0.acc(sh['attributes']['JOINTS_0']); Ws=G0.acc(sh['attributes']['WEIGHTS_0'])
nn=np.array([np.argmin(np.linalg.norm(Ps-q,axis=1)) for q in Ph])
hm['attributes']['JOINTS_0']=G0.add(Js[nn].astype(np.uint16),5123,'VEC4',34962); hm['attributes']['WEIGHTS_0']=G0.add(Ws[nn].astype(np.float32),5126,'VEC4',34962)
print('hem copied, max dist',np.linalg.norm(Ps[nn]-Ph,axis=1).max().round(4))
G0.save(out); print('saved')
