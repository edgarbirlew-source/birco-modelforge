"""ModelForge measured model sheet: shared helpers.
A sheet is a set of orthographic-style views (front, side, back, three-quarter) of one asset, same scale, same baseline.
Coordinates: y = height above the sole (fraction of total height H), x = right in the image, z = forward (side view, +z = image left when the asset faces left).
"""
import json, os, numpy as np, cv2

class View:
    def __init__(self, name, rgba, figure_y, cx=None):
        self.name = name
        self.rgb = rgba[:, :, :3]
        self.mask = rgba[:, :, 3] > 128
        self.top, self.sole = figure_y            # rows of the top and the sole
        self.H = float(self.sole - self.top)
        cols = np.where(self.mask.any(axis=0))[0]
        self.x0, self.x1 = int(cols.min()), int(cols.max())
        self.cx = float(cx) if cx is not None else (self.x0 + self.x1) / 2.0
    def row(self, f):  # height fraction -> pixel row
        return int(round(self.sole - f * self.H))
    def runs(self, f, min_w=0.004):
        """silhouette runs at height f as list of (u0,u1) in H units relative to cx (image-right positive)"""
        y = min(max(self.row(f), 0), self.mask.shape[0] - 1)
        r = self.mask[y]; out = []; s = None
        for x in range(len(r)):
            if r[x] and s is None: s = x
            if (not r[x]) and s is not None: out.append((s, x)); s = None
        if s is not None: out.append((s, len(r)))
        return [((a - self.cx) / self.H, (b - self.cx) / self.H) for a, b in out if (b - a) / self.H > min_w]
    def extent(self, f):
        r = self.runs(f)
        return (r[0][0], r[-1][1]) if r else None
    def frac_of_row(self, y): return (self.sole - y) / self.H

def load_views(folder, names=("front", "threequarter", "side", "back")):
    meta = json.load(open(os.path.join(folder, "views.json")))
    views = {}
    for i, n in enumerate(names):
        if i >= len(meta): break
        rgba = cv2.imread(os.path.join(folder, f"view_{i}.png"), cv2.IMREAD_UNCHANGED)
        views[n] = View(n, rgba, meta[i]["figure_y"])
    return views

def smooth_mask_edges(v): return v
