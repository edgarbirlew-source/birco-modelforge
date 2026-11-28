import numpy as np
def read_obj_uv(p):
    V=[];T=[];FV=[];FT=[]
    for l in open(p):
        if l.startswith('v '): V.append([float(t) for t in l.split()[1:4]])
        elif l.startswith('vt '): T.append([float(t) for t in l.split()[1:3]])
        elif l.startswith('f '):
            s=[t.split('/') for t in l.split()[1:]]
            for k in range(1,len(s)-1):
                tri=[s[0],s[k],s[k+1]]; FV.append([int(t[0])-1 for t in tri]); FT.append([int(t[1])-1 for t in tri])
    V=np.array(V);T=np.array(T);FV=np.array(FV);FT=np.array(FT)
    # one vertex per (v,vt) pair
    pairs=np.stack([FV.ravel(),FT.ravel()],1); u,inv=np.unique(pairs,axis=0,return_inverse=True)
    return V[u[:,0]],T[u[:,1]],inv.reshape(-1,3),u[:,0],V,FV
