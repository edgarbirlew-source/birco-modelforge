import numpy as np, scipy.ndimage as nd
from PIL import Image
def pad(img,cov,px=12):
    d,(iy,ix)=nd.distance_transform_edt(~cov,return_indices=True); out=img[iy,ix]; return out
def to_image(col,cov):
    c=pad(col,cov); c=np.flipud(c); return Image.fromarray(np.clip(c,0,255).astype(np.uint8))
