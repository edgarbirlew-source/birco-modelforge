"""Build the Acknowledge clip on one Season 1 rig and export only its motion."""

from math import acos, degrees
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

import bpy


def build(root, source, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source), import_webp_texture=True)
    armature, = (obj for obj in bpy.context.scene.objects if obj.type == 'ARMATURE')
    armature.name = 'recon_rig'
    for track in list(armature.animation_data.nla_tracks):
        armature.animation_data.nla_tracks.remove(track)
    armature.animation_data.action = None
    mesh = next(obj for obj in bpy.context.scene.objects if obj.type == 'MESH')
    mesh.name = 'geometry_0'

    generator = root / 'recon' / 'characters' / 'cohen_v4' / 'anim.py'
    with TemporaryDirectory() as directory:
        rest = Path(directory) / 'rest.blend'
        frames = Path(directory) / 'frames.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(rest))
        sys.argv = [str(generator), '--', str(rest), str(frames), 'acknowledge']
        runpy.run_path(str(generator), run_name='__main__')

    armature = bpy.data.objects['recon_rig']
    armature.animation_data.action = bpy.data.actions['acknowledge']
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end, scene.render.fps = 0, 36, 30
    scene.frame_set(0)
    bones = armature.pose.bones
    head = bones['head'].matrix.to_quaternion().normalized()
    contacts = ['foot.L', 'foot.R', 'hips']
    rest = {name: bones[name].head.copy() for name in contacts}
    peak = 0.0
    for frame in range(37):
        scene.frame_set(frame)
        rotation = bones['head'].matrix.to_quaternion().normalized()
        angle = degrees(2 * acos(min(1.0, abs(head.dot(rotation)))))
        peak = max(peak, angle)
        assert all((bones[name].head - rest[name]).length < 1e-6 for name in contacts)
    assert 9 <= peak <= 16 and angle < .01, (peak, angle)

    for obj in list(bpy.data.objects):
        if obj.type not in {'ARMATURE', 'EMPTY'}:
            bpy.data.objects.remove(obj, do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.object.select_all(action='DESELECT')
    armature.select_set(True)
    bpy.context.view_layer.objects.active = armature
    scene.frame_set(0)
    bvh = output.with_suffix('.bvh')
    bpy.ops.export_anim.bvh(filepath=str(bvh), frame_start=0, frame_end=36, root_transform_only=True)
    bvh.write_text('\n'.join(line.rstrip() for line in bvh.read_text().splitlines()) + '\n')
    bpy.ops.export_scene.gltf(
        filepath=f'{output}.glb', export_format='GLB', export_animation_mode='ACTIONS'
    )


root, source, output = map(Path, sys.argv[sys.argv.index('--') + 1:])
build(root, source, output)
