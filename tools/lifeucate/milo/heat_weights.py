# Bone-heat weights for Milo on a manifold voxel proxy, transferred back by nearest surface point.
import bpy,sys,numpy as np,bmesh
from mathutils.bvhtree import BVHTree
src=sys.argv[-2]; out=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
mesh=max([o for o in bpy.data.objects if o.type=='MESH'],key=lambda o:len(o.data.vertices))
print('verts',len(mesh.data.vertices),'bones',[b.name for b in arm.data.bones])
# proxy: copy, strip modifiers/weights, voxel remesh
px=mesh.copy(); px.data=mesh.data.copy(); bpy.context.collection.objects.link(px)
px.modifiers.clear(); px.vertex_groups.clear(); px.parent=None
px.matrix_world=mesh.matrix_world.copy()
bpy.context.view_layer.objects.active=px
for o in bpy.context.selected_objects:o.select_set(False)
px.select_set(True)
import os
if os.environ.get('VOX'):
    px.data.remesh_voxel_size=float(os.environ['VOX']); bpy.ops.object.voxel_remesh()
else:
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=0.0001); bpy.ops.object.mode_set(mode='OBJECT')
print('proxy verts',len(px.data.vertices))
arm.data.pose_position='REST'
bpy.context.view_layer.objects.active=arm
for o in bpy.context.selected_objects:o.select_set(False)
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb=arm.data.edit_bones
for b in eb: b.use_connect=False
kids={'hips':'spine','spine':'chest','chest':'neck','neck':'head','upperarm.L':'forearm.L','forearm.L':'hand.L','upperarm.R':'forearm.R','forearm.R':'hand.R','thigh.L':'shin.L','shin.L':'foot.L','thigh.R':'shin.R','shin.R':'foot.R'}
from mathutils import Vector
for b in eb:
    if b.name in kids: b.tail=eb[kids[b.name]].head.copy()
for n in eb.keys(): print('bone',n,tuple(round(v,3) for v in eb[n].head),tuple(round(v,3) for v in eb[n].tail))
eb['head'].tail=eb['head'].head+Vector((0,0,0.3))
eb['hips'].tail=eb['spine'].head.copy()
for h in ('hand.L','hand.R'):
    d=(eb[h].head-eb['forearm'+h[4:]].head).normalized(); eb[h].tail=eb[h].head+d*0.09
for f in ('foot.L','foot.R'):
    eb[f].tail=eb[f].head+Vector((0,-0.12,-0.05))
bpy.ops.object.mode_set(mode='OBJECT')
for o in bpy.context.selected_objects:o.select_set(False)
bpy.context.view_layer.update()
px.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
names=[b.name for b in arm.data.bones]
idx={vg.index:vg.name for vg in px.vertex_groups}
nv=len(px.data.vertices); PW=np.zeros((nv,len(names)))
for v in px.data.vertices:
    for gr in v.groups:
        n=idx[gr.group]
        if n in names: PW[v.index,names.index(n)]=gr.weight
print('proxy unweighted',(PW.sum(1)==0).sum())
# world coords
Mp=px.matrix_world; PP=np.array([Mp@v.co for v in px.data.vertices])
Mm=mesh.matrix_world; MP=np.array([Mm@v.co for v in mesh.data.vertices])
from scipy.spatial import cKDTree
t=cKDTree(PP); d,k=t.query(MP,k=6)
w=1/(d+1e-4); w/=w.sum(1,keepdims=True)
MW=(PW[k]*w[...,None]).sum(1)
np.savez(out,names=np.array(names),MP=MP,MW=MW)
print('done',MW.shape)
