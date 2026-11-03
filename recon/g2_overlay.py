"""Photo-to-model check for the whole-truck prototype: project the G2 assembly through the G1 cameras onto each real
photo, as a transparent layer coloured by evidence (green measured, amber inferred, red unknown), with the shared
interface curves in white and every marked landmark (cyan ring) joined to its model reprojection (red dot).

Each photo is drawn with the configuration it shows: A (Nov 2024) with the camper shell and 2024 wheels, B (May 2026)
without the shell and with the 2026 wheels. The body is the same record in both.
usage: python recon/g2_overlay.py fixtures/f350/global_marks.json g1_record.json photo_dir out_dir
"""
import json, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
import g2_assembly as g2
from hood_bench import project, mirror

COL = {g2.MEASURED: (90, 200, 60), g2.INFERRED: (30, 160, 240), g2.UNKNOWN: (60, 60, 220)}     # BGR


def draw(marks, rec, photo_dir, out, ph, width=1800):
    asm = g2.Assembly(marks, rec, config=ph).build(); cam = asm.cams[ph]
    img = cv2.imread(os.path.join(photo_dir, marks['photos'][ph]['file']), cv2.IMREAD_UNCHANGED)
    if img.shape[2] == 4:                                       # A is a cut-out PNG: put it on dark grey
        a = img[:, :, 3:4] / 255.0; img = (img[:, :, :3] * a + 40 * (1 - a)).astype(np.uint8)
    lay = img.copy(); tris = []
    import cv2 as _c
    Rm, _ = _c.Rodrigues(np.asarray(cam['r'], float))
    for n, (m, e, mat, G) in asm.meshes().items():
        ve = asm.vertex_evidence(m, e, G); uv, z = project(m.vertices, cam)
        for f in m.faces:
            if (z[f] <= 0.2).any(): continue
            ev = ve[f]; c = g2.UNKNOWN if g2.UNKNOWN in ev else (g2.INFERRED if g2.INFERRED in ev else g2.MEASURED)
            tris.append((z[f].mean(), uv[f], COL[c]))
    tris.sort(key=lambda t: -t[0])
    for _, uv, c in tris: cv2.fillConvexPoly(lay, np.round(uv * 4).astype(np.int32), c, lineType=cv2.LINE_AA, shift=2)
    vis = cv2.addWeighted(lay, 0.42, img, 0.58, 0)
    th = max(2, img.shape[1] // 900)
    for k, (a, b, X) in asm.interfaces().items():
        uv, z = project(X, cam)
        if (z > 0).all(): cv2.polylines(vis, [np.round(uv).astype(np.int32)], False, (255, 255, 255), th, cv2.LINE_AA)
    # landmarks: marked (cyan ring) -> model (red dot)
    for r in rec['fit']['residuals']:
        if r['photo'] != ph: continue
        u, v = map(int, r['marked_px']); mu, mv = map(int, r['model_px'])
        cv2.circle(vis, (u, v), 6 * th, (255, 255, 0), th, cv2.LINE_AA); cv2.line(vis, (u, v), (mu, mv), (0, 0, 255), th, cv2.LINE_AA)
        cv2.circle(vis, (mu, mv), 2 * th, (0, 0, 255), -1, cv2.LINE_AA)
    s = width / vis.shape[1]; vis = cv2.resize(vis, (width, int(vis.shape[0] * s)), interpolation=cv2.INTER_AREA)
    lab = f"photo {ph} ({marks['photos'][ph]['config']}): green measured, amber inferred, red unknown; white = shared panel interfaces; cyan ring = marked landmark, red = model"
    cv2.rectangle(vis, (0, 0), (width, 30), (0, 0, 0), -1); cv2.putText(vis, lab, (8, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    p = os.path.join(out, f'overlay_{ph}.jpg'); cv2.imwrite(p, vis, [cv2.IMWRITE_JPEG_QUALITY, 88]); return p


if __name__ == '__main__':
    marks = json.load(open(sys.argv[1])); rec = json.load(open(sys.argv[2])); out = sys.argv[4]; os.makedirs(out, exist_ok=True)
    for ph in ('A', 'B'): print(draw(marks, rec, sys.argv[3], out, ph))
