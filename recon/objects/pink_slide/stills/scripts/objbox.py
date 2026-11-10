import pycolmap,numpy as np,json,sys
S=sys.argv[1]; rec=pycolmap.Reconstruction(S+'/undist/sparse')
P=[];E=[]
for p in rec.points3D.values():
    if p.track.length()>=3 and p.error<1.5: P.append(p.xyz)
P=np.array(P); c=np.median(P,0)
d=np.linalg.norm(P-c,axis=1); P=P[d<np.percentile(d,98)*1.2]
c=P.mean(0); U,s,Vt=np.linalg.svd(P-c,full_matrices=False); q=(P-c)@Vt.T
lo=np.percentile(q,0.5,0);hi=np.percentile(q,99.5,0); cc=c+((lo+hi)/2)@Vt; half=(hi-lo)/2*1.2
json.dump(dict(c=cc.tolist(),axes=Vt.tolist(),half=half.tolist()),open(S+'/objbox.json','w'))
np.save(S+'/obj_sparse.npy',P); print(len(P),half*2)
