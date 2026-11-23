# Re-bake the body color from the full-res image-to-3D mesh onto the game mesh with a fresh, padded UV layout.
# Removes the metal/roughness and old normal maps (they made the model render dark from behind).
# usage: rebake.py -- rigged.blend high.glb out.blend [res=2048]
import bpy,sys,bmesh,math,mathutils
from mathutils import Vector as V
argv=sys.argv[sys.argv.index("--")+1:]
src,high,out=argv[0],argv[1],argv[2]; RES=int(argv[3]) if len(argv)>3 else 2048
H=1.37
bpy.ops.wm.open_mainfile(filepath=src)
sc=bpy.context.scene
low=bpy.data.objects["geometry_0"]; arm=bpy.data.objects["recon_rig"]
arm.data.pose_position='REST'
# ---- import high-res source and place it like prep_mesh.py did
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=high)
new=[o for o in bpy.data.objects if o not in before]
hm=[o for o in new if o.type=='MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in hm: o.select_set(True)
bpy.context.view_layer.objects.active=hm[0]
if len(hm)>1: bpy.ops.object.join()
hi=bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
for o in new:
    if o!=hi and o.name in bpy.data.objects: bpy.data.objects.remove(o)
me=hi.data
zs=[v.co.z for v in me.vertices]; mn,mx=min(zs),max(zs); s=H/(mx-mn)
for v in me.vertices: v.co*=s
zs=[v.co.z for v in me.vertices]; mn=min(zs)
feet=[v.co for v in me.vertices if v.co.z<mn+0.08*H]
cx=sum(c.x for c in feet)/len(feet); cy=sum(c.y for c in feet)/len(feet)
for v in me.vertices: v.co-=V((cx,cy,mn))
me.update()
# check alignment with a few low verts (nearest distance)
from mathutils.kdtree import KDTree
kd=KDTree(len(me.vertices))
for i,v in enumerate(me.vertices): kd.insert(v.co,i)
kd.balance()
lw=low.matrix_world
def score(M):
    ds=[]
    for v in list(low.data.vertices)[::97]:
        if any(low.vertex_groups[g.group].name.startswith('tail') and g.weight>0.3 for g in v.groups): continue
        ds.append(kd.find(M@(lw@v.co))[2])
    ds.sort(); return ds[len(ds)//2], ds[int(len(ds)*0.95)]
best=None
for ang in (0,90,180,270):
    R=mathutils.Matrix.Rotation(math.radians(ang),4,'Z')
    sc_=score(R)
    print("ALIGN rot",ang,"median %.4f p95 %.4f"%sc_)
    if best is None or sc_[0]<best[1][0]: best=(ang,sc_)
ang=best[0]
if ang:
    R=mathutils.Matrix.Rotation(math.radians(-ang),4,'Z')
    for v in me.vertices: v.co=R@v.co
    me.update()
print("USING rot",ang,best[1])
# ---- new UV layer on the low mesh: smart project for body faces, keep tail faces' UVs
lm=low.data
mi_model=[i for i,m in enumerate(lm.materials) if m.name=='model'][0]
old_uv=lm.uv_layers.active.name
newuv=lm.uv_layers.new(name="bake")
lm.uv_layers.active=newuv
bpy.ops.object.select_all(action='DESELECT'); low.select_set(True); bpy.context.view_layer.objects.active=low
bpy.ops.object.mode_set(mode='EDIT')
bm=bmesh.from_edit_mesh(lm)
for f in bm.faces: f.select=(f.material_index==mi_model)
bmesh.update_edit_mesh(lm)
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.seams_from_islands(mark_seams=True)
bpy.ops.uv.unwrap(method='ANGLE_BASED',fill_holes=True,correct_aspect=True,margin=0.004)
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(margin=0.004,rotate=True)
print('ISLANDS done')
bm=bmesh.from_edit_mesh(lm)
uo=bm.loops.layers.uv[old_uv]; un=bm.loops.layers.uv["bake"]
for f in bm.faces:
    if f.material_index!=mi_model:
        for l in f.loops: l[un].uv=l[uo].uv
bmesh.update_edit_mesh(lm)
bpy.ops.object.mode_set(mode='OBJECT')
# ---- bake image
img=bpy.data.images.new("recon_color",RES,RES,alpha=False); img.colorspace_settings.name='sRGB'
mat=lm.materials[mi_model]; nt=mat.node_tree
tex=nt.nodes.new("ShaderNodeTexImage"); tex.image=img; tex.name="BAKE"
for n in nt.nodes: n.select=False
tex.select=True; nt.nodes.active=tex
# other materials on low must not get baked into: give tail mat an inactive dummy target
tm=[m for m in lm.materials if m.name!='model']
for m in tm:
    d=m.node_tree.nodes.new("ShaderNodeTexImage"); d.image=bpy.data.images.new("dummy",8,8); m.node_tree.nodes.active=d
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=1
bk=sc.render.bake
bk.use_selected_to_active=True; bk.cage_extrusion=0.012; bk.max_ray_distance=0.03
bk.margin=24; bk.margin_type='EXTEND'; bk.use_pass_direct=False; bk.use_pass_indirect=False; bk.use_pass_color=True
bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active=low
# hide tail faces from the bake by baking with a temp copy? simpler: tail faces bake into dummy image (material target)
bpy.ops.object.bake(type='DIFFUSE',pass_filter={'COLOR'},use_selected_to_active=True,cage_extrusion=0.012,max_ray_distance=0.03,margin=24,target='IMAGE_TEXTURES')
import os; img.filepath_raw=os.path.join(os.path.dirname(os.path.abspath(out)),"bake_color.png"); img.file_format='PNG'; img.save()
# ---- rewire the body material: baked color, no metal, matte
bsdf=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
for l in list(nt.links):
    if l.to_node==bsdf and l.to_socket.name in('Base Color','Metallic','Roughness','Normal'): nt.links.remove(l)
for n in list(nt.nodes):
    if n.type in('TEX_IMAGE','NORMAL_MAP','SEPRGB','SEPARATE_COLOR') and n!=tex: nt.nodes.remove(n)
nt.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
bsdf.inputs['Metallic'].default_value=0.0; bsdf.inputs['Roughness'].default_value=0.85
for m in tm:
    for n in list(m.node_tree.nodes):
        if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith('dummy'): m.node_tree.nodes.remove(n)
lm.uv_layers.remove(lm.uv_layers[old_uv]); lm.uv_layers["bake"].active_render=True
bpy.data.objects.remove(hi)
arm.data.pose_position='POSE'
bpy.ops.wm.save_as_mainfile(filepath=out)
print("BAKED",RES)
