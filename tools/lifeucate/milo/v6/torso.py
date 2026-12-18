# v5 has no torso under the tank top; add a skin-coloured inner torso so the armholes show skin, not the shirt's far side
import sys,os,io; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); from gl import *
from PIL import Image
G0=G(sys.argv[1]); g=G0.g; out=sys.argv[2]; INS=float(os.environ.get('TINS','0.007'))
m=g['meshes'][1]; sh=[p for p in m['primitives'] if g['materials'][p['material']].get('name')=='top_plain'][0]
P=G0.acc(sh['attributes']['POSITION']).astype(float); N=G0.acc(sh['attributes']['NORMAL']).astype(float); I=G0.acc(sh['indices']).reshape(-1,3)
# smooth welded normals for a clean offset
key=np.round(P*5e4).astype(np.int64); _,w=np.unique(key,axis=0,return_inverse=True); w=w.ravel()
fn=np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]); A=np.zeros((w.max()+1,3))
for k in range(3): np.add.at(A,w[I[:,k]],fn)
A/=np.maximum(np.linalg.norm(A,axis=1,keepdims=True),1e-12); Nw=A[w]
if np.mean((Nw*N).sum(1))<0: Nw=-Nw
Q=P-INS*Nw
# cap the two armhole openings of the inner torso so nothing shows through
from eyedata import loops
rep=np.zeros(w.max()+1,int); rep[w]=np.arange(len(P)); Iw=w[I]
E=np.sort(np.vstack([Iw[:,[0,1]],Iw[:,[1,2]],Iw[:,[2,0]]]),1); ue,ce=np.unique(E,axis=0,return_counts=True)
Js_=G0.acc(sh['attributes']['JOINTS_0']).astype(int); Ws_=G0.acc(sh['attributes']['WEIGHTS_0']).astype(float)
NJ=len(g['skins'][0]['joints']); Dsh=np.zeros((len(P),NJ))
for k in range(4): np.add.at(Dsh,(np.arange(len(P)),Js_[:,k]),Ws_[:,k])
newT=[I]; extraQ=[]; extraN=[]; extraD=[]; nb=len(P)
for L in loops(ue[ce==1]):
    L=np.array(L); vv=rep[L]; c=Q[vv].mean(0)
    print('loop',len(L),'centre',c.round(3))
    if abs(c[0])<0.06 or len(L)<10: continue
    cc=c.copy(); cc[0]-=np.sign(c[0])*0.01
    # cap gets its own rim copies with one shared normal, so it shades evenly (no fan streaks)
    pn=np.array([np.sign(c[0]),0,0.])
    base=nb+sum(len(e) for e in extraQ)
    extraQ.append(np.vstack([Q[vv],cc[None]])); extraN.append(np.tile(pn,(len(vv)+1,1)))
    extraD.append(np.vstack([Dsh[vv],Dsh[vv].mean(0)[None]]))
    rv=base+np.arange(len(vv)); ci=base+len(vv)
    F=np.array([(rv[i],rv[(i+1)%len(vv)],ci) for i in range(len(vv))])
    Qx=np.vstack([Q]+extraQ)
    n=np.cross(Qx[F[:,1]]-Qx[F[:,0]],cc-Qx[F[:,0]])
    if np.mean(n[:,0]*np.sign(c[0]))<0: F=F[:,[1,0,2]]
    newT.append(F)
# keep only the torso near the armholes (a cup behind each opening): the rest is never seen and can poke through shirt folds in Climb
TR=float(os.environ.get('TR','0'))
if TR>0 and len(extraQ):
    cen=np.array([e[-1] for e in extraQ]); dmin=np.min(np.linalg.norm(Q[:,None]-cen[None],axis=2),1)
    newT[0]=I[(dmin[I]<TR).all(1)]
Q=np.vstack([Q]+extraQ); Nw=np.vstack([Nw]+extraN); Dall=np.vstack([Dsh]+extraD)
J2=np.argsort(-Dall,1)[:,:4]; W2=np.take_along_axis(Dall,J2,1); W2/=W2.sum(1,keepdims=True); IT=np.vstack(newT)
bp=g['meshes'][0]['primitives'][0]; ba=bp['attributes']; UV=G0.acc(ba['TEXCOORD_0']).astype(float); B=G0.acc(ba['POSITION']).astype(float)
tex=g['materials'][bp['material']]['pbrMetallicRoughness']['baseColorTexture']['index']; im_i=g['textures'][tex]['source']
bv=g['bufferViews'][g['images'][im_i]['bufferView']]; img=np.asarray(Image.open(io.BytesIO(bytes(G0.B[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]))).convert('RGB')).astype(float); h,wd=img.shape[:2]
def lin(c): c=c/255.; return np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)
# skin reference: neck base just above the neckline, front
ref=np.where((B[:,1]>0.85)&(B[:,1]<0.89)&(np.abs(B[:,0])<0.04)&(B[:,2]>0))[0]
px=np.clip((UV[ref,0]%1)*wd,0,wd-1).astype(int); py=np.clip((UV[ref,1]%1)*h,0,h-1).astype(int); cols=img[py,px]; med=np.median(cols,0)
score=[np.linalg.norm(img[max(y-12,0):y+12,max(x-12,0):x+12].reshape(-1,3).mean(0)-med)+2*img[max(y-12,0):y+12,max(x-12,0):x+12].reshape(-1,3).std(0).sum() for x,y in zip(px,py)]
pick=ref[int(np.argmin(score))]
VC=np.clip(lin(med)*float(os.environ.get('TDARK','0.85'))/lin(img[py[int(np.argmin(score))],px[int(np.argmin(score))]]),0,1)
uv=UV[pick][None]+0.004*(Q[:,[0,1]]-Q[:,[0,1]].mean(0))/np.ptp(Q[:,[0,1]],0).max()
na={'POSITION':G0.add(Q.astype(np.float32),5126,'VEC3',34962,True),'NORMAL':G0.add(Nw.astype(np.float32),5126,'VEC3',34962),
    'TEXCOORD_0':G0.add(uv.astype(np.float32),5126,'VEC2',34962),'COLOR_0':G0.add(np.tile(VC,(len(Q),1)).astype(np.float32),5126,'VEC3',34962),
    'JOINTS_0':G0.add(J2.astype(np.uint16),5123,'VEC4',34962),'WEIGHTS_0':G0.add(W2.astype(np.float32),5126,'VEC4',34962)}
m['primitives'].append({'attributes':na,'indices':G0.add(IT.ravel().astype(np.uint32),5125,'SCALAR',34963),'material':bp['material']})
g['materials'][bp['material']]['doubleSided']=True
G0.save(out); print('torso verts',len(Q),'skin',med.astype(int),'vc',VC.round(2))
