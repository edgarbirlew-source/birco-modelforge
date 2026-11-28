import trimesh, numpy as np, pymeshlab, sys
D='/tmp/claude-0/cohen/v4/'
out=[]
for k in ['hand.R','hand.L']:
    ms=pymeshlab.MeshSet(); ms.load_new_mesh(D+'part_%s.ply'%k)
    ms.meshing_remove_duplicate_vertices()
    ms.meshing_close_holes(maxholesize=10000,refinehole=True,refineholeedgelen=pymeshlab.PureValue(0.003))
    ms.apply_coord_taubin_smoothing(lambda_=0.5,mu=-0.53,stepsmoothnum=15)
    m=ms.current_mesh(); t=trimesh.Trimesh(m.vertex_matrix(),m.face_matrix(),process=False)
    print(k,len(t.faces),'wt',t.is_watertight); t.export(D+'p_%s.ply'%k)
