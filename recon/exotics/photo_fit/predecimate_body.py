# shave triangles off the body shell before the seam cut so the game export stays under 200k after the boolean
import sys, bpy
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[1])
cut = int(sys.argv[3]); o = bpy.data.objects['body_shell']; o.data.calc_loop_triangles(); n = len(o.data.loop_triangles)
m = o.modifiers.new('d', 'DECIMATE'); m.ratio = (n - cut) / n
bpy.ops.export_scene.gltf(filepath=sys.argv[2], export_format='GLB', export_apply=True); print('body', n, '->', int(n * m.ratio))
