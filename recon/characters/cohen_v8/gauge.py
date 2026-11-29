# Place the solved face on the skull: scale about the photo-11 camera (keeps the front view exact) so the face
# profile meets the side-photo outlines under the side photos' head cameras.
import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
F=dict(np.load('/tmp/claude-0/cohen/v8/face_fix.npz')); X=F['X']; views=list(F['views']); Cm=F['cams']
Rm,_=cv2.Rodrigues(Cm[views.index(11),:3]); C11=-Rm.T@Cm[views.index(11),3:]
heads={int(k):x for k,x in json.load(open('/tmp/claude-0/cohen/work/headfinal.json')).items()}
MID=[10,151,9,8,168,6,197,195,5,4,1,19,94,2,164,0,11,12,13,14,15,16,17,18,200,199,175,152]
M={}
for k,f in ((2,'m02b'),(6,'m06')):
    m=cv2.imread('/tmp/claude-0/cohen/orig/%s.png'%f,0); M[k]=cv2.resize(m,(3000,4000),interpolation=cv2.INTER_NEAREST)>127
def off(XX,k):
    uv,zc,_=project(XX,heads[k]['p'],3000,4000); s=np.sign(uv[1,0]-uv[[234,454],0].mean()); o=[]
    for i in MID:
        r=int(round(uv[i,1])); row=np.where(M[k][r])[0]; cand=row[np.abs(row-uv[i,0])<250]
        o.append(((cand.max() if s>0 else cand.min())-uv[i,0])*s*zc[i]/FFULL if len(cand) else np.nan)
    return np.array(o)
best=None
for s in np.linspace(0.95,1.03,33):
    XX=C11+s*(X-C11); o=np.r_[off(XX,2),off(XX,6)]; e=np.nanmean(np.abs(o))
    if best is None or e<best[0]: best=(e,s,np.nanmean(off(XX,2)),np.nanmean(off(XX,6)))
print('best scale %.4f  mean |gap| %.2f cm  photo2 %.2f photo6 %.2f'%(best[1],best[0]*100,best[2]*100,best[3]*100))
s=best[1]; XX=C11+s*(X-C11)
print('face width cm %.1f'%(np.linalg.norm(XX[234]-XX[454])*100))
np.savez('/tmp/claude-0/cohen/v8/face_final.npz',X=XX,cams=Cm,views=views,scale=s)
