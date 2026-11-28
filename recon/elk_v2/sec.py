import sys,numpy as np; from PIL import Image, ImageDraw
v=np.load(sys.argv[1]); out=sys.argv[2]; s=700
x0,x1,y0,y1=0.5,1.02,0.05,0.62
h=v[(v[:,0]>x0-0.05)&(v[:,1]>y0)&(v[:,1]<y1)]
def img(a,b,c,lo,hi,sl=None,ax=None):
    I=np.full((s,s,3),40,np.uint8); P=h if sl is None else h[np.abs(h[:,ax]-sl)<0.005]
    u=((P[:,a]-lo[0])/(hi[0]-lo[0])*s).astype(int); w=((hi[1]-P[:,b])/(hi[1]-lo[1])*s).astype(int)
    dep=P[:,c]; o=np.argsort(dep); k=(u>=0)&(u<s)&(w>=0)&(w<s)
    col=np.clip((dep-dep.min())/(np.ptp(dep)+1e-9)*200+55,0,255).astype(np.uint8)
    for i in o:
        if k[i]: I[w[i],u[i]]=(col[i],col[i],255-col[i]) if sl is None else (255,255,0)
    im=Image.fromarray(I); d=ImageDraw.Draw(im)
    for t in np.arange(0,1,0.1):
        d.text((t*s,2),f'{lo[0]+t*(hi[0]-lo[0]):.2f}',fill=(255,120,120)); d.text((2,t*s),f'{hi[1]-t*(hi[1]-lo[1]):.2f}',fill=(255,120,120))
    return im
ims=[img(0,1,2,(x0,y0),(x1,y1)),img(0,1,2,(x0,y0),(x1,y1),0.0,2),img(0,1,2,(x0,y0),(x1,y1),0.05,2),img(2,1,0,(-0.26,y0),(0.26,y1))]
S=Image.new('RGB',(s*4,s)); [S.paste(im,(i*s,0)) for i,im in enumerate(ims)]; S.save(out)
