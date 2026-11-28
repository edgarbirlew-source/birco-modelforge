# spherical sampling of the outer skin from a centre inside the nose (or tail): r(phi, psi), outermost hit
import numpy as np, sys
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
SH,OUT=sys.argv[1],sys.argv[2]; C=np.array([float(x) for x in sys.argv[3].split(',')]); SGN=float(sys.argv[4])  # SGN -1 nose (-z), +1 tail
s=np.load(SH); V,F=s['V'],s['F']
bv=BVHTree.FromPolygons(V.tolist(),F.tolist())
ph=np.radians(np.arange(-95,95.01,0.5)); ps=np.radians(np.arange(-45,70.01,0.5))
R=np.full((len(ph),len(ps)),np.nan); FI=np.full((len(ph),len(ps)),-1)
for i,p in enumerate(ph):
    for j,q in enumerate(ps):
        d=np.array([np.sin(p)*np.cos(q),np.sin(q),SGN*np.cos(p)*np.cos(q)])
        o=C+d*3.0; h=bv.ray_cast(Vector(o),Vector(-d),3.0)
        if h[0] is not None: R[i,j]=3.0-h[3]; FI[i,j]=h[2]
np.savez(OUT,R=R,FI=FI,ph=ph,ps=ps,C=C,SGN=SGN)
print(np.isnan(R).mean())
