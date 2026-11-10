import numpy as np,json,sys,cv2
f=sys.argv[1]; b=json.load(open(sys.argv[2])); out=sys.argv[3]
z=np.load(f); P=z['P']; C=z['C'] if 'C' in z else np.full((len(P),3),200)
A=np.array(b['axes']);c=np.array(b['c']);q=(P-c)@A.T
S=300/max(b['half']);tiles=[]
for (i,j,flipj) in [(0,1,1),(0,2,1),(1,2,1)]:
    Wd=int(2*b['half'][i]*S)+20;Hd=int(2*b['half'][j]*S)+20
    img=np.full((Hd,Wd,3),255,np.uint8)
    # depth sort along the remaining axis
    k=3-i-j; o=np.argsort(q[:,k] if (i,j)!=(0,1) else q[:,2])
    x=((q[o,i]+b['half'][i])*S+10).astype(int); y=((b['half'][j]-q[o,j])*S+10).astype(int)
    ok=(x>=0)&(x<Wd)&(y>=0)&(y<Hd); img[y[ok],x[ok]]=C[o][ok][:,::-1]
    tiles.append(img)
Hm=max(t.shape[0] for t in tiles)
tiles=[cv2.copyMakeBorder(t,0,Hm-t.shape[0],0,4,cv2.BORDER_CONSTANT,value=(0,0,0)) for t in tiles]
cv2.imwrite(out,np.hstack(tiles))
