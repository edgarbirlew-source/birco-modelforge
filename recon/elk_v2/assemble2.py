import sys; sys.path.insert(0,'tools'); import numpy as np
from objuv import read_obj_uv; from geo import vnormals
def body(obj='pos4k.obj'):
    P,UV,F,vid,V,FV=read_obj_uv(obj); N=vnormals(V,FV)[vid]
    return P,np.stack([UV[:,0],1-UV[:,1]],1),F,N
