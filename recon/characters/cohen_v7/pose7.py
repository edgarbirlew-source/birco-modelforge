# Posed v7 head: weights dict -> vertices; scene assembly shared by tests and the video retarget.
import sys,numpy as np; sys.path.insert(0,'/tmp/claude-0/cohen/src')
O='/tmp/claude-0/cohen/v8/'
G=np.load(O+'head_geo_c.npz',allow_pickle=True); M=np.load(O+'mouth7.npz')
names=list(M['names']); Dm=M['D']; Vm=M['V']; nA=int(M['nA'])
# seal the closed mouth at rest: each inner-lip point meets its partner on the other lip (no slit to see teeth through)
from scipy.spatial import cKDTree
nS=int(G['nS']); lp=np.array(G['loops'][3],int)+nS; Vm=Vm.copy()
_d,_i=cKDTree(Vm[lp]).query(Vm[lp],k=2); _m=(Vm[lp]+Vm[lp[_i[:,1]]])/2; _sealD=_m-Vm[lp]; Vm[lp]=_m
eyeV=G['eyeV']; eyeF=G['eyeF']; col0=np.load(O+'head_col.npy')
# upper-lip vermilion (Edgar 01:04Z "tucking his top lip"): the red of the upper lip was painted too thin and sat flat.
# Region between the outer and inner upper-lip contours in canonical UV space; pout it forward and paint it lip-pink.
from matplotlib.path import Path as _Path
_cn=np.load(O+'canon.npz'); _UV=G['UVs']
_OUT=[61,185,40,39,37,0,267,269,270,409,291]; _INN=[308,415,310,311,312,13,82,81,80,191,78]
_poly=_Path(np.r_[_cn['UV'][_OUT],_cn['UV'][_INN]])
_inU=_poly.contains_points(_UV)
_fi=np.arange(nS,nS+len(_UV))
# soft weight: distance (in UV) inside the polygon edge, 0 at the outer contour -> 1 in the middle
_ed=np.r_[_cn['UV'][_OUT],_cn['UV'][_INN]]; 
_dE=np.min(np.linalg.norm(_UV[:,None]-_ed[None],axis=2),1)
_wl=np.where(_inU,np.clip(_dE/0.009,0,1)**1.5,0.0)
UPLIP_W=np.zeros(len(Vm)); UPLIP_W[_fi]=_wl
# his upper lip is fuller than the fit (video: upper red height 0.054 of face width talking, model 0.044): grow the red up over the border
_oc=_cn['UV'][_OUT]; _segd=np.full(len(_UV),9.0)
for _a,_b in zip(_oc[:-1],_oc[1:]):
    _u=np.clip(((_UV-_a)@(_b-_a))/((_b-_a)@(_b-_a)),0,1); _segd=np.minimum(_segd,np.linalg.norm(_UV-(_a+_u[:,None]*(_b-_a)),axis=1))
_cw=np.clip(1-np.abs(_UV[:,0]-0.5)/0.11,0,1)**0.7     # fade toward the mouth corners
UPLIP_X=float(__import__('os').environ.get('UPLIP_X','0.0075'))
_wx=np.where(~_inU&(_UV[:,1]<0.70),np.clip(1-_segd/UPLIP_X,0,1)*_cw,0.0)
UPLIP_W2=np.zeros(len(Vm)); UPLIP_W2[_fi]=np.maximum(_wl,_wx)
# inner weight (near the mouth opening): used to evert the lip while talking so it never rolls in
_ic=_cn['UV'][_INN]; _segi=np.full(len(_UV),9.0)
for _a,_b in zip(_ic[:-1],_ic[1:]):
    _u=np.clip(((_UV-_a)@(_b-_a))/((_b-_a)@(_b-_a)),0,1); _segi=np.minimum(_segi,np.linalg.norm(_UV-(_a+_u[:,None]*(_b-_a)),axis=1))
UPLIP_IN=np.zeros(len(Vm)); UPLIP_IN[_fi]=np.where(_inU|(_segi<0.004),np.clip(1-_segi/0.02,0,1),0)*_cw
tag=M['tag']
_nt=int((tag==2).sum()); _u=np.linspace(-1,1,_nt); _v=np.zeros(_nt)
_tc=np.array([0.74,0.70,0.63])[None]*(1-0.55*np.abs(_u)**2)[:,None]*(1-0.18*_v)[:,None]
_tc*=(0.82+0.18*np.abs(np.cos(_u*np.pi*3.5)))[:,None]
_tc=M['tcol'] if 'tcol' in M.files else _tc
COL=np.r_[col0[:nA],np.tile([0.20,0.07,0.07],(int((tag==1).sum()),1)),_tc,col0[nA:]]
# mouth inside: pink mucosa just behind the lips fading to a deep dark throat (was one flat dark red)
_pi=np.where(tag==1)[0]; _lc=Vm[lp].mean(0); _dp=np.clip(((_lc-Vm[_pi])@G['fwd'])/0.03,0,1)
COL[_pi]=np.array([0.52,0.24,0.24])[None]*(1-_dp[:,None])**1.4+np.array([0.07,0.02,0.02])[None]*(1-(1-_dp[:,None])**1.4)
GAIN={'mouthSmileLeft':1.8,'mouthSmileRight':1.8,'eyeSquintLeft':1.3,'eyeSquintRight':1.3}
# ---- eyes: clean procedural eyeballs (sclera, iris in his colour from photo 11, pupil) instead of smeared photo paint ----
import cv2,json as _js
EY=G['eyes']
import trimesh as _tm
_sp=_tm.creation.icosphere(6,1.0); nE=len(_sp.vertices)
eyeV=np.concatenate([_sp.vertices*EY[e,3]+EY[e,:3] for e in range(2)]); eyeF=np.concatenate([_sp.faces+e*nE for e in range(2)])
import open3d as _o3d
LINER_X=float(__import__('os').environ.get('LINER_X','0.008'))
# socket liner: a pink-red shell just behind each eyeball, so the inner eye corner never shows a hole into the head
_ls=_tm.creation.icosphere(4,1.0); _fwd=G['fwd']; _LV=[];_LF=[];_LC=[]
for e in range(2):
    dn=_ls.vertices; keep=((dn@_fwd)<0.55)|((dn@_fwd)<0.92)&(dn@(EY[1-e,:3]-EY[e,:3])>0.004); fk=_ls.faces[keep[_ls.faces].all(1)]
    _LF.append(fk+e*len(dn)); _nas=EY[1-e,:3]-EY[e,:3]; _nas-=(_nas@_fwd)*_fwd; _nas/=np.linalg.norm(_nas); _sn=dn@_nas
    _r=EY[e,3]+0.0010+LINER_X*np.clip((_sn-0.35)/0.35,0,1)
    _o=EY[e,:3]-_fwd*0.0020; _hit=np.full(len(dn),np.inf)
    for _pose in ({},{'eyeBlinkLeft':1,'eyeBlinkRight':1},{'eyeSquintLeft':1.3,'eyeSquintRight':1.3},{'eyeWideLeft':1,'eyeWideRight':1}):
        _Vp=Vm[:nA].copy()
        for _k,_v in _pose.items(): _Vp+=Dm[names.index(_k)][:nA]*_v
        _sc=_o3d.t.geometry.RaycastingScene(); _sc.add_triangles(_o3d.core.Tensor(_Vp.astype(np.float32)),_o3d.core.Tensor(G['F'].astype(np.uint32)))
        _hit=np.minimum(_hit,_sc.cast_rays(_o3d.core.Tensor(np.c_[np.tile(_o,(len(dn),1)),dn].astype(np.float32)))['t_hit'].numpy())
    _r=np.maximum(np.minimum(_r,_hit-0.0006),EY[e,3]+0.0003)   # stay under the skin
    # and never cover anything seen from the front: keep the largest radius whose point is hidden (toward +fwd) by skin or eyeball at rest
    _sc=_o3d.t.geometry.RaycastingScene(); _sc.add_triangles(_o3d.core.Tensor(Vm[:nA].astype(np.float32)),_o3d.core.Tensor(G['F'].astype(np.uint32)))
    _sc.add_triangles(_o3d.core.Tensor(eyeV[e*nE:(e+1)*nE].astype(np.float32)),_o3d.core.Tensor(_sp.faces.astype(np.uint32)))
    _rb=np.full(len(dn),EY[e,3]+0.0010)
    for _f in np.linspace(0,1,13)[1:]:
        _rc=EY[e,3]+0.0010+(_r-EY[e,3]-0.0010)*_f; _P=dn*_rc[:,None]+_o
        _hid=np.isfinite(_sc.cast_rays(_o3d.core.Tensor(np.c_[_P,np.tile(_fwd,(len(dn),1))].astype(np.float32)))['t_hit'].numpy())
        _rb=np.where(_hid&(_rb>=_rc-(_r-EY[e,3]-0.0010)/12-1e-9),_rc,_rb)
    _r=np.minimum(_r,_rb)
    _LV.append(dn*_r[:,None]+_o)
    _pk=np.clip((_sn-0.80)/0.12,0,1)[:,None]   # sclera tone, pink only right at the inner corner (caruncle)
    _LC.append((np.array([0.50,0.45,0.43])[None]*(1-_pk)+np.array([0.58,0.36,0.34])[None]*_pk)*(0.60+0.40*np.clip(dn@_fwd+0.1,0,1))[:,None])
linV=np.concatenate(_LV); linF=np.concatenate(_LF)
F=np.r_[G['F'],M['F'],eyeF+len(Vm),linF+len(Vm)+len(eyeV)]
COL=np.r_[COL[:len(COL)-len(G['eyeV'])],np.zeros((len(eyeV),3)),np.concatenate(_LC)]
_X=np.load(O+'face_final.npz')['X']; _C=np.load(O+'paint_cams.npy',allow_pickle=True).item()
_R,_t=_C[11]; _pc=_X@_R.T+_t; _uv=_pc[:,:2]/_pc[:,2:]*2658.08+[1500,2000]
_im=cv2.imread('/tmp/claude-0/cohen/orig/o11.jpg')[...,::-1].astype(float)/255
_cols=[]
for ic,ring in ((468,range(469,473)),(473,range(474,478))):
    c=_uv[ic]; r=np.mean([np.linalg.norm(_uv[j]-c) for j in ring])
    yy,xx=np.mgrid[int(c[1]-r):int(c[1]+r)+1,int(c[0]-r):int(c[0]+r)+1]; d=np.hypot(xx-c[0],yy-c[1]); m=(d>r*0.45)&(d<r*0.85)
    _cols.append(np.median(_im[yy[m],xx[m]],0))
IRIS_MEAS=np.mean(_cols,0); IRIS=np.array([0.16,0.29,0.47])   # blue-grey, as in his photos (measured ring is shadowed by lashes)
ECOL=[]
for e in range(2):
    ctr,Re,ic_,ri=EY[e,:3],EY[e,3],EY[e,4:7],EY[e,7]
    P=eyeV[e*nE:(e+1)*nE]; g=(ic_-ctr)/np.linalg.norm(ic_-ctr); ca=((P-ctr)/Re)@g; rr=np.sqrt(np.clip(1-ca*ca,0,1))*Re
    upc=((P-ctr)/Re)@G['ya']; sclera=np.array([0.54,0.50,0.48])*(0.80+0.12*np.clip(ca,0,1)-0.22*np.clip(upc,0,1))[:,None]
    iris=IRIS[None]*(1.15-0.45*np.clip(rr/ri,0,1)**2)[:,None]
    _u=np.cross(g,G['ya']); _u/=np.linalg.norm(_u); _v=np.cross(g,_u); _d=(P-ctr)/Re
    _th=np.arctan2(_d@_v,_d@_u); _rn=np.clip(rr/ri,0,1)
    _fib=0.5+0.5*np.sin(_th*37+5*np.sin(_th*7+e)+_rn*6)   # radial iris fibres
    iris=iris*(0.80+0.32*_fib)[:,None]*(1-0.25*np.clip((_rn-0.55)/0.35,0,1))[:,None]   # darker outer iris
    iris=iris+np.array([0.10,0.08,0.02])[None]*np.exp(-((_rn-0.55)/0.07)**2)[:,None]*0.6   # faint warm collarette ring
    col=np.where(((ca>0)&(rr<ri))[:,None],iris,sclera)
    col=np.where(((ca>0)&(rr<ri*0.46))[:,None],np.array([0.04,0.04,0.05]),col)
    limb=(ca>0)&(rr>=ri*0.88)&(rr<ri*1.06); col[limb]*=0.55
    nas=(EY[1-e,:3]-ctr); nas-=nas@g*g; nas/=np.linalg.norm(nas); sn=((P-ctr)/Re)@nas
    car=0.7*np.clip((sn-0.72)/0.20,0,1)*(ca<0.75); col=col*(1-car[:,None])+np.array([0.50,0.32,0.30])[None]*car[:,None]   # pink inner corner (caruncle), hides the socket gap
    col*= (1-0.55*np.clip((upc+0.15)/0.40,0,1))[:,None]   # upper lid and lash shadow
    ECOL.append(col)
COL[len(COL)-len(linV)-len(eyeV):len(COL)-len(linV)]=np.concatenate(ECOL)
# ---- tighten under the jaw (Edgar 00:03Z "turkey neck"): lift the soft hammock under the jaw up to a crisp jawline, smooth the seam paint ----
import scipy.sparse as _ssp
JAW_LIFT=float(__import__('os').environ.get('JAW_LIFT','1'))
def _tighten():
    V=Vm[:nA]; ch=V[nS+152]; y=(V-ch)@G['ya']; x=(V-ch)@G['xa']; z=(V-ch)@G['fwd']
    yt=0.003+0.026*np.clip(np.abs(x)/0.047,0,1.3)**2+0.10*np.clip(-z-0.0,0,None)*np.clip(np.abs(x)/0.04,0,1)
    wz=np.clip((z+0.046)/0.012,0,1)          # fade out toward the throat
    wy=np.clip((y+0.022)/0.012,0,1)          # only near chin level, never the neck below
    L=np.clip(yt-y,0,0.009)*wz*wy*JAW_LIFT
    Ff=G['F']; Ff=Ff[(Ff<nA).all(1)]; A=_ssp.coo_matrix((np.ones(len(Ff)*6),(np.r_[Ff[:,0],Ff[:,1],Ff[:,2],Ff[:,1],Ff[:,2],Ff[:,0]],np.r_[Ff[:,1],Ff[:,2],Ff[:,0],Ff[:,0],Ff[:,1],Ff[:,2]])),shape=(nA,nA)).tocsr()
    A.data[:]=1; deg=np.asarray(A.sum(1)).ravel()+1e-9
    for _ in range(25): L=0.5*L+0.5*(A@L)/deg
    band=((L>0.0003)|((np.abs(y+0.004)<0.012)&(z<0.005)&(z>-0.05)&(np.abs(x)<0.06))).astype(float)
    for _ in range(4): band=np.maximum(band,(A@band)/deg)
    return L,A,deg,band
_L,_A,_deg,_band=_tighten()
Vm[:nA]+=_L[:,None]*G['ya'][None]
_c=COL[:nA].copy()
for _ in range(12): _c=np.where(_band[:,None]>0,(_A@_c)/_deg[:,None],_c)
COL[:nA]=_c*_band[:,None]+COL[:nA]*(1-_band[:,None])
# lower-lip vermilion colour is right in the paint; give the upper lip the same tone, and pout it slightly
_LOUT=[61,146,91,181,84,17,314,405,321,375,291]; _LINN=[308,324,318,402,317,14,87,178,88,95,78]
_inL=_Path(np.r_[_cn['UV'][_LOUT],_cn['UV'][_LINN]]).contains_points(_UV)
_lipc=np.median(COL[_fi[_inL]],0); print('lip colour',_lipc) if __name__=='__main__' else None
UPLIP_EVF=0.0014; UPLIP_EVD=0.0010
UPLIP_POUT=float(__import__('os').environ.get('UPLIP_POUT','0.0007'))
COL[:len(Vm)]=COL[:len(Vm)]*(1-0.75*UPLIP_W2[:,None])+0.75*UPLIP_W2[:,None]*_lipc[None]
Vm[:nA]+=(UPLIP_W2[:nA,None]*(G['fwd']*UPLIP_POUT+G['ya']*0.00015)[None])
# smooth the paint along the upper-lip border (removes dark specks left from the old thin lip line)
_lb=(UPLIP_W2[:nA]>0).astype(float)
for _ in range(3): _lb=np.maximum(_lb,(_A@_lb)/_deg)
_c=COL[:nA].copy()
for _ in range(6): _c=np.where(_lb[:,None]>0,(_A@_c)/_deg[:,None],_c)
COL[:nA]=_c
_fz=np.arange(nS,nS+int(G['nface']))
_near=[_fz[np.linalg.norm(Vm[_fz]-EY[e,:3],axis=1)<EY[e,3]+0.008] for e in range(2)]
def _rotm(axis,deg):
    a=np.radians(deg); axis=axis/np.linalg.norm(axis); K=np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]])
    return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
_xa,_ya,_fw=G['xa'],G['ya'],G['fwd']
HEAD_PIV=(Vm[nS+234]+Vm[nS+454])/2-_ya*0.045-_fw*0.015
# cheek raise for a real (Duchenne) smile: the cheek pads lift up and forward under the eyes
def _cheek():
    D=np.zeros_like(Vm); V=Vm[:nA]
    for a,b in ((50,280),):
        for ci in (a,b):
            c=Vm[nS+ci]; r=np.linalg.norm(V-c,axis=1); g=np.exp(-(r/0.019)**2)
            ey=min(EY[:,1]); g*=np.clip((ey-0.004-V[:,1])/0.006,0,1)**0.5 if False else 1.0
            D[:nA]+=g[:,None]*(G["ya"]*0.0045+G["fwd"]*0.0018)[None]
    return D
_DCHEEK=_cheek()
# smile colour cues (flat render shows little shape): warm cheek apples, nasolabial fold and lower-lid crease shadows
def _smile_maps():
    V=Vm[:nA]; ap=np.zeros(nA); fold=np.zeros(nA); lid=np.zeros(nA)
    for ci in (50,280): ap+=np.exp(-(np.linalg.norm(V-Vm[nS+ci],axis=1)/0.017)**2)
    for a,b,side in ((129,61,-1),(358,291,1)):
        A=Vm[nS+a]+G['xa']*side*0.004; B=Vm[nS+b]+G['xa']*side*0.006-G['ya']*0.002
        u=np.clip(((V-A)@(B-A))/((B-A)@(B-A)),0,1); d=np.linalg.norm(V-(A+u[:,None]*(B-A)),axis=1)
        fold=np.maximum(fold,np.exp(-(d/0.0022)**2)*np.clip(u*4,0,1)*np.clip((1.05-u)*6,0,1))
    for ci in (145,374):
        c=Vm[nS+ci]-G['ya']*0.0045; d=V-c; d=np.sqrt((d@G['xa']/2.2)**2+(d@G['ya'])**2+(d@G['fwd'])**2)
        lid=np.maximum(lid,np.exp(-(d/0.0018)**2))
    return ap,fold,lid
_AP,_FOLD,_LID=_smile_maps()
def smile_col(sm):
    if sm<=0.01: return COL
    c=COL.copy(); k=float(np.clip(sm,0,1))
    c[:nA]*=(1-0.20*k*_FOLD-0.10*k*_LID)[:,None]
    c[:nA]=c[:nA]*(1+0.05*k*_AP)[:,None]+np.array([0.035,-0.005,-0.005])[None]*(k*_AP)[:,None]
    return c
def posed(w,gaze=(0.0,0.0),head=(0.0,0.0,0.0)):
    V=Vm.copy()
    if w.get('cheekSquint',0): V=V+_DCHEEK*w['cheekSquint']
    for k,v in w.items():
        if v and k in names: V=V+Dm[names.index(k)]*v*GAIN.get(k,1.0)
    # the rest seal only applies to a closed mouth: as the jaw opens, the lips return to where the photos put them (upper lip back up off the teeth)
    _o=min(1.0,2.5*w.get('jawOpen',0.0)+1.5*max(w.get('mouthUpperUpLeft',0.0),w.get('mouthUpperUpRight',0.0)))
    if _o>0: V[lp]-=_sealD*_o
    # talking: the upper lip everts (rolls out and down) instead of tucking in over the teeth (Edgar 01:12Z)
    _ev=min(1.0,1.6*w.get('jawOpen',0.0)+0.6*(w.get('mouthSmileLeft',0.0)+w.get('mouthSmileRight',0.0))/2+0.8*max(w.get('mouthUpperUpLeft',0.0),w.get('mouthUpperUpRight',0.0)))
    if _ev>0: V[:len(UPLIP_IN)]+=(UPLIP_IN[:,None]*_ev)*(G['fwd']*UPLIP_EVF-G['ya']*UPLIP_EVD)[None]
    # closed lids never sink into the eyeball
    for e in range(2):
        ids=_near[e]; d=V[ids]-EY[e,:3]; r=np.linalg.norm(d,axis=1); lim=EY[e,3]+0.0007
        m=r<lim; V[ids[m]]=EY[e,:3]+d[m]/r[m,None]*lim
    E=eyeV.copy()
    if gaze[0] or gaze[1]:
        Rg=_rotm(_ya,gaze[0])@_rotm(_xa,-gaze[1])
        for e in range(2): sl=slice(e*nE,(e+1)*nE); E[sl]=(E[sl]-EY[e,:3])@Rg.T+EY[e,:3]
    A=np.r_[V,E,linV]
    if any(head):
        Rh=_rotm(_ya,head[0])@_rotm(_xa,head[1])@_rotm(_fw,head[2]); A=(A-HEAD_PIV)@Rh.T+HEAD_PIV
    return A
# ---- material maps for the detail shader (skin7.py via hr.render mat=MAT) ----
def _mat():
    A0=posed({}); n=len(A0); z=np.zeros(n)
    skin=z.copy(); fp=np.arange(nS,nS+int(G['nface'])); skin[fp]=1.0
    ch=Vm[nS+152]; below=(Vm[:nA]-ch)@G['ya']<0.0; skin[:nA][below]=np.maximum(skin[:nA][below],1.0)
    lip=z.copy(); lip[_fi[_inL]]=1.0; lip[:len(UPLIP_W2)]=np.maximum(lip[:len(UPLIP_W2)],UPLIP_W2)
    skin=np.clip(skin-lip,0,1)
    g=lambda c,r: np.exp(-(np.linalg.norm(A0-c,axis=1)/r)**2)
    freck=np.clip(g(Vm[nS+6],0.016)+g(Vm[nS+1],0.012)+0.8*g(Vm[nS+50]+G['ya']*0.008,0.016)+0.8*g(Vm[nS+280]+G['ya']*0.008,0.016),0,1)
    rosy=np.clip(g(Vm[nS+50],0.02)+g(Vm[nS+280],0.02)+0.7*g(Vm[nS+1],0.009),0,1)
    eye=z.copy(); e0=len(Vm); eye[e0:e0+len(eyeV)]=1.0
    return {'rest':A0,'skin':skin,'lip':lip,'freck':freck,'rosy':rosy,'eye':eye,'ax':(G['xa'],G['ya'],G['fwd'])}
MAT=_mat()
