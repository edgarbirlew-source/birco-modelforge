import sys,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); R,t=C[11]; tiles=[]
for b in (0.2,0.6,1.0):
    for jaw in ((0.0,),):
        V=posed({'eyeBlinkLeft':b,'eyeBlinkRight':b})
        pc=V[nS:nS+478]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=uv[[33,263]].mean(0); s=np.linalg.norm(uv[33]-uv[263])*0.75
        box=(int(c[0]-s),int(c[1]-s*0.45),int(c[0]+s),int(c[1]+s*0.45)); tiles.append(cv2.resize(render(V,F,R,t,box,900/(box[2]-box[0]),col=COL,mat=MAT)[0],(600,270)))
V=posed({'jawOpen':0.6}); pc=V[nS:nS+478]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]
c=uv[[13,152]].mean(0); s=np.ptp(uv[:,0])*0.45; box=(int(c[0]-s),int(c[1]-s*0.45),int(c[0]+s),int(c[1]+s*0.45))
tiles.append(cv2.resize(render(V,F,R,t,box,900/(box[2]-box[0]),col=COL,mat=MAT)[0],(600,270)))
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(tiles[:2]),np.hstack(tiles[2:])]))
