import cv2,numpy as np,sys,glob,os
from concurrent.futures import ProcessPoolExecutor
src=sys.argv[1]; dst=sys.argv[2]
def one(f):
    I0=cv2.imread(f); I=cv2.resize(I0,(1000,750)); hsv=cv2.cvtColor(I,cv2.COLOR_BGR2HSV)
    h,s,v=hsv[...,0].astype(int),hsv[...,1].astype(int),hsv[...,2].astype(int)
    m=(((h>=150)|(h<=6))&(s>=45)&(v>=50)).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(m)
    if n<=1: return
    big=1+np.argmax(st[1:,cv2.CC_STAT_AREA]); seed=(lab==big).astype(np.uint8)
    for i in range(1,n):
        if st[i,cv2.CC_STAT_AREA]>0.1*st[big,cv2.CC_STAT_AREA]: seed[lab==i]=1
    gc=np.full(seed.shape,cv2.GC_BGD,np.uint8)
    gc[cv2.dilate(seed,np.ones((161,161),np.uint8))>0]=cv2.GC_PR_BGD
    gc[cv2.dilate(seed,np.ones((41,41),np.uint8))>0]=cv2.GC_PR_FGD
    gc[cv2.erode(seed,np.ones((5,5),np.uint8))>0]=cv2.GC_FGD
    bg=np.zeros((1,65),np.float64);fg=np.zeros((1,65),np.float64)
    cv2.grabCut(I,gc,None,bg,fg,6,cv2.GC_INIT_WITH_MASK)
    m=((gc==cv2.GC_FGD)|(gc==cv2.GC_PR_FGD)).astype(np.uint8)
    n,lab,st,_=cv2.connectedComponentsWithStats(m)
    if n>1:
        big=1+np.argmax(st[1:,cv2.CC_STAT_AREA]); m=(lab==big).astype(np.uint8)
    ff=m*255; mm=np.zeros((m.shape[0]+2,m.shape[1]+2),np.uint8); cv2.floodFill(ff,mm,(0,0),128)
    m=(ff!=128).astype(np.uint8)
    m=cv2.resize(m,(I0.shape[1],I0.shape[0]),interpolation=cv2.INTER_NEAREST)
    out=os.path.join(dst,os.path.relpath(f,src)).replace('.jpg','.png'); os.makedirs(os.path.dirname(out),exist_ok=True)
    cv2.imwrite(out,m*255)
fs=sorted(glob.glob(src+'/**/*.jpg',recursive=True))
with ProcessPoolExecutor(4) as ex: list(ex.map(one,fs))
