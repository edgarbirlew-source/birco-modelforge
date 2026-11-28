import sys; sys.path.insert(0,'tools')
import numpy as np; from geo import vnormals; from write import write_glb; from load import load
v=np.load(sys.argv[1]); f=np.load(sys.argv[2]); node=load('in/app_model.glb')[4]
write_glb(sys.argv[3],[dict(name='elk',P=v,F=f,N=vnormals(v,f))],{'name':'r','scale':node['scale'],'translation':node['translation']})
