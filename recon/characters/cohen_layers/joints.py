import os; WORK=os.environ.get('MF_WORK','/tmp/mf_layers')  # private work folder (never committed)
import bpy,sys,json
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
a=bpy.data.objects['cohen_avatar_rig']; M=a.matrix_world
J={b.name:[list(M@b.head_local),list(M@b.tail_local)] for b in a.data.bones}
json.dump(J,open(os.path.join(WORK,'joints.json'),'w'),indent=0)
for k in ['hips','spine','chest','neck','head','upperarm.L','forearm.L','hand.L','thigh.L','shin.L','foot.L','upperarm.R']: print(k,[[round(c,3) for c in p] for p in J[k]])
