"""Texel-space colour fixes on the transferred elk texture: blue smears -> the elk's own dark neck brown (keeping the
fur light/dark pattern), gentle shadow lift, light sharpening, and a fur-detail normal map from the colour."""
import numpy as np, scipy.ndimage as nd
col=np.load('col4k.npy'); cov=np.load('cov4k.npy'); pos=np.load('pos4k.npy')
x,y,z=pos[...,0],pos[...,1],pos[...,2]
r,g,b=col[...,0],col[...,1],col[...,2]
lum=0.3*r+0.59*g+0.11*b
blue=cov&(b>r+6)&(b>g+2)&~((y>0.3)&(x>-0.3))      # antlers (grey-blue tips) excluded
bluew=nd.gaussian_filter(blue.astype(np.float32),2.0); bluew=np.clip(bluew*1.6,0,1)*cov
neck=cov&~blue&(x>0.35)&(x<0.75)&(y>-0.15)&(y<0.15)
mane=np.median(col[neck],0); print('mane colour',mane, 'blue texels',blue.sum())
# fur pattern from the smear's own light/dark, around the mane colour
ml=lum[blue].mean() if blue.any() else 1; rel=np.clip(lum/ml,0.55,1.45)
new=mane[None,None,:]*rel[...,None]
col=col*(1-bluew[...,None])+new*bluew[...,None]
# shadow lift (baked-in darkness): brighten darks more than lights
c=np.clip(col/255,0,1); c=c**0.88; 
# light unsharp mask for crisper fur
bl=np.stack([nd.gaussian_filter(c[...,k],1.2) for k in range(3)],-1); c=np.clip(c+0.6*(c-bl),0,1)
col=c*255*cov[...,None]
np.save('col4k_fixed.npy',col)
# normal map from a fur height (high-pass of brightness), tangent space
L=0.3*c[...,0]+0.59*c[...,1]+0.11*c[...,2]
h=L-nd.gaussian_filter(L,4); h=nd.gaussian_filter(h,0.7)*cov
gy,gx=np.gradient(h); s=6.0
n=np.stack([-gx*s,gy*s,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)   # rows flipped later with the image
np.save('nrm4k.npy',((n*0.5+0.5)*255).astype(np.float32))
