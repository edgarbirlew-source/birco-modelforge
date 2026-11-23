# usage: blender-python car_matviz.py -- in.glb out.png  : flat colour per material class, 3/4 view
import bpy,sys,math
from mathutils import Vector as V
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
COL={'light':(1,0.1,0.1),'paint':(0.1,0.3,1),'trim':(0.05,0.05,0.05),'misc':(1,0.5,0.1),'wheel':(0.6,0.6,0.6),'glass':(0.2,1,1),'light':(1,1,0.2)}
for m in bpy.data.materials:
    c=next((v for k,v in COL.items() if k in m.name.lower()),(1,0,1))
    m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(*c,1); o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0],o.inputs[0])
sc=bpy.context.scene; sc.render.engine='CYCLES'
if sc.render.engine=='CYCLES': sc.cycles.samples=8; sc.cycles.device='CPU'
sc.render.resolution_x=900; sc.render.resolution_y=600
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=5.6
views=[('q',V((6,5,3.5))),('top',V((0,0.01,9))),('side',V((9,0,0.6)))]
for n,p in views:
    cam.location=p+V((0,0,0.6)); d=V((0,0,0.6))-cam.location; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=a[1].replace('.png','_'+n+'.png'); bpy.ops.render.render(write_still=True)
