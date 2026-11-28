# cut the arms off (fused zone by slab, free zone by component) and the feet below the ankle
import trimesh, numpy as np, json
m=trimesh.load('/tmp/claude-0/cohen/work/body_w.ply',process=False)
v=m.vertices; f=m.faces
XC=0.163; Y0,Y1=0.795,1.13; YF=0.11
fc=v[f].mean(1)
arm_slab=(fc[:,1]>0.73)&(fc[:,1]<Y1)&(np.abs(fc[:,0])>np.where(fc[:,1]<0.8,0.168,XC))
feet=fc[:,1]<YF
keep=~(arm_slab|feet)
sub=m.submesh([np.nonzero(keep)[0]],append=True)
parts=sub.split(only_watertight=False)
parts=sorted(parts,key=lambda p:-len(p.faces))
for p in parts[:8]: print(len(p.faces), p.bounds.round(3).tolist())
torso=parts[0]
# arm pieces = other big parts with |x|>0.15 and y in hand range
hands=[p for p in parts[1:] if len(p.faces)>500 and abs(p.centroid[0])>0.15]
print('hands',[ (len(h.faces),h.centroid.round(3).tolist()) for h in hands])
torso.export('/tmp/claude-0/cohen/v4/torso_cut.ply')
for i,h in enumerate(hands): h.export('/tmp/claude-0/cohen/v4/armpiece_%d.ply'%i)
# boundary loops of torso
from collections import Counter
e=np.sort(torso.edges,axis=1); c=Counter(map(tuple,e)); be=[k for k,n in c.items() if n==1]
print('boundary edges',len(be))
g=trimesh.graph.nx.Graph(); g.add_edges_from(be)
loops=[list(cc) for cc in trimesh.graph.nx.connected_components(g)]
for L in loops: P=torso.vertices[L]; print('loop',len(L),P.mean(0).round(3),np.ptp(P,0).round(3))
