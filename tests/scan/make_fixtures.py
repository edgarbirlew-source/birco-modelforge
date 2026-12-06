"""Make small synthetic scan files for the phone scan import test (tests/scan/scan_import.test.mjs).
No real scans, no people: boxes and a point cloud with known sizes, so the test can check size, upright and centring.
  python3 tests/scan/make_fixtures.py <outdir>        (USDZ needs `pip install usd-core`; skipped without it)"""
import os, struct, sys, zipfile, zlib, io
out = sys.argv[1]; os.makedirs(out, exist_ok=True)

def box(sx, sy, sz):  # 8 corners, 12 triangles, centred at origin
    v = [(x * sx / 2, y * sy / 2, z * sz / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return v, f

# 1. a car-sized block saved Z-up in millimetres (4.5 m long on X, 1.8 m wide on Y, 1.4 m tall on Z), binary PLY with colours
v, f = box(4500, 1800, 1400)
v = [(x + 1000, y - 500, z + 700) for x, y, z in v]   # off-centre and resting on z = 0, as a scan would be
h = ('ply\nformat binary_little_endian 1.0\ncomment made by tests/scan/make_fixtures.py, z_up\nelement vertex %d\nproperty float x\nproperty float y\nproperty float z\n'
     'property uchar red\nproperty uchar green\nproperty uchar blue\nelement face %d\nproperty list uchar int vertex_indices\nend_header\n') % (len(v), len(f))
b = bytearray(h.encode())
for x, y, z in v: b += struct.pack('<fffBBB', x, y, z, 200, 40, 30)
for a, c, d in f: b += struct.pack('<Biii', 3, a, c, d)
open(os.path.join(out, 'car_block_mm_zup.ply'), 'wb').write(b)

# 2. an ascii point cloud, metres, Y-up: a 2 x 1 x 3 m cloud
pts = [(x * 0.2 - 1, y * 0.25, z * 0.3 - 1.5) for x in range(11) for y in range(5) for z in range(11)]
open(os.path.join(out, 'shed_cloud.ply'), 'w').write('ply\nformat ascii 1.0\nelement vertex %d\nproperty float x\nproperty float y\nproperty float z\nend_header\n' % len(pts) + ''.join('%g %g %g\n' % p for p in pts))

# 3. OBJ + MTL + PNG texture in a ZIP, metres, Y-up, 1 x 0.5 x 2 m crate lying with its long side on X (should turn)
v, f = box(2.0, 0.5, 1.0)
obj = 'mtllib crate.mtl\no crate\n' + ''.join('v %g %g %g\n' % (x, y + 0.25, z) for x, y, z in v) + 'vt 0 0\nvt 1 0\nvt 1 1\nusemtl wood\n' + ''.join('f %d/1 %d/2 %d/3\n' % (a + 1, c + 1, d + 1) for a, c, d in f[:6]) + 'usemtl paint\n' + ''.join('f %d/1 %d/2 %d/3\n' % (a + 1, c + 1, d + 1) for a, c, d in f[6:])
mtl = 'newmtl wood\nKd 1 1 1\nmap_Kd crate.png\nnewmtl paint\nKd 0.1 0.4 0.9\n'
def png(w, hgt, rgb):
    raw = b''.join(b'\x00' + bytes(rgb) * w for _ in range(hgt))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, hgt, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b'')
with zipfile.ZipFile(os.path.join(out, 'crate_obj.zip'), 'w') as z:
    z.writestr('crate.obj', obj); z.writestr('crate.mtl', mtl); z.writestr('crate.png', png(8, 8, (150, 100, 50)))

# 4. USDZ with a binary USDC layer, Z-up, centimetres: 120 x 80 x 60 cm box (Apple apps write USDC)
try:
    from pxr import Usd, UsdGeom, Sdf
    tmp = os.path.join(out, '_box.usdc')
    st = Usd.Stage.CreateNew(tmp); UsdGeom.SetStageUpAxis(st, UsdGeom.Tokens.z); UsdGeom.SetStageMetersPerUnit(st, 0.01)
    m = UsdGeom.Mesh.Define(st, '/Root/Box'); st.SetDefaultPrim(st.GetPrimAtPath('/Root'))
    v, f = box(120, 80, 60)
    m.CreatePointsAttr([(x, y, z + 30) for x, y, z in v]); m.CreateFaceVertexCountsAttr([3] * len(f)); m.CreateFaceVertexIndicesAttr([i for t in f for i in t])
    m.CreateDisplayColorAttr([(0.2, 0.7, 0.3)])
    st.GetRootLayer().Save()
    with zipfile.ZipFile(os.path.join(out, 'box_usdc_zup_cm.usdz'), 'w', zipfile.ZIP_STORED) as z: z.write(tmp, 'box.usdc')
    os.remove(tmp)
except ImportError:
    print('usd-core not installed: USDZ fixture skipped')
print('fixtures in', out)
