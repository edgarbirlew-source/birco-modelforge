"""Read paint and wheel finish hints from an owner photo (no geometry comes from photos here).

python engine/customize/photo_guide.py PHOTO.jpg REGIONS.json OUT.json
REGIONS.json: {"paint": [[x0,y0,x1,y1], ...], "rim": [[...]]} in photo pixels; optional "_bands": {"rim": [60, 90]}.
Per region set: keep pixels between luminance percentiles (default 25th-75th; bright metal uses a higher band) (drops specular
highlights, reflections of sky/trees and contact shadows), report the median colour. This is a
colour HINT for a clean material, never a texture: nothing from the photo is baked into paint.
"""
import sys, json
from PIL import Image
import numpy as np

photo, regions, out = sys.argv[1:4]
im = np.asarray(Image.open(photo).convert('RGB')).astype(float)
R = json.load(open(regions))
res = {'schema': 'birco-photo-guide/1', 'photo': photo, 'regions': R, 'method': 'median of pixels inside a luminance percentile band per region set (default P25-P75)', 'hints': {}}
for k, boxes in R.items():
    if k.startswith('_'):
        continue
    px = np.concatenate([im[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in boxes])
    lum = px @ [0.2126, 0.7152, 0.0722]
    band = R.get('_bands', {}).get(k, [25, 75])
    lo, hi = np.percentile(lum, band)
    sel = px[(lum >= lo) & (lum <= hi)]
    med = np.median(sel, axis=0)
    res['hints'][k] = {'srgb_hex': '#%02x%02x%02x' % tuple(int(round(c)) for c in med), 'pixels_used': int(len(sel)), 'pixels_total': int(len(px)),
                       'percentile_band': band, 'luminance_band': [round(lo, 1), round(hi, 1)]}
json.dump(res, open(out, 'w'), indent=1)
print(json.dumps(res['hints']))
