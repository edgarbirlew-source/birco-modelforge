import trimesh,numpy as np
V3='/home/claude/birco-modelforge/host/public/models/data/boss429_v3.glb'
def photo():
    p=trimesh.load('/home/claude/b4/app_model.glb',force='mesh')
    P=p.vertices; p.vertices=np.c_[-P[:,2],-P[:,0],P[:,1]]  # x right, y forward, z up
    p.fix_normals(); return p
def gl2my(v): return np.c_[v[:,0],-v[:,2],v[:,1]]
def parts(path=V3):
    s=trimesh.load(path); out={}
    for n in s.graph.nodes_geometry:
        T,g=s.graph.get(n); m=s.geometry[g].copy(); m.apply_transform(T); m.vertices=gl2my(m.vertices); out[n]=m
    return out
