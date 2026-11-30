"""Badge layer: named nodes, game export strips them, baked marks become a decal, the gate fails if a layer is left."""
import io, os, sys, tempfile
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from engine.kit import glb as kit
from engine.vehicle import badges as B
from engine.vehicle import gates as G

ok = []


def t(name, cond, info=''):
    ok.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, info)


def quad(z=0.0):
    pos = np.array([[-1, -0.2, z], [1, -0.2, z], [1, 0.6, z], [-1, 0.6, z]], np.float32)
    nrm = np.tile([0, 0, 1], (4, 1)).astype(np.float32)
    idx = np.array([0, 1, 2, 0, 2, 3], np.uint32)
    return pos, nrm, idx


def write_car(path, badge='badge_script_front'):
    body = quad(0.0); mark = quad(0.01)
    mark_pos = mark[0].copy(); mark_pos[:, 0] *= 0.15; mark_pos[:, 1] = mark_pos[:, 1] * 0.2 + 0.4
    nodes = [
        {'name': 'body', 'prims': [{'pos': body[0], 'nrm': body[1], 'idx': body[2], 'mat': 'paint_body'}]},
        {'name': badge, 'prims': [{'pos': mark_pos, 'nrm': mark[1], 'idx': mark[2], 'mat': 'chrome'}]},
        {'name': 'plate', 'prims': [{'pos': mark_pos + np.array([0.4, -0.5, 0], np.float32), 'nrm': mark[1], 'idx': mark[2], 'mat': 'plate_number'}]},
    ]
    mats = {'paint_body': {'color': [0.1, 0.15, 0.4, 1], 'metallic': 0.4, 'roughness': 0.4},
            'chrome': {'color': [0.8, 0.8, 0.82, 1], 'metallic': 1, 'roughness': 0.2},
            'plate_number': {'color': [0.9, 0.9, 0.85, 1], 'metallic': 0, 'roughness': 0.5}}
    kit.write(path, nodes, mats)


def test_names():
    t('script is a badge', B.badge_kind('badge_script_front') == 'script')
    t('star is an emblem', B.badge_kind('kit_livery_star') == 'emblem')
    t('blank plate is not', B.badge_kind('plate') is None)
    t('plate pocket is not', B.badge_kind('bumper_plate_pocket') is None)
    t('endplate is not', B.badge_kind('wing_endplate_l') is None)
    t('POLICE lettering is not a brand badge', B.badge_kind('kit_livery_lettering') is None)
    t('school-bus lettering is not', B.badge_kind('livery_school_bus') is None)
    t('racing number is not', B.badge_kind('livery_number') is None)
    t('BOSS decal is script', B.badge_kind('decal_boss429') == 'script')
    t('already layered', B.badge_kind('badge__script__badge_script_front') == 'script')
    t('bare name drops the prefix', B.bare_name('badge__emblem__kit_livery_star') == 'kit_livery_star')
    extra = B.f350_grille_script(['badges_c15_door_L', 'grille_4', 'grille_7'])
    t('F-350 grille letters are script only beside the C15 badges', extra.get('grille_4') == 'script' and extra.get('grille_7') == 'script')
    t('grille index is not a badge on its own', B.badge_kind('grille_4') is None)


def test_retag_strip():
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, 'car.glb'); out = os.path.join(d, 'tagged.glb'); game = os.path.join(d, 'game.glb')
        write_car(src)
        blob0 = B.read_glb(src)[1]
        renamed = B.retag_file(src, out)
        t('script node renamed onto the layer', any(r['to'] == 'badge__script__badge_script_front' for r in renamed), renamed)
        t('plate was not renamed', all(r['from'] != 'plate' for r in renamed))
        blob1 = B.read_glb(out)[1]
        t('renaming does not change the geometry buffer', blob0 == blob1)
        n = B.strip_file(out, game)
        t('game export removes the badge node', n == 1)
        names = B.node_names(B.read_glb(game)[0])
        t('game file keeps body and plate', 'body' in names and 'plate' in names and not any(x.lower().startswith('badge__') for x in names), names)
        t('gate accepts the stripped file', B.game_problems(game) == [])
        try:
            B.assert_game_clean(out); t('gate fails while the layer is still there', False)
        except SystemExit as e:
            t('gate fails while the layer is still there', 'badge layer' in str(e))
        # a car with nothing to remove is copied byte for byte
        plain = os.path.join(d, 'plain.glb'); copy = os.path.join(d, 'plain2.glb')
        write_car(plain, badge='door_handle')
        t('no badges means a byte copy', B.strip_file(plain, copy) == 0 and open(plain, 'rb').read() == open(copy, 'rb').read())


def test_gate_on_recipe():
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, 'car.glb'); tagged = os.path.join(d, 'tagged.glb')
        write_car(src, badge='kit_livery_star')
        recipe = G.load_recipe(os.path.join(os.path.dirname(__file__), '..', 'recipes', 'vehicles', 'ccc_police.json'))
        before = G.g_badge_layer(G.Ctx(src, recipe))
        t('untagged star fails the layer gate', before['status'] == 'FAIL', before.get('untagged'))
        B.retag_file(src, tagged)
        after = G.g_badge_layer(G.Ctx(tagged, recipe))
        t('prefixed star passes the layer gate', after['status'] == 'PASS', after)
        # the detail gate still finds the star under its old name
        x = G.Ctx(tagged, recipe)
        hit = [p.name for p in x.m.parts if G.match(p.name, ['kit_livery_star*'])]
        t('gates still match the star after the prefix', hit == ['badge__emblem__kit_livery_star'], hit)


def textured(path):
    """8x8 painted quads. The centre four carry a red mark; the rest are flat blue."""
    W = H = 128
    im = np.full((H, W, 3), (40, 70, 140), np.uint8)
    im[52:76, 52:76] = (210, 30, 30)
    buf = io.BytesIO(); Image.fromarray(im).save(buf, 'PNG'); png = buf.getvalue()
    pos, uv, idx = [], [], []
    for j in range(8):
        for i in range(8):
            x0, x1 = -1 + i * 0.25, -1 + (i + 1) * 0.25
            y0, y1 = -0.2 + j * 0.1, -0.2 + (j + 1) * 0.1
            b = len(pos)
            pos += [[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0]]
            u0, u1 = i / 8, (i + 1) / 8
            v0, v1 = j / 8, (j + 1) / 8
            uv += [[u0, v0], [u1, v0], [u1, v1], [u0, v1]]
            idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    pos = np.array(pos, np.float32); nrm = np.tile([0, 0, 1], (len(pos), 1)).astype(np.float32)
    nodes = [{'name': 'body', 'prims': [{'pos': pos, 'nrm': nrm, 'uv': np.array(uv, np.float32), 'idx': np.array(idx, np.uint32), 'mat': 'paint_body'}]}]
    mats = {'paint_body': {'color': [1, 1, 1, 1], 'metallic': 0.2, 'roughness': 0.4, 'texture': png}}
    kit.write(path, nodes, mats)
    return pos


def test_baked():
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, 'scan.glb'); out = os.path.join(d, 'split.glb')
        pos = textured(src)
        rep = B.separate_baked(src, out)
        t('baked red mark separated onto a decal', rep.get('separated', 0) >= 1, rep)
        gltf, blob, _ = B.read_glb(out)
        names = B.node_names(gltf)
        t('decal node is on the badge layer', any(n.startswith('badge__decal__') for n in names), names)
        # body vertex positions are still in the original buffer (the card is appended)
        body = next(n for n in gltf['nodes'] if n.get('name') == 'body')
        prim = gltf['meshes'][body['mesh']]['primitives'][0]
        got = B._acc(gltf, blob, prim['attributes']['POSITION']).astype(np.float32)
        t('body vertex positions unchanged', np.allclose(got, pos))
        n = B.strip_file(out, os.path.join(d, 'game.glb'))
        t('game export removes the decal card', n >= 1 and B.game_problems(os.path.join(d, 'game.glb')) == [])
        # body image no longer has a solid red block
        paints = B._paint_materials(gltf)
        raw, _ = B._image_bytes(gltf, blob, paints[0][1])
        im = np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'))
        red = ((im[:, :, 0] > 180) & (im[:, :, 1] < 80)).sum()
        t('body paint no longer carries the red mark', red < 20, int(red))


def test_marks_ignore_a_stripe():
    im = Image.new('RGB', (200, 80), (40, 70, 140))
    px = im.load()
    for x in range(200):
        for y in range(30, 48):
            px[x, y] = (230, 230, 230)     # a full-width stripe, not a badge
    t('a stripe is not a badge', B._marks_in_image(im) == [])


if __name__ == '__main__':
    test_names(); test_retag_strip(); test_gate_on_recipe(); test_baked(); test_marks_ignore_a_stripe()
    print(f'{sum(ok)}/{len(ok)} passed')
    sys.exit(0 if all(ok) else 1)
