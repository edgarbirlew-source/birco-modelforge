import os; WORK=os.environ.get('MF_WORK','/tmp/mf_layers')  # private work folder (never committed)
import bpy,sys,numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
o=bpy.data.objects['geometry_0']; me=o.data
arm=bpy.data.objects['cohen_avatar_rig']
# ensure rest pose
arm.data.pose_position='REST'; bpy.context.view_layer.update()
n=len(me.vertices); V=np.zeros(n*3); me.vertices.foreach_get('co',V); V=V.reshape(-1,3)
M=np.array(o.matrix_world); V=V@M[:3,:3].T+M[:3,3]
F=[list(p.vertices) for p in me.polygons]; assert all(len(f)==3 for f in F); F=np.array(F)
mat=np.zeros(len(F),int); me.polygons.foreach_get('material_index',mat)
uvl=me.uv_layers.active.data; UV=np.zeros(len(uvl)*2); uvl.foreach_get('uv',UV); UV=UV.reshape(-1,3//1 if False else 2)
LI=np.zeros(len(F)*3,int); me.polygons.foreach_get('loop_start',LI[:len(F)]); 
ls=LI[:len(F)]; FUV=np.stack([UV[ls],UV[ls+1],UV[ls+2]],1)
names=[g.name for g in o.vertex_groups]
W=np.zeros((n,len(names)),np.float32)
for v in me.vertices:
    for g in v.groups: W[v.index,g.group]=g.weight
img=bpy.data.images[0]; px=np.array(img.pixels[:],np.float32).reshape(img.size[1],img.size[0],4)
np.savez(os.path.join(WORK,'v5.npz'),V=V,F=F,mat=mat,FUV=FUV,W=W,names=np.array(names),M=M)
np.save(os.path.join(WORK,'tex.npy'),(px[...,:3]*255).astype(np.uint8))
print(V.min(0),V.max(0),len(F),np.bincount(mat))
