# cycles render of chosen options: python rc.py -- file.blend out.png "name1,name2,..." [zlo zhi hw] [action frame]
import os; WORK=os.environ.get('MF_WORK','/tmp/mf_layers')  # private work folder (never committed)
import bpy,sys,math
from PIL import Image
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); show=a[2].split(',')
zlo,zhi,hw=(float(a[3]),float(a[4]),float(a[5])) if len(a)>5 else (0,1.55,0.55)
ARM=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
if len(a)>6:
    ARM.data.pose_position='POSE'; ARM.animation_data_create(); ARM.animation_data.action=bpy.data.actions[a[6]]; bpy.context.scene.frame_set(int(a[7]))
else: ARM.data.pose_position='REST'
for o in bpy.data.objects:
    if o.type=='MESH': o.hide_render=o.name not in show
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=False; sc.cycles.device='CPU'
sc.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.77,0.8,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.0
L=bpy.data.lights.new('sun','SUN'); L.energy=3; lo=bpy.data.objects.new('sun',L); sc.collection.objects.link(lo); lo.rotation_euler=(math.radians(40),0,math.radians(30))
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=max(zhi-zlo,2*hw)
sc.render.resolution_y=640; sc.render.resolution_x=int(640*2*hw/(zhi-zlo)) if 2*hw<(zhi-zlo) else 640
tiles=[]
for nm,ang in (('front',0),('left',90),('back',180),('q',315)):
    co=bpy.data.objects.new('cam'+nm,cam); sc.collection.objects.link(co)
    t=math.radians(ang); co.location=(3*math.sin(t),-3*math.cos(t),(zlo+zhi)/2); co.rotation_euler=(math.radians(90),0,t)
    sc.camera=co; p=os.path.join(WORK,f'_c{nm}.png'); sc.render.filepath=p; bpy.ops.render.render(write_still=True); tiles.append(Image.open(p).convert('RGB'))
o=Image.new('RGB',(sum(t.width for t in tiles),tiles[0].height)); x=0
for t in tiles: o.paste(t,(x,0)); x+=t.width
o.save(a[1])
