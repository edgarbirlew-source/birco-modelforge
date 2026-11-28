"""Strict closed check for any scenery kit GLB (farm, shrubs): weld every model by position (5 decimals, like
check_closed.py) and require 0 open edges, 0 pinched edges (edge used by more than two faces), positive volume and
one connected piece.   python recon/scenery/check_welded.py host/public/models/data/scn_farm_v1.glb
"""
import sys, trimesh
from trimesh.grouping import group_rows
sc=trimesh.load(sys.argv[1],force='scene'); bad=0
for name,g in sorted(sc.geometry.items()):
    m=trimesh.Trimesh(g.vertices,g.faces,process=False); m.merge_vertices(digits_vertex=int(sys.argv[2]) if len(sys.argv)>2 else 5)
    e=m.edges_sorted; op=len(group_rows(e,require_count=1)); pin=sum(1 for x in group_rows(e) if len(x)>2)
    b=len(m.split(only_watertight=False)); ok=op==0 and pin==0 and m.volume>0 and b==1; bad+=not ok
    if not ok: print('BAD',name,'open',op,'pinched',pin,'bodies',b)
print(len(sc.geometry),'models,',bad,'bad')
