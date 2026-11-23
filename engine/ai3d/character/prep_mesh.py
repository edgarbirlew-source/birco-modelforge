# Import Rodin GLB, scale to H, put feet at z=0, center, decimate, save .blend
import bpy, sys, mathutils
argv=sys.argv[sys.argv.index("--")+1:]
src,out,H,ratio=argv[0],argv[1],float(argv[2]),float(argv[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active=meshes[0]
if len(meshes)>1: bpy.ops.object.join()
ob=bpy.context.view_layer.objects.active
# unparent and apply transforms
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
for o in list(bpy.context.scene.objects):
    if o!=ob: bpy.data.objects.remove(o)
me=ob.data
zs=[v.co.z for v in me.vertices]; mn,mx=min(zs),max(zs)
s=H/(mx-mn)
for v in me.vertices: v.co*=s
zs=[v.co.z for v in me.vertices]; mn=min(zs)
# center on the feet (lowest 8% of verts)
feet=[v.co for v in me.vertices if v.co.z<mn+0.08*H]
cx=sum(c.x for c in feet)/len(feet); cy=sum(c.y for c in feet)/len(feet)
for v in me.vertices: v.co-=mathutils.Vector((cx,cy,mn))
ob.name="geometry_0"; me.name="geometry_0"
if ratio<1:
    m=ob.modifiers.new("dec",'DECIMATE'); m.ratio=ratio; m.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier="dec")
print("TRIS",sum(len(p.vertices)-2 for p in me.polygons),"VERTS",len(me.vertices))
bpy.ops.wm.save_as_mainfile(filepath=out)
