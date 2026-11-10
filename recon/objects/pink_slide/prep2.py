import pycolmap,numpy as np,json,sys,os,cv2
W=sys.argv[1]; k=sys.argv[2]; M=f'{W}/m{k}'
rec=pycolmap.Reconstruction(M+'/undist/sparse')
masks={im.image_id:cv2.imread(M+'/masks/'+im.name.replace('.jpg','.png'),0) for im in rec.images.values()}
xys={i:np.array([p.xy for p in im.points2D]) for i,im in rec.images.items()}
pid=[];P=[];vote=[]
for p3id,p in rec.points3D.items():
    tr=p.track.elements
    if len(tr)<3: continue
    inn=0;tot=0
    for e in tr:
        xy=xys[e.image_id][e.point2D_idx]; m=masks[e.image_id]
        if m is None: continue
        x,y=int(xy[0]),int(xy[1]); tot+=1
        if 0<=y<m.shape[0] and 0<=x<m.shape[1] and m[y,x]>0: inn+=1
    if tot: P.append(p.xyz); vote.append(inn/tot)
P=np.array(P);vote=np.array(vote)
obj=P[vote>0.8]; bg=P[vote<0.05]
print('obj pts',len(obj),'bg',len(bg))
oc=np.median(obj,0); r=np.linalg.norm(obj-oc,axis=1); obj=obj[r<np.percentile(r,98)*1.05]
sp=np.percentile(np.linalg.norm(obj-oc,axis=1),90)
up=np.mean([-im.cam_from_world().rotation.matrix()[1] for im in rec.images.values()],0); up/=np.linalg.norm(up)
near=bg[np.linalg.norm(bg-oc,axis=1)<sp*2.5]
rng=np.random.default_rng(0);best=None;tol=sp*0.006
for _ in range(4000):
    s=near[rng.choice(len(near),3,replace=False)]; n=np.cross(s[1]-s[0],s[2]-s[0])
    if np.linalg.norm(n)<1e-12: continue
    n/=np.linalg.norm(n)
    if abs(n@up)<0.7: continue
    d=-n@s[0]; c=np.sum(np.abs(near@n+d)<tol)
    if best is None or c>best[0]: best=(c,n,d)
c,n,d=best
if (oc@n+d)<0: n,d=-n,-d
inl=near[np.abs(near@n+d)<tol]
# refine by least squares
cen=inl.mean(0);u,s,vt=np.linalg.svd(inl-cen,full_matrices=False);n2=vt[2]*np.sign(vt[2]@n);n,d=n2,-n2@cen
h=obj@n+d
print('plane inliers',c,len(near),'obj height range',np.percentile(h,[1,50,99]))
ob=obj[h>-tol*2]
proj=ob-np.outer(ob@n+d,n); m=proj.mean(0); u,s,vt=np.linalg.svd(proj-m,full_matrices=False)
a1=vt[0]-n*(vt[0]@n);a1/=np.linalg.norm(a1);a2=np.cross(n,a1)
q1=(ob-m)@a1;q2=(ob-m)@a2;hh=ob@n+d
lo=np.array([np.percentile(q1,0.5),np.percentile(q2,0.5),0]);hi=np.array([np.percentile(q1,99.5),np.percentile(q2,99.5),np.percentile(hh,99.8)])
pad=(hi-lo)*0.22; lo-=pad;hi+=pad;lo[2]=0;hi[2]+=pad[2]
cen=m+a1*(lo[0]+hi[0])/2+a2*(lo[1]+hi[1])/2+n*(lo[2]+hi[2])/2
json.dump(dict(n=n.tolist(),d=float(d),c=cen.tolist(),axes=[a1.tolist(),a2.tolist(),n.tolist()],half=((hi-lo)/2).tolist(),above=float(-tol),tol=float(tol)),open(M+'/objbox.json','w'),indent=1)
np.save(M+'/obj_sparse.npy',ob)
print('box size',(hi-lo).round(4),'ratio L/W',(hi-lo)[0]/(hi-lo)[1],'H/L',(hi-lo)[2]/(hi-lo)[0])
