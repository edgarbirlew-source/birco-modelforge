# new UV atlas, head charts get ~3x texel density
import sys; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
import xatlas, time
g,v,T=load_mesh(); f=g.faces
y=v[:,1]; s=np.clip((y-1.18)/(1.26-1.18),0,1)  # 0 below neck, 1 on head
k=1+2.0*s                                        # head scaled 3x
c=np.array([0,1.36,0])
vs=v.copy(); vs=c+(v-c)*k[:,None]                # blend
t=time.time()
atlas=xatlas.Atlas(); atlas.add_mesh(vs.astype(np.float32),f.astype(np.uint32))
co=xatlas.ChartOptions(); co.max_iterations=1
po=xatlas.PackOptions(); po.resolution=4096; po.padding=6; po.bilinear=True; po.bruteForce=False
atlas.generate(co,po)
vmap,ind,uvs=atlas[0]
print('xatlas',time.time()-t,'charts',atlas.chart_count,'verts',len(vmap), 'util', atlas.utilization)
np.savez('/tmp/claude-0/cohen/work/uv.npz',vmap=vmap,ind=ind,uvs=uvs)
