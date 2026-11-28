import trimesh, numpy as np
D='/tmp/claude-0/cohen/v4/'
b=trimesh.load(D+'body_rm.ply',process=False); v=b.vertices.copy()
for sx,(cx,cz) in ((1,(0.150,-0.044)),(-1,(-0.140,-0.050))):
    s=(v[:,1]<0.17)&(np.sign(v[:,0])==sx)
    k=np.interp(v[s,1],[0.10,0.17],[0.78,1.0])
    v[s,0]=cx+(v[s,0]-cx)*k; v[s,2]=cz+(v[s,2]-cz)*k
b.vertices=v; b.export(D+'body_t.ply')
