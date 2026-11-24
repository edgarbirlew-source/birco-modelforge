#!/usr/bin/env python3
"""MF-AI3D-PAINTOUT-TOOL: paint out badges/lettering on a reference render.

Fills each box with surrounding surface colour by blending row-wise (left/right
edges) and column-wise (top/bottom edges) linear interpolation, so the body's
shading gradient carries through. Writes <name>_clean.png next to the output
dir; never overwrites the input.

Usage: paintout.py IN.png OUTDIR x0,y0,x1,y1 [x0,y0,x1,y1 ...]
Box is x0,y0,x1,y1 (end exclusive), optional ':blend' suffix. Pad 1-2 px beyond the badge edge.
"""
import sys, os
import numpy as np
from PIL import Image

def fill_box(a, x0, y0, x1, y1, k=2, mode='rows'):
    h, w, _ = a.shape
    x0, y0 = max(x0, k), max(y0, k)
    x1, y1 = min(x1, w - k), min(y1, h - k)
    L = a[y0:y1, x0-k:x0].mean(axis=1)          # (rows,3)
    R = a[y0:y1, x1:x1+k].mean(axis=1)
    T = a[y0-k:y0, x0:x1].mean(axis=0)          # (cols,3)
    B = a[y1:y1+k, x0:x1].mean(axis=0)
    nx, ny = x1 - x0, y1 - y0
    tx = ((np.arange(nx) + 0.5) / nx)[None, :, None]
    ty = ((np.arange(ny) + 0.5) / ny)[:, None, None]
    horiz = L[:, None, :] * (1 - tx) + R[:, None, :] * tx
    vert = T[None, :, :] * (1 - ty) + B[None, :, :] * ty
    # Default: row-wise only. Kathy's renders shade the body in horizontal
    # bands, so left/right edges carry the right colour; top/bottom edges
    # often hit trim lines and streak. mode='blend' mixes both.
    if mode == 'blend':
        a[y0:y1, x0:x1] = (horiz + vert) / 2
    else:
        a[y0:y1, x0:x1] = horiz

def main():
    src, outdir, boxes = sys.argv[1], sys.argv[2], sys.argv[3:]
    if not boxes:
        sys.exit("need at least one box")
    a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
    for b in boxes:
        parts = b.split(":")
        mode = parts[1] if len(parts) > 1 else 'rows'
        fill_box(a, *[int(v) for v in parts[0].split(",")], mode=mode)
    os.makedirs(outdir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(src))[0]
    out = os.path.join(outdir, stem + "_clean.png")
    if os.path.abspath(out) == os.path.abspath(src):
        sys.exit("refusing to overwrite input")
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out)
    print(out)

if __name__ == "__main__":
    main()
