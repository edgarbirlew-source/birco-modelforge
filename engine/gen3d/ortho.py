"""Orthographic shaded views (side, front, top, 3/4) of one or two meshes for quick visual checks.
usage: python engine/gen3d/ortho.py OUT.jpg A.glb [B.glb]   (B drawn as a blue outline ghost)"""
import sys, numpy as np, cv2, trimesh

def load(p):
    s = trimesh.load(p)
    return s.dump(concatenate=True) if isinstance(s, trimesh.Scene) else s

def view(m, R, size, lo, span, col):
    V = m.vertices @ R.T; img = np.full((size, size, 3), 250, np.uint8); mask = np.zeros((size, size), np.uint8)
    uv = (V[:, :2] - lo) / span * (size - 20) + 10; uv[:, 1] = size - uv[:, 1]
    fn = m.face_normals @ R.T; order = np.argsort(V[m.faces][:, :, 2].mean(1))
    for f in order:
        s = 0.35 + 0.65 * abs(fn[f, 2]); p = np.round(uv[m.faces[f]] * 4).astype(np.int32)
        cv2.fillConvexPoly(img, p, tuple(int(c * s) for c in col), cv2.LINE_AA, 2); cv2.fillConvexPoly(mask, p, 255, cv2.LINE_8, 2)
    return img, mask

def rot(yaw, pitch):
    cy, sy, cp, sp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    return Rx @ Ry

out, a = sys.argv[1], load(sys.argv[2]); b = load(sys.argv[3]) if len(sys.argv) > 3 else None
tiles = []
for name, R in [('side (passenger)', rot(-np.pi / 2, 0)), ('front', rot(np.pi, 0)), ('top', rot(np.pi, -np.pi / 2)), ('3/4 front', rot(-np.pi * 0.75, -0.35)), ('3/4 rear', rot(-np.pi * 0.25, -0.35))]:
    allv = np.vstack([a.vertices] + ([b.vertices] if b is not None else [])) @ R.T
    lo = allv[:, :2].min(0); span = (allv[:, :2].max(0) - lo).max()
    img, _ = view(a, R, 420, lo, span, (150, 150, 140))
    if b is not None:
        _, mb = view(b, R, 420, lo, span, (0, 0, 0))
        cs, _ = cv2.findContours(mb, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(img, cs, -1, (220, 120, 30), 2)
    cv2.putText(img, name, (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (40, 40, 40), 1, cv2.LINE_AA); tiles.append(img)
cv2.imwrite(out, np.hstack(tiles), [cv2.IMWRITE_JPEG_QUALITY, 88])
