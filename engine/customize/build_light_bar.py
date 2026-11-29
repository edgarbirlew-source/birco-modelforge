"""Build the generic roof light bar accessory (curve/box parts, no brand marks).

python engine/customize/build_light_bar.py OUT.glb [length_in=50] [pods=10]
Origin = bottom centre of the mounting feet (the point that sits on mount_roof). Feet are
separate nodes (acc_..._foot_L/R) so assembly can set their length to the roof surface.
"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from engine.customize import kit

out = sys.argv[1]
L = float(sys.argv[2]) * kit.IN if len(sys.argv) > 2 else 50 * kit.IN
N = int(sys.argv[3]) if len(sys.argv) > 3 else 10
kit.reset()
H, D, FOOT = 0.078, 0.085, 0.10           # bar height, depth, nominal foot height (m)
m_house = kit.material('acc_powdercoat_black', '#16171a', 0.2, 0.55)
m_lens = kit.material('acc_lens_clear', '#e8f0ff', 0.0, 0.05, emission='#fff6e8', emission_strength=4.0)
m_refl = kit.material('acc_reflector_chrome', '#d8d8d8', 1.0, 0.12)

def box(name, size, loc, mat, bevel=0.006):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        m = o.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = 2
        bpy.ops.object.modifier_apply(modifier='b')
    o.data.materials.append(mat); return o

root = kit.empty('acc_roof_light_bar_01', (0, 0, 0), extras={'birco_accessory': 'roof_light_bar_01', 'birco_mount': 'roof'})
zc = FOOT + H / 2
parts = [box('acc_roof_light_bar_01_housing', (L, D, H), (0, 0, zc), m_house)]
# lens face toward +Y (Blender nose direction) slightly recessed
parts.append(box('acc_roof_light_bar_01_lens', (L - 0.03, 0.004, H - 0.022), (0, D / 2 + 0.001, zc), m_lens, bevel=0))
pitch = (L - 0.06) / N
for i in range(N):
    x = -L / 2 + 0.03 + pitch * (i + 0.5)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=min(0.026, pitch * 0.4), depth=0.012, location=(x, D / 2 - 0.004, zc), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.active_object; o.name = f'acc_roof_light_bar_01_pod{i}'; o.data.materials.append(m_refl); parts.append(o)
# end caps
for s in (-1, 1):
    parts.append(box(f'acc_roof_light_bar_01_cap{"LR"[s > 0]}', (0.02, D + 0.01, H + 0.01), (s * (L / 2 + 0.008), 0, zc), m_house, 0.004))
body = kit.join(parts[:1] + parts[2:], 'acc_roof_light_bar_01_body')  # housing + pods + caps (one draw call per material)
lens = parts[1]
for o in (body, lens):
    kit.parent_keep(o, root)
for s, side in ((-1, 'L'), (1, 'R')):
    f = box(f'acc_roof_light_bar_01_foot_{side}', (0.05, 0.06, FOOT), (s * L * 0.36, 0, FOOT / 2), m_house, 0.004)
    kit.set_origin(f, (s * L * 0.36, 0, 0)); kit.parent_keep(f, root)   # origin at the foot sole: z-scale stretches it to the roof
bpy.context.scene['birco'] = {'kind': 'accessory', 'id': 'roof_light_bar_01'}
kit.export_glb(out)
print('LIGHTBAR', round(L, 4), sum(kit.tris(o) for o in bpy.context.scene.objects))
