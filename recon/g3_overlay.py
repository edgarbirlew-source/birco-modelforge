"""Owner-review sheets for G3: for each real photo, three panels side by side at the photo's own camera:
(1) the original photo, (2) the reconstructed model alone seen through the solved camera (evidence colours, shaded),
(3) the model over the photo with the shared seams (white) and every marked landmark (cyan) joined to its model point (red).
Unknown surfaces are drawn red and named in the caption. Each photo is drawn with its own configuration (A 2024 shell,
B 2026 no shell). usage: python recon/g3_overlay.py marks.json record.json photo_dir out_dir [g2|g3]
"""
import json, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
import g2_assembly as g2, g3_assembly as g3
from hood_bench import project

COL = {g2.MEASURED: (90, 200, 60), g2.INFERRED: (30, 160, 240), g2.UNKNOWN: (60, 60, 230)}


def render(asm, cam, shape):
    """painter's algorithm with Lambert shading; returns colour image, mask"""
    H, W = shape[:2]; img = np.full((H, W, 3), 245, np.uint8); mask = np.zeros((H, W), np.uint8); tris = []
    Rm, _ = cv2.Rodrigues(np.asarray(cam['r'], float)); o = -Rm.T @ np.asarray(cam['t'], float)
    for n, (m, e, mat, G) in asm.meshes().items():
        ve = asm.vertex_evidence(m, e, G); uv, z = project(m.vertices, cam); fn = m.face_normals; V = m.vertices
        for fi, f in enumerate(m.faces):
            if (z[f] <= 0.2).any(): continue
            c = V[f].mean(0); view = o - c; view /= np.linalg.norm(view)
            ev = ve[f]; k = g2.UNKNOWN if g2.UNKNOWN in ev else (g2.INFERRED if g2.INFERRED in ev else g2.MEASURED)
            shade = 0.45 + 0.55 * abs(float(fn[fi] @ view))
            tris.append((z[f].mean(), uv[f], tuple(int(x * shade) for x in COL[k])))
    tris.sort(key=lambda t: -t[0])
    for _, uv, c in tris:
        p = np.round(uv * 4).astype(np.int32); cv2.fillConvexPoly(img, p, c, cv2.LINE_AA, 2); cv2.fillConvexPoly(mask, p, 255, cv2.LINE_8, 2)
    return img, mask


def sheet(marks, rec, photo_dir, out, ph, kind='g3', width=2400):
    A = (g3.Assembly3 if kind == 'g3' else g2.Assembly)(marks, rec, config=ph).build(); cam = A.cams[ph]
    img = cv2.imread(os.path.join(photo_dir, marks['photos'][ph]['file']), cv2.IMREAD_UNCHANGED)
    if img.shape[2] == 4: a = img[:, :, 3:4] / 255.0; img = (img[:, :, :3] * a + 40 * (1 - a)).astype(np.uint8)
    model, mask = render(A, cam, img.shape)
    over = img.copy(); m3 = mask[:, :, None] > 0
    over = np.where(m3, (0.45 * model + 0.55 * img).astype(np.uint8), img)
    th = max(2, img.shape[1] // 900)
    for k, (a_, b_, X) in A.interfaces().items():
        uv, z = project(X, cam)
        if (z > 0).all(): cv2.polylines(over, [np.round(uv).astype(np.int32)], False, (255, 255, 255), th, cv2.LINE_AA)
    for r in rec['fit']['residuals']:
        if r['photo'] != ph: continue
        u, v = map(int, r['marked_px']); mu, mv = map(int, r['model_px'])
        cv2.circle(over, (u, v), 6 * th, (255, 255, 0), th, cv2.LINE_AA); cv2.line(over, (u, v), (mu, mv), (0, 0, 255), th, cv2.LINE_AA)
        cv2.circle(over, (mu, mv), 2 * th, (0, 0, 255), -1, cv2.LINE_AA)
    pw = width // 3; s = pw / img.shape[1]
    panels = [cv2.resize(x, (pw, int(img.shape[0] * s)), interpolation=cv2.INTER_AREA) for x in (img, model, over)]
    hdr = 34; S = np.zeros((panels[0].shape[0] + hdr, pw * 3, 3), np.uint8)
    for i, p in enumerate(panels): S[hdr:, i * pw:(i + 1) * pw] = p
    labels = [f"photo {ph}: {marks['photos'][ph]['config'][:60]}", f'{kind.upper()} model through the solved camera (green measured, amber inferred, RED UNKNOWN)',
              'overlay: white = shared seams, cyan = marked landmark, red = model point']
    for i, t in enumerate(labels): cv2.putText(S, t, (i * pw + 6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    p = os.path.join(out, f'sidebyside_{kind}_{ph}.jpg'); cv2.imwrite(p, S, [cv2.IMWRITE_JPEG_QUALITY, 86])
    o = os.path.join(out, f'overlay_{kind}_{ph}.jpg'); cv2.imwrite(o, over, [cv2.IMWRITE_JPEG_QUALITY, 86])
    cv2.imwrite(os.path.join(out, f'model_{kind}_{ph}.png'), model)
    return p


if __name__ == '__main__':
    marks = json.load(open(sys.argv[1])); rec = json.load(open(sys.argv[2])); out = sys.argv[4]; os.makedirs(out, exist_ok=True)
    kind = sys.argv[5] if len(sys.argv) > 5 else 'g3'
    for ph in ('A', 'B'): print(sheet(marks, rec, sys.argv[3], out, ph, kind))
