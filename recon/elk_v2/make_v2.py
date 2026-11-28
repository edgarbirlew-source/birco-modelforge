import sys; sys.path.insert(0,'tools'); import numpy as np
from assemble2 import body; from write import write_glb; from load import load; from finish_tex import to_image; from hooves import build, TIPS
P,UV,F,N=body(); node=load('in/app_model.glb')[4]
cov=np.load('cov4k.npy'); col=np.load('col4k_fixed.npy'); pos=np.load('pos4k.npy')
x,y,z=pos[...,0],pos[...,1],pos[...,2]; lum=col.mean(-1); sat=col.max(-1)-col.min(-1)
dark=np.array([52,40,31],np.float32)*1.0
# white specks on the head and white leg ends -> dark brown (the hooves cover the leg ends)
head=cov&(x>0.5)&(y>-0.05)&(y<0.33)&(lum>140)&(sat<45)
legend=np.zeros_like(cov)
for t in TIPS.values(): legend|=cov&(np.linalg.norm(pos-np.array(t),axis=-1)<0.07)&(lum>90)
import scipy.ndimage as nd
m=nd.gaussian_filter((head|legend).astype(np.float32),1.5); m=np.clip(m*2,0,1)[...,None]
rel=np.clip(lum/np.maximum(lum.mean(),1),0.7,1.3)[...,None]
col=col*(1-m)+dark*rel*m
tex=to_image(col,cov); tex.save('elk_v2_basecolor.jpg',quality=92)
nrm=np.load('nrm4k.npy'); nt=to_image(nrm,np.ones_like(cov))
H=build(P)
meshes=[dict(name='elk_body',P=P,F=F,N=N,UV=UV,tex=tex,rough=0.82,normal_tex=nt,normal_scale=0.6)]
for k,(p,f,n) in H.items(): meshes.append(dict(name=k,P=p,F=f,N=n,color=(0.045,0.038,0.032,1),rough=0.42))
size=write_glb(sys.argv[1],meshes,{'name':'mf_real_size','scale':node['scale'],'translation':node['translation']})
print('wrote',sys.argv[1],size,'bytes; triangles',len(F)+sum(len(v[1]) for v in H.values()))
