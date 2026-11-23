# Front ortho render of the head with a coordinate grid. usage: face_render.py -- in.blend out.png [cx cz half]
import bpy,sys,math
from mathutils import Vector as V
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); out=a[1]
cx,cz,hw=(float(x) for x in a[2:5]) if len(a)>4 else (0,1.15,0.22)
view=a[5] if len(a)>5 else 'front'
sc=bpy.context.scene
for o in list(sc.objects):
    if o.type in('CAMERA','LIGHT'): bpy.data.objects.remove(o)
arm=[o for o in sc.objects if o.type=='ARMATURE'][0]; arm.data.pose_position='REST'
sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.device='CPU'
sc.render.resolution_x=800; sc.render.resolution_y=800
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.9,0.9,0.92,1); w.node_tree.nodes["Background"].inputs[1].default_value=1.2
s=bpy.data.objects.new("sun",bpy.data.lights.new("sun","SUN")); sc.collection.objects.link(s); s.data.energy=2.5; s.rotation_euler=(math.radians(60),0,math.radians(20))
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=2*hw
d={'front':V((0,-1,0)),'q34':V((0.6,-0.8,0.05)).normalized(),'lq34':V((-0.6,-0.8,0.05)).normalized()}[view]
c=V((cx,0,cz)); cam.location=c+d*3; cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=out; bpy.ops.render.render(write_still=True)
if view=='front':
    from PIL import Image,ImageDraw
    im=Image.open(out).convert('RGB'); dr=ImageDraw.Draw(im); N=800
    def px(x,z): return ((x-(cx-hw))/(2*hw)*N, (1-(z-(cz-hw))/(2*hw))*N)
    k=-0.3
    while k<=0.3:
        X,_=px(k,0); dr.line([(X,0),(X,N)],fill=(255,0,0) if abs(k)<1e-6 else (0,160,255)); dr.text((X+2,2),"%.2f"%k,fill=(0,0,0)); k+=0.05
    k=0.9
    while k<=1.4:
        _,Z=px(0,k); dr.line([(0,Z),(N,Z)],fill=(0,160,255)); dr.text((2,Z+2),"%.2f"%k,fill=(0,0,0)); k+=0.05
    im.save(out)
