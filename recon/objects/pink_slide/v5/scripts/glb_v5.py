import numpy as np,trimesh,sys,json
W=sys.argv[1]; out=sys.argv[2]
z=np.load(W+'/mesh_v5p.npz'); V=z['V'];F=z['F'];C=z['C'];FM=z['FM']
Vg=np.c_[V[:,0],V[:,2],-V[:,1]]/1000.0   # mm Z-up -> m Y-up (glTF)
Vg[:,1]-=Vg[:,1].min(); Vg[:,0]-=(Vg[:,0].max()+Vg[:,0].min())/2; Vg[:,2]-=(Vg[:,2].max()+Vg[:,2].min())/2
sc=trimesh.Scene()
for name,mask in (('measured_surface',FM),('filled_in_surface',~FM)):
    f=F[mask]; u=np.unique(f); rm=-np.ones(len(V),int); rm[u]=np.arange(len(u))
    m=trimesh.Trimesh(Vg[u],rm[f],process=False)
    if name=='measured_surface':
        col=(np.clip(C[u],0,1)*255).astype(np.uint8)
        m.visual=trimesh.visual.ColorVisuals(m,vertex_colors=np.c_[col,np.full(len(u),255,np.uint8)])
    else:
        mat=trimesh.visual.material.PBRMaterial(name='filled_in_blue',baseColorFactor=[38,115,255,255],roughnessFactor=0.6,metallicFactor=0.0)
        m.visual=trimesh.visual.TextureVisuals(material=mat)
    sc.add_geometry(m,geom_name=name,node_name=name)
sc.export(out)
s=trimesh.load(out); print(s.bounds, {k:len(g.faces) for k,g in s.geometry.items()})
