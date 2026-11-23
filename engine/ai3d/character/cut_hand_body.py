# Rodin fuses a resting hand to the hip/pouch it touches. Cut those bridge faces so raising the arm doesn't drag a strip of skin.
# A face is a bridge if it has a vertex led by forearm/hand and a vertex led by hips/spine/thigh/shin (or a tail bone).
# usage: cut_hand_body.py -- in.blend out.blend
import bpy, sys, bmesh
argv=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=argv[0])
ob=bpy.data.objects["geometry_0"]; gn={g.index:g.name for g in ob.vertex_groups}
dom={v.index:gn[max(v.groups,key=lambda x:x.weight).group] for v in ob.data.vertices if v.groups}
HAND=lambda n:n.startswith(('forearm','hand')); BODY=lambda n:n.startswith(('hips','spine','thigh','shin','tail','chest'))
bm=bmesh.new(); bm.from_mesh(ob.data)
kill=[f for f in bm.faces if max(v.co.z for v in f.verts)<0.68 and any(HAND(dom.get(v.index,'')) for v in f.verts) and any(BODY(dom.get(v.index,'')) for v in f.verts)]
print("BRIDGE_FACES",len(kill))
bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
bm.to_mesh(ob.data); ob.data.update()
bpy.ops.wm.save_as_mainfile(filepath=argv[1])
