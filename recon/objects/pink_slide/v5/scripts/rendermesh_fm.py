import numpy as np,cv2,sys
z=np.load(sys.argv[1]); V=z['V'];F=z['F'];FM=z['FM']; out=sys.argv[2]
def rot(az,el):
    az,el=np.radians(az),np.radians(el)
    Rz=np.array([[np.cos(az),-np.sin(az),0],[np.sin(az),np.cos(az),0],[0,0,1]]); Rx=np.array([[1,0,0],[0,np.cos(el),-np.sin(el)],[0,np.sin(el),np.cos(el)]]); return Rx@Rz
def render(az,el,label,S=500):
    c=(V.max(0)+V.min(0))/2; R=rot(az,el); Q=(V-c)@R.T; sc=S*0.42/np.abs(V-c).max()
    x=Q[:,0]*sc+S/2; y=-Q[:,2]*sc+S/2; dep=Q[:,1]
    tri=V[F]; n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
    sh=np.clip(np.abs((n@R.T)@np.array([0.3,-0.8,0.5])/np.linalg.norm([0.3,-0.8,0.5])),0,1)*0.7+0.3
    img=np.full((S,S,3),255,np.uint8); pts=np.stack([x,y],1)
    for i in np.argsort(-dep[F].mean(1)): cv2.fillConvexPoly(img,np.round(pts[F[i]]*4).astype(np.int32),tuple(int(c*sh[i]) for c in ((80,110,235) if FM[i] else (235,140,60))),shift=2)
    cv2.putText(img,label,(10,25),0,0.7,(0,0,0),2); return img
v=[(0,0,'side'),(180,0,'other side'),(0,89,'top'),(0,-89,'bottom'),(90,0,'heel'),(35,30,'3/4')]
ims=[render(*a) for a in v]; cv2.imwrite(out,np.vstack([np.hstack(ims[:3]),np.hstack(ims[3:])]))
