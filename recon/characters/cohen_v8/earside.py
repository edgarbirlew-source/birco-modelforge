import sys,numpy as np; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from pose7 import *
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); n=EARM['n']//2
for k in (2,6,7,1):
    R,t=C[k]; cc=-R.T@t
    d=[np.linalg.norm(EARM['V'][s*n:(s+1)*n].mean(0)-cc) for s in (0,1)]
    print(k,'visible half index',int(np.argmin(d)))
