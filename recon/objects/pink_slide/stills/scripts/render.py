import numpy as np,cv2,sys
W=sys.argv[1]; z=np.load(W+'/mesh_dec.npz'); V=z['V'];F=z['F'];C=z['C'];FM=z['FM']
def rot(az,el):
    az,el=np.radians(az),np.radians(el)
    Rz=np.array([[np.cos(az),-np.sin(az),0],[np.sin(az),np.cos(az),0],[0,0,1]])
    Rx=np.array([[1,0,0],[0,np.cos(el),-np.sin(el)],[0,np.sin(el),np.cos(el)]])
    return Rx@Rz
def render(az,el,mode,S=600,label=''):
    c=(V.max(0)+V.min(0))/2; R=rot(az,el)
    # camera looks along +y after rotation; screen x = X, screen y = -Z
    Q=(V-c)@R.T; sc=S*0.42/np.abs(V-c).max()
    x=Q[:,0]*sc+S/2; y=-Q[:,2]*sc+S/2; dep=Q[:,1]
    tri=V[F]; n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
    nv=n@R.T; light=np.array([0.3,-0.8,0.5]); light/=np.linalg.norm(light)
    sh=np.clip(np.abs(nv@light),0,1)*0.65+0.35
    if mode=='scan': col=C[F].mean(1)
    else:
        col=np.where(FM[:,None],np.array([0.93,0.62,0.74]),np.array([0.15,0.45,1.0]))
    col=np.clip(col*sh[:,None],0,1)
    img=np.full((S,S,3),255,np.uint8)
    order=np.argsort(-dep[F].mean(1))
    pts=np.stack([x,y],1)
    for i in order:
        cv2.fillConvexPoly(img,np.round(pts[F[i]]*4).astype(np.int32),tuple(int(v*255) for v in col[i][::-1]),lineType=cv2.LINE_AA,shift=2)
    cv2.putText(img,label,(10,25),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,0,0),2)
    return img
views=[(0,0,'right side'),(180,0,'left side'),(0,-89,'bottom (sole)'),(270,10,'toe'),(0,89,'top'),(35,30,'perspective')]
for mode,out in (('scan','six_views.jpg'),('cov','measured_vs_filled.jpg')):
    ims=[render(a,e,mode,label=l) for a,e,l in views]
    g=np.vstack([np.hstack(ims[:3]),np.hstack(ims[3:])])
    if mode=='cov':
        cv2.rectangle(g,(10,1170),(30,1190),(int(.74*255),int(.62*255),int(.93*255)),-1);cv2.putText(g,'measured (within 1 mm of a measured point)',(40,1188),cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,0,0),2)
        cv2.rectangle(g,(560,1170),(580,1190),(255,115,38),-1);cv2.putText(g,'filled in (no measured point within 1 mm)',(590,1188),cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,0,0),2)
    cv2.imwrite(W+'/'+out,g)
