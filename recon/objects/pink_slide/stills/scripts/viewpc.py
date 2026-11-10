import numpy as np,open3d as o3d,cv2,sys
pc=o3d.io.read_point_cloud(sys.argv[1]); P=np.asarray(pc.points); C=np.asarray(pc.colors)
views={'top':(0,1,2,1),'bottom':(0,1,2,-1),'side+y':(0,2,1,-1),'side-y':(0,2,1,1),'front':(1,2,0,1),'back':(1,2,0,-1)}
tiles=[]
for name,(a,b,depthax,sg) in views.items():
    img=np.full((420,620,3),255,np.uint8); zb=np.full((420,620),-1e9); s=2.6
    u=(310+P[:,a]*s*(1 if sg>0 or name.startswith('side') else -1)).astype(int); v=(210-(P[:,b]-(P[:,b].mean()))*s).astype(int); dz=P[:,depthax]*sg
    o=np.argsort(dz)
    for i in o:
        if 0<=u[i]<620 and 0<=v[i]<420: img[v[i],u[i]]=(C[i][::-1]*255).astype(np.uint8)
    cv2.putText(img,name,(5,20),0,0.6,(0,0,0),1); tiles.append(img)
cv2.imwrite(sys.argv[2],np.vstack([np.hstack(tiles[:3]),np.hstack(tiles[3:])]))
