#!/usr/bin/env python3
"""Self-test for paintout.py. Run: python3 engine/ai3d/vehicle/paintout_test.py"""
import os, sys, tempfile, subprocess
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))

def main():
    with tempfile.TemporaryDirectory() as d:
        a = np.zeros((64, 64, 3), np.uint8)
        a[:] = np.linspace(50, 200, 64).astype(np.uint8)[None, :, None]
        a[20:30, 20:40] = [255, 0, 0]  # fake red badge
        src = os.path.join(d, 't.png')
        Image.fromarray(a).save(src)
        out = subprocess.check_output([sys.executable, os.path.join(HERE, 'paintout.py'), src, os.path.join(d, 'out'), '18,18,42,32'], text=True).strip()
        b = np.asarray(Image.open(out)).astype(int)
        red = int(((b[..., 0] > 240) & (b[..., 1] < 10)).sum())
        assert red == 0, f'badge pixels left: {red}'
        # gradient carries through: filled row stays monotonic left to right
        row = b[25, 18:42, 1]
        assert all(row[i] <= row[i + 1] + 1 for i in range(len(row) - 1)), 'gradient broken'
        # input untouched
        assert np.array_equal(np.asarray(Image.open(src)), a), 'input changed'
    print('paintout_test: PASS')

if __name__ == '__main__':
    main()
