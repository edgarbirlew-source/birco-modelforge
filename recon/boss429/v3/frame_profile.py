import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage as nd
WB=2.743; R=0.33
def load(i, flip):
    im=Image.open(f'photo_{i}.jpg').convert('L')
    return np.asarray(ImageOps.mirror(im) if flip else im).astype(float)
def frame(rear, front):
    (rx,ry),(fx,fy)=rear,front; ang=np.arctan2(fy-ry,fx-rx); s=np.hypot(fx-rx,fy-ry)/WB
    c,sn=np.cos(-ang),np.sin(-ang)
    def f(x,yp):
        dx,dy=np.asarray(x)-fx,np.asarray(yp)-fy
        u=dx*c-dy*sn; v=dx*sn+dy*c
        return u/s, R-v/s
    return f,s
def prof(i, rear, front, thr, flip):
    a=load(i,flip); m=a<thr; m=nd.binary_opening(m,iterations=1)
    lab,n=nd.label(m); ss=nd.sum(m,lab,range(1,n+1)); m=lab==(np.argmax(ss)+1)
    m=nd.binary_fill_holes(nd.binary_closing(m,iterations=4))
    f,s=frame(rear,front); H,W=m.shape
    xs=[x for x in range(W) if m[:,x].any()]; tops=[np.nonzero(m[:,x])[0][0] for x in xs]
    tops=nd.median_filter(np.array(tops,float),9)
    y,z=f(np.array(xs,float),tops)
    p=np.c_[y,z]
    cy,cz=f(W/2,H/2); L=p[:,0].max()-p[:,0].min(); k=4.76/L
    q=p.copy(); q[:,0]=cy+(p[:,0]-cy)*k; q[:,1]=cz+(p[:,1]-cz)*k
    print(i,'scale',round(s,1),'L',round(L,3),'k',round(k,3),'pp',round(float(cy),2),round(float(cz),2),'front ovh',q[:,0].max().round(3),'rear ovh',(-q[:,0].min()-WB).round(3),'top',q[:,1].max().round(3), 'top raw', p[:,1].max().round(3))
    return q, m
W3=1280
Q1,m1=prof(1,(322,311),(1012,321),80,False)
Q3,m3=prof(3,(W3-1-967,262),(W3-1-268,270),110,True)
np.save('q1.npy',Q1); np.save('q3.npy',Q3)
