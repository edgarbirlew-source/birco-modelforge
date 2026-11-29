# Posed v7 head: weights dict -> vertices; scene assembly shared by tests and the video retarget.
import sys,numpy as np; sys.path.insert(0,'/tmp/claude-0/cohen/src')
O='/tmp/claude-0/cohen/v8/'
G=np.load(O+'head_geo_c.npz',allow_pickle=True); M=np.load(O+'mouth7.npz')
names=list(M['names']); Dm=M['D']; Vm=M['V']; nA=int(M['nA'])
# seal the closed mouth at rest: each inner-lip point meets its partner on the other lip (no slit to see teeth through)
from scipy.spatial import cKDTree
nS=int(G['nS']); lp=np.array(G['loops'][3],int)+nS; Vm=Vm.copy()
_d,_i=cKDTree(Vm[lp]).query(Vm[lp],k=2); _m=(Vm[lp]+Vm[lp[_i[:,1]]])/2; _sealD=_m-Vm[lp]; Vm[lp]=_m
# thinner lower face (Edgar 05:02Z "his face needs to be thinner", marked cheek-to-chin): narrow toward the midline from
# eye level down to the jaw, in front of the ears; ears, skull and neck stay
FACE_THIN=float(__import__('os').environ.get('FACE_THIN','0.06'))
if FACE_THIN>0:
    _c0=(Vm[nS+234]+Vm[nS+454])/2; _xx=(Vm-_c0)@G['xa']; _yy=(Vm-_c0)@G['ya']; _zz=(Vm-_c0)@G['fwd']
    _ye=((Vm[nS+33]+Vm[nS+263])/2-_c0)@G['ya']; _ych=(Vm[nS+152]-_c0)@G['ya']
    _wt=np.clip((_ye-_yy)/0.03,0,1)*np.clip((_yy-(_ych-0.012))/0.012,0,1)*np.clip((_zz+0.035)/0.02,0,1)
    Vm=Vm-(_xx*_wt*FACE_THIN)[:,None]*G['xa'][None]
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
# Edgar 02:22Z: crisp upper-lip definition. The red now stops at a sharp vermilion border shaped as a Cupid's bow
# (two peaks over landmarks 37/267, a dip at 0), instead of fading out linearly.
LIP_BOW=float(__import__('os').environ.get('LIP_BOW','0.0028')); LIP_DIP=float(__import__('os').environ.get('LIP_DIP','0.0026'))
_gx=lambda u0,s: np.exp(-((_UV[:,0]-u0)/s)**2)
_ext=UPLIP_X*0.55+LIP_BOW*(_gx(0.4718,0.018)+_gx(0.5282,0.018))-LIP_DIP*_gx(0.5,0.008)
_ext=_ext*np.clip(_cw*1.6,0,1)
_out=~_inU&(_UV[:,1]<0.70)
_wx=np.where(_out,np.clip((_ext-_segd)/0.0025+0.5,0,1),0.0)
# signed distance to the border (+ = skin side): drives the darker red line and the pale "white roll" ridge just above it
_sb=np.where(_out,_segd-_ext,-0.004)
LIP_ROLL=np.zeros(len(Vm)); LIP_ROLL[_fi]=np.where(_out,np.exp(-((_sb-0.0050)/0.0040)**2),0)*np.clip(_cw*1.4,0,1)
LIP_LINE=np.zeros(len(Vm)); LIP_LINE[_fi]=np.exp(-((_sb+0.0030)/0.0032)**2)*np.clip(_cw*1.4,0,1)*(_out|_inU)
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
_lat=np.abs((Vm[_pi]-_lc)@G['xa']); _dp=np.clip(_dp-0.55*np.clip((_lat-0.010)/0.015,0,1),0,1)   # Edgar 16:53Z: cheek lining at the sides is pink, not a black hole
COL[_pi]=np.array([0.36,0.15,0.15])[None]*(1-_dp[:,None])**2.2+np.array([0.07,0.02,0.02])[None]*(1-(1-_dp[:,None])**1.4)
# Edgar 19:01Z "constant strip of teeth" when he talks: in his clip no teeth show while he speaks (dark gap), so the upper incisor
# edges sit up behind the upper lip (+1.6 mm) and a little further back (0.6 mm); they show only when the upper lip lifts (smile).
# Upper teeth = teeth/tongue verts the jaw does not move; lower teeth and tongue ride the jaw (jawOpen shape).
_tj=np.linalg.norm(Dm[names.index('jawOpen')],axis=1); TEETH_UP=(tag==2)&(_tj<0.0003)
Vm[TEETH_UP]+=G['ya']*float(__import__('os').environ.get('TEETH_RAISE','0.0008'))-G['fwd']*0.0006
# teeth sit behind the lips' inner surface: with the lips sealed (M/B/P) nothing of the teeth may poke through the seam
TEETH_BACK=float(__import__('os').environ.get('TEETH_BACK','0.0018'))
Vm[tag==2]-=G['fwd']*TEETH_BACK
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
# hair layer (hair7.py): separate shell mesh after the liner; the head under it is painted as scalp
# ears (Edgar 05:02Z "ears are way off"): in his front photo the ears stand out from the head (top at eye level, lobe at the nose base);
# the scan ears lie flat. Flare each ear out from its root, rim most; and keep the hair layer off them (see HAIR below).
EAR_FLARE=float(__import__('os').environ.get('EAR_FLARE','0.004'))
def _ears():
    V=Vm[:nA]; c=(Vm[nS+234]+Vm[nS+454])/2; x=(V-c)@G['xa']; y=(V-c)@G['ya']; z=(V-c)@G['fwd']
    w=np.exp(-(((y+0.016)/0.026)**2+((z+0.022)/0.016)**2))*np.clip((np.abs(x)-0.058)/0.02,0,1)
    w=np.where(w>0.03,w,0.0); return w,np.sign(x)
EAR_W,_ES=_ears()
Vm[:nA]+=(EAR_W*_ES*EAR_FLARE)[:,None]*G['xa'][None]-(EAR_W*0.002)[:,None]*G['fwd'][None]
# free earlobes (Edgar 05:32Z "ear lobes too connected"): a small hollow where the lobe meets the cheek, shaded, and the lobe itself
# eased out from the head so its lower edge shows as a separate edge
def _lobes():
    V=Vm[:nA]; c=(Vm[nS+234]+Vm[nS+454])/2; x=(V-c)@G['xa']; y=(V-c)@G['ya']; z=(V-c)@G['fwd']
    side=np.clip((np.abs(x)-0.045)/0.01,0,1)
    notch=np.exp(-(((y+0.040)/0.006)**2+((z+0.010)/0.007)**2))*side*(EAR_W<0.2)
    lobe=EAR_W*np.clip((-0.026-y)/0.01,0,1)
    return notch,lobe,np.sign(x)
_NOTCH,_LOBE,_SX=_lobes()
Vm[:nA]+=(-_NOTCH*0.0025+_LOBE*0.0020)[:,None]*(_SX[:,None]*G['xa'][None])
# ears as their own part (Edgar 18:21Z): real cartilage relief instead of a flat flap. In ear coordinates (ellipse around each ear,
# u=0 centre, 1 at the rim): helix rim rolls out, scapha groove inside it, antihelix ridge, deep concha bowl in front of/below the
# centre, tragus bump at the front edge. Displacement is lateral (out of the head side); concha and grooves get contact shadow.
# Ears are never moved by any expression or jaw shape (checked: 0 mm on every morph) - EAR_LOCK below zeroes them for good.
NEW_EAR=not __import__('os').environ.get('OLD_EAR')   # ear7.py: ears as their own shells (the scan ear is smoothed away under them)
EAR_RELIEF=float(__import__('os').environ.get('EAR_RELIEF','0.0' if NEW_EAR else '1.0'))
def _ear_relief():
    V=Vm[:nA]; c=(Vm[nS+234]+Vm[nS+454])/2; y=(V-c)@G['ya']; z=(V-c)@G['fwd']
    u=np.sqrt(((y+0.016)/0.026)**2+((z+0.022)/0.016)**2)
    m=np.clip((EAR_W-0.12)/0.25,0,1)
    g=lambda c_,s_: np.exp(-((u-c_)/s_)**2)
    helix=0.0016*g(0.92,0.10); scapha=-0.0010*g(0.74,0.07); anti=0.0010*g(0.56,0.08)
    cb=np.exp(-(((y+0.020)/0.008)**2+((z+0.016)/0.006)**2))     # concha bowl: in front of and below the ear centre
    trag=0.0014*np.exp(-(((y+0.024)/0.004)**2+((z+0.005)/0.0035)**2))
    d=(helix+scapha+anti-0.0030*cb+trag)*m
    ao=np.clip(0.30*cb+0.18*g(0.74,0.06)*m+0.10*g(0.98,0.05),0,0.4)*m
    return d,ao
_ERD,_EAO=_ear_relief()
Vm[:nA]+=(_ERD*EAR_RELIEF*_ES)[:,None]*G['xa'][None]
COL[:nA]*=(1-_EAO*EAR_RELIEF)[:,None]
EAR_LOCK=np.clip(EAR_W/0.15,0,1)
HAIR=None; EARM=None
# Edgar 17:49Z: the base head must be BALD. The scan/photo head carried the hair volume in its shape (164 mm wide, 202 mm long
# above the ears vs ~150/187 for a bald head his age), and a hair layer on top of that baked-in hair would never line up.
# Shrink everything under the old hair mask inward to a skull (~7 mm sides/back, ~10 mm crown), tapered to zero over the
# 18 mm next to the hairline, smoothed as a field; repaint it as scalp skin. Hair comes back later as its own model.
BALD=not __import__('os').environ.get('NO_BALD')
if BALD and __import__('os').path.exists(O+'hair7.npz'):
    VPRE=Vm[:nA].copy(); COLPRE=COL[:nA].copy()   # the photo-fitted surface (hair volume included) and its photo paint, for the hair layer
    import scipy.sparse as _sp2
    from scipy.sparse.csgraph import dijkstra as _dij
    _hz7=np.load(O+'hair7.npz'); _H=_hz7['H'].astype(bool)[:nA]
    _V=Vm[:nA]; _c=(Vm[nS+234]+Vm[nS+454])/2; _x=(_V-_c)@G['xa']; _y=(_V-_c)@G['ya']; _z=(_V-_c)@G['fwd']
    _Ft=G['F'][(G['F']<nA).all(1)]; _Ia=np.r_[_Ft[:,0],_Ft[:,1],_Ft[:,2]]; _Ib=np.r_[_Ft[:,1],_Ft[:,2],_Ft[:,0]]
    _el=np.linalg.norm(_V[_Ia]-_V[_Ib],axis=1)+1e-7
    _G=_sp2.csr_matrix((np.r_[_el,_el],(np.r_[_Ia,_Ib],np.r_[_Ib,_Ia])),shape=(nA,nA))
    _Ad=_G.copy(); _Ad.data[:]=1; _dg=np.maximum(np.asarray(_Ad.sum(1)).ravel(),1.0)
    _bnd=np.where(~_H)[0]; _bnd=_bnd[np.asarray((_Ad[_bnd]@_H.astype(float))).ravel()>0]   # skin verts touching the hair
    _dh=np.full(nA,0.0); _dd=_dij(_G,indices=_bnd,min_only=True,limit=0.05); _dh[_H]=np.minimum(_dd[_H],0.05)
    BALD_SIDE=float(__import__('os').environ.get('BALD_SIDE','0.0070')); BALD_TOP=float(__import__('os').environ.get('BALD_TOP','0.0130'))
    _top=np.clip((_y-0.05)/0.05,0,1)
    _tl=0.018+0.017*np.clip(_z/0.05,0,1)               # 18 mm taper at the sides/back, up to 35 mm over the forehead
    _t=(BALD_SIDE+(BALD_TOP-BALD_SIDE)*_top)*np.clip(_dh/_tl,0,1)**1.3*_H
    _t*=np.clip(1-EAR_W[:nA]/0.3,0,1)          # ears are not hair
    for _ in range(25): _t=np.where(_H,(_Ad@_t+_t)/(_dg+1),0.0)
    # the scan skull carries the hair's lumps, strand ridges and a fold along the old hair edge: Taubin-smooth the scalp surface
    # itself (no shrink), fully inside the scalp, fading out over ~1.5 cm toward the face, ears and neck
    _fp0=np.zeros(nA,bool); _fp0[nS:nS+int(G['nface'])]=True
    _ybr0=float(((Vm[nS+105]+Vm[nS+334])/2-_c)@G['ya'])
    _gw=np.where(_fp0,np.clip((_y-(_ybr0+0.03))/0.015,0,1),1.0)*np.clip((_y+0.025)/0.015,0,1)*np.clip(1-EAR_W[:nA]/0.05,0,1)
    _gw=np.maximum(_gw,_H*np.clip(_dh/0.01,0,1))*np.clip(1-EAR_W[:nA]/0.05,0,1)
    for _ in range(8): _gw=(_Ad@_gw+_gw)/(_dg+1)
    _P0=Vm[:nA].copy(); _P=_P0.copy(); _has=(np.asarray(_Ad.sum(1)).ravel()>0)[:,None]
    for _ in range(int(__import__('os').environ.get('BALD_SMOOTH','150'))):
        _L=((_Ad@_P)/_dg[:,None]-_P)*_has; _P=_P+0.5*_gw[:,None]*_L
    import trimesh as _tm0
    _n0=_tm0.Trimesh(_P0,_Ft,process=False).vertex_normals
    _sh=((_P0-_P)*_n0).sum(1); _m=_gw>0.7; _shm=float(np.median(_sh[_m])) if _m.any() else 0.0
    _P=_P+_n0*(_shm*_gw)[:,None]          # put back the average shrink so the skull keeps its size (lumps go, size stays)
    Vm[:nA]=_P; _V=Vm[:nA]
    import trimesh as _tm2
    _nrm=_tm2.Trimesh(_V,_Ft,process=False).vertex_normals
    Vm[:nA]-=_t[:,None]*_nrm
    # the side hair over/above the ears is outside the old hair mask: pull the whole skull (not the face) into a bald
    # head envelope, horizontal ellipse half-breadth A (148-150 mm breadth), back B (glabella-occiput ~188 mm), rounding over the crown
    _V=Vm[:nA]; _x=(_V-_c)@G['xa']; _y=(_V-_c)@G['ya']; _z=(_V-_c)@G['fwd']
    BALD_A=float(__import__('os').environ.get('BALD_A','0.0710')); BALD_B=float(__import__('os').environ.get('BALD_B','0.106'))
    _round=np.sqrt(np.clip(1-(np.clip(_y-0.03,0,None)/float(__import__('os').environ.get('BALD_CR','0.096')))**2,0.02,1))
    _rb=np.sqrt(np.clip(1-((_y-0.025)/np.where(_y>0.025,0.095,0.085))**2,0.05,1))   # back rounds over the crown AND tucks in toward the nape (occipital bulge)
    _A=BALD_A*_round; _B=BALD_B*_rb
    _zb=np.minimum(_z,0.0)                                   # front half: only breadth (the face/forehead keeps its depth)
    _r=np.sqrt((_x/_A)**2+(_zb/_B)**2)
    _keep=np.clip((_z-0.005)/0.035,0,1)*(1-np.clip((_y-0.05)/0.03,0,1))   # face front stays (wide ramp: no ridge where the pull starts)
    _low=np.clip((_y+0.035)/0.02,0,1)*(1-np.clip(EAR_W[:nA]/0.3,0,1)*0)   # not the jaw/neck
    _ex=np.clip(1-1/np.maximum(_r,1e-6),0,None)*(1-_keep)*_low   # fraction to pull in toward the axis
    for _ in range(80): _ex=(_Ad@_ex+_ex)/(_dg+1)
    _dirx=-_x[:,None]*G['xa'][None]-_zb[:,None]*G['fwd'][None]
    Vm[:nA]+=_ex[:,None]*_dirx
    # Edgar 18:59Z: still too fat / poofed up, reads as a cap: lower the crown (vertical squash of the vault above the brow line,
    # face front kept) so the skull sits closer over the face
    BALD_VS=float(__import__('os').environ.get('BALD_VS','0.91'))
    _V=Vm[:nA]; _y=(_V-_c)@G['ya']; _z=(_V-_c)@G['fwd']; _y0=0.035
    _vw=np.clip((_y-_y0)/0.03,0,1)*(1-_keep*np.clip((0.07-_y)/0.03,0,1))
    for _ in range(30): _vw=(_Ad@_vw+_vw)/(_dg+1)
    _dy=np.where(_y>_y0,(_y-_y0)*(1-BALD_VS),0.0)*_vw
    for _ in range(20): _dy=(_Ad@_dy+_dy)/(_dg+1)
    Vm[:nA]-=_dy[:,None]*G['ya'][None]
    # final clean-up over the skull only (ears/face excluded): removes the small dents the envelope pull leaves, size kept
    _P0=Vm[:nA].copy(); _P=_P0.copy(); _g2=_gw*np.clip(1-_keep,0,1)
    for _ in range(int(__import__('os').environ.get('BALD_SMOOTH2','40'))):
        _L=((_Ad@_P)/_dg[:,None]-_P)*_has; _P=_P+0.5*_g2[:,None]*_L
    _n0=_tm0.Trimesh(_P0,_Ft,process=False).vertex_normals; _sh=((_P0-_P)*_n0).sum(1); _m=_g2>0.7
    _P=_P+_n0*((float(np.median(_sh[_m])) if _m.any() else 0.0)*_g2)[:,None]; Vm[:nA]=_P
    # scalp skin: his forehead tone, a touch cooler/paler on the crown; blends into the old paint over the hairline taper
    _fsel=np.arange(nS,nS+int(G['nface'])); _fsel=_fsel[(~_H[_fsel])&(np.linalg.norm(Vm[_fsel]-(Vm[nS+151]+Vm[nS+9])/2,axis=1)<0.02)]
    _skn=np.nanmedian(COL[_fsel],0)
    _scalp=_skn[None]*(1-0.06*_top[:,None])*np.array([0.98,0.97,0.99])[None]
    _wb=np.clip(_dh/0.006,0,1)*_H
    for _ in range(4): _wb=(_Ad@_wb+_wb)/(_dg+1)
    COL[:nA]=COL[:nA]*(1-_wb[:,None])+_scalp*_wb[:,None]
    # photo hair paint also sits outside the old hair mask (temples, above/behind the ears, nape, the fringe painted on the upper
    # forehead): everything of the head that is not face, ear or neck becomes scalp skin, with a soft edge
    _V=Vm[:nA]; _y=(_V-_c)@G['ya']; _z=(_V-_c)@G['fwd']; _x=(_V-_c)@G['xa']
    _fp=np.zeros(nA,bool); _fp[nS:nS+int(G['nface'])]=True
    _ybrow=float(((Vm[nS+105]+Vm[nS+334])/2-_c)@G['ya'])
    _up=np.clip((_y-(_ybrow+float(__import__('os').environ.get('BALD_FH','0.010'))))/0.008,0,1)   # whole forehead above the brows: the fringe paint (shadow, a light parting strip) goes
    _tmp=np.clip((np.abs(_x)-0.049)/0.008,0,1)*np.clip((_y-(_ybrow-0.028))/0.010,0,1)   # temples beside the eyes/brows
    _tmp=np.maximum(_tmp,np.clip((np.abs(_x)-0.054)/0.006,0,1)*np.clip((_y+0.028)/0.010,0,1)*np.clip((0.03-_z)/0.01,0,1))   # sideburns in front of the ears
    _sc=np.where(_fp,np.maximum(_up,_tmp),1.0)*np.clip((_y+0.040)/0.012,0,1)*np.clip(1-EAR_W[:nA]/0.35,0,1)
    _sc=np.maximum(_sc,_wb)
    for _ in range(6): _sc=(_Ad@_sc+_sc)/(_dg+1)
    _sc=np.clip(_sc*1.15,0,1)
    # scalp colour = his own skin diffused in from the edges (forehead, temples, behind the ears, nape), so it matches everywhere
    # instead of one flat tone with seams; then evened toward the forehead tone and a touch darker on the crown
    _fh=np.nanmedian(COL[:nA][(np.linalg.norm(Vm[:nA]-Vm[nS+6],axis=1)<0.006)|(np.linalg.norm(Vm[:nA]-Vm[nS+117],axis=1)<0.006)|(np.linalg.norm(Vm[:nA]-Vm[nS+346],axis=1)<0.006)],0)   # clean skin (nose bridge, under the eyes): the photo forehead sat under the fringe
    _fix=(_sc<0.03)&np.isfinite(COL[:nA]).all(1); _Cd=np.where(_fix[:,None],COL[:nA],_fh[None])
    for _ in range(400): _Cd=np.where(_fix[:,None],_Cd,(_Ad@_Cd)/_dg[:,None])
    _mw=np.where(_fp,0.2,0.6)[:,None]; _sk2=(_mw*_Cd+(1-_mw)*_fh[None])*1.04*(1-0.05*_top[:,None])   # forehead: mostly clean skin (diffusion would pull the brow colour up)
    COL[:nA]=COL[:nA]*(1-_sc[:,None])+_sk2*_sc[:,None]
    BALD_SKIN=_sc
    BALD_INFO=dict(t_max=float(_t.max()),n=int(_H.sum()))
# ---- HAIR LAYER (Edgar 18:21Z): hair is its own mesh on the bald skull, never baked into it. It is a child of the head: each
# hair vertex hangs off one skull vertex (idx) by its own offset, so it follows the skin under it (brows, forehead), turns with
# the head, and lags behind with a spring (render7 hair_lag). Styles and colours swap without touching the head.
#   HAIR_STYLE: none | photo (his hair from the photos) | short (half the volume) | buzz (~2 mm)
#   HAIR_MELANIN 0..1 (eumelanin: blond -> black), HAIR_PHEO 0..1 (red), HAIR_ROUGH 0..1 (matte -> glossy sheen); photo colour if unset
HAIR_STYLES={'photo':dict(thick=1.0,keep_fringe=True),'short':dict(thick=0.55,keep_fringe=False),'buzz':dict(thick=0.22,keep_fringe=False)}
def hair_rgb(mel,pheo):
    """simple melanin model: albedo from eumelanin (brown-black) and pheomelanin (red-yellow) amounts, linear rgb"""
    eu=np.array([0.42,0.30,0.20])*(1-mel)**2.2+np.array([0.035,0.028,0.022])*(1-(1-mel)**2.2)
    return np.clip(eu*(1-0.6*pheo)+pheo*np.array([0.50,0.22,0.08])*(1-0.7*mel),0,1)
HAIR_STYLE=__import__('os').environ.get('HAIR_STYLE','none')
if BALD and HAIR_STYLE in HAIR_STYLES and __import__('os').path.exists(O+'hair7.npz'):
    _st=HAIR_STYLES[HAIR_STYLE]
    _h0=len(Vm)+len(eyeV)+len(linV)
    if __import__('os').path.exists(O+'hairmask8.npz') and not __import__('os').environ.get('HAIR7'):
        # v8 (Edgar 19:01Z): ONE hair mesh grown from the bald skull over exactly where his hair grows in the photos
        # (hairmask8.py: hair/skin vote over 13 photos), wrapping round the ears and down the nape; thickness = the volume the
        # photo surface had over the skull there (min 3 mm), feathered to nothing at the hairline. No second shell.
        _fr=np.load(O+'hairmask8.npz')['frac']; _fr=np.where(np.isnan(_fr),0.0,_fr)
        _hc8=(Vm[nS+234]+Vm[nS+454])/2; _y8=(Vm[:nA]-_hc8)@G['ya']
        for _ in range(6): _fr=(_Ad@_fr+_fr)/(_dg+1)
        _fr=np.maximum(_fr,np.clip((_y8-0.05)/0.02,0,1))                 # crown is all hair (speckles in the vote)
        _fp8=np.zeros(nA,bool); _fp8[nS:nS+int(G['nface'])]=True
        _ybr8=float(((Vm[nS+105]+Vm[nS+334])/2-_hc8)@G['ya'])
        # hair also grows (and hangs) over the temples, above the ears and on the sideburns, where the vote sees the overhang
        # badly from the front photos: all non-face scalp above ear-top level, plus the sideburn strip in front of each ear
        _z8=(Vm[:nA]-_hc8)@G['fwd']
        _zeye=float(((Vm[nS+33]+Vm[nS+263])/2-_hc8)@G['fwd'])
        _side8=np.clip((_zeye-0.028-_z8)/0.008,0,1)                       # behind the outer eye corners: temple/side of head
        _noear=1-np.clip((EAR_W[:nA]-0.55)/0.2,0,1)     # only the ear core (the new ear shells trim the rest later)
        _fr=np.maximum(_fr,_side8*np.clip((_y8-0.000)/0.01,0,1)*_noear)
        _fr=np.maximum(_fr,_side8*np.clip((_y8+0.025)/0.01,0,1)*np.clip((_z8+0.004)/0.006,0,1)*_noear)
        # his fringe hangs over the forehead to just above the brows (every front frame of his video): hair there too
        _FRB=float(__import__('os').environ.get('FRINGE_BROW','0.007'))
        _fr=np.maximum(_fr,(_fp8&(_y8>_ybr8+_FRB)&(np.abs((Vm[:nA]-_hc8)@G['xa'])<0.062)).astype(float))
        _m8=(_fr>0.45)&~(_fp8&(_y8<_ybr8+_FRB))&(_y8>-0.075)            # never on the brows/face below them
        _Fh8=G['F'][(G['F']<nA).all(1)]; _Fk=_Fh8[_m8[_Fh8].all(1)]
        _idx=np.unique(_Fk); _rm=-np.ones(nA,int); _rm[_idx]=np.arange(len(_idx))
        _edge=np.where(~_m8)[0]; _edge=_edge[np.asarray(_Ad[_edge]@_m8.astype(float)).ravel()>0]
        _de8=_dij(_G,indices=_edge,min_only=True,limit=0.08)[_idx]; _de8=np.minimum(_de8,0.08)
        _nb=__import__('trimesh').Trimesh(Vm[:nA],_Fh8,process=False).vertex_normals
        _vol=np.clip(((VPRE[_idx]-Vm[_idx])*_nb[_idx]).sum(1),0.003,0.02)
        _t8=_vol*np.clip(_de8/0.008,0,1)**0.7
        _c8=COLPRE[_idx]; _mh=np.nanmedian(_c8[_de8>0.01],0); _c8=np.where(np.isfinite(_c8).all(1)[:,None],_c8,_mh[None])
        # his hair is light blond in the video and stills; the scan paint under it is shadowed brown: keep its light/dark pattern, blond hue
        _B8=np.array([float(x) for x in __import__('os').environ.get('HAIR_RGB','0.70,0.60,0.46').split(',')])
        _lr=np.clip(_c8.mean(1)/max(float(_mh.mean()),1e-3),0.7,1.25)
        _c8=0.55*_B8[None]*_lr[:,None]**1.4+0.45*_c8
        HAIR={'idx':_idx,'V':Vm[_idx]+_nb[_idx]*_t8[:,None],'F':_rm[_Fk],'col':_c8,'tip':np.clip(_de8/0.03,0,1),'dring':_de8/0.0015}
        # fringe: cut the front edge into strand tips of uneven length (forehead shows between them), like his fringe
        _q8=Vm[_idx]-_hc8; _hx8=_q8@G['xa']; _front8=np.clip(((_q8@G['fwd'])-0.02)/0.02,0,1)*np.clip((_y8[_idx]-_ybr8+0.01)/0.02,0,1)
        _ph8=np.sin(2*np.pi*_hx8/0.011+1.3*np.sin(2*np.pi*_hx8/0.029)+0.7*np.sin(2*np.pi*_hx8/0.016+1.1))
        _tipL8=0.0015+0.0100*np.clip(0.5-0.5*_ph8,0,1)**1.3
        _gap8=(_de8<_tipL8)&(_front8>0.5); HAIR['F']=HAIR['F'][~_gap8[HAIR['F']].all(1)]
        print('hair8 mask verts',len(_idx),'faces',len(HAIR['F']))
    else:
        HAIR=dict(np.load(O+'hair7.npz'))
        HAIR['tip']=HAIR['tip']*np.clip(HAIR['dring']/10,0,1)
    _off=HAIR['V']-Vm[HAIR['idx']]                    # the hair volume that came off the skull (0 at the hairline, 7-13 mm above)
    _n=__import__('trimesh').Trimesh(Vm[:nA],G['F'][(G['F']<nA).all(1)],process=False).vertex_normals[HAIR['idx']]
    _d=np.maximum((_off*_n).sum(1),0.0015)            # never inside the skull: at least 1.5 mm proud
    _hy=(Vm[HAIR['idx']]-(Vm[nS+234]+Vm[nS+454])/2)@G['ya']
    _cap=float(__import__('os').environ.get('HAIR_CAPS','0.008'))+(float(__import__('os').environ.get('HAIR_CAPT','0.012'))-float(__import__('os').environ.get('HAIR_CAPS','0.008')))*np.clip((_hy-0.04)/0.05,0,1)
    _d=np.minimum(_d,_cap)                            # real hair thickness on a bald skull (~8 mm sides/back, ~12 mm crown), no helmet
    _tg=_off-(_off*_n).sum(1)[:,None]*_n; _tl=np.linalg.norm(_tg,axis=1); _tg*=np.minimum(1,0.010/np.maximum(_tl,1e-9))[:,None]
    _off=_tg+_d[:,None]*_n
    _off=_off*_st['thick']+_n*0.0012*(1-_st['thick']) # thinner styles: shrink toward the skull but stay just proud of it
    if not _st['keep_fringe']:                        # no fringe: cut the hairline back to the scalp edge
        _hc=(Vm[nS+234]+Vm[nS+454])/2; _ybr=float(((Vm[nS+105]+Vm[nS+334])/2-_hc)@G['ya'])
        _q=Vm[HAIR['idx']]-_hc; _qx=_q@G['xa']; _qy=_q@G['ya']; _qz=_q@G['fwd']
        # natural hairline: rounded across the forehead, rising a little at the temples, then down in front of the ears
        _wf=np.clip((_qz-0.015)/0.025,0,1)
        _yl=_ybr+0.030+0.008*np.clip(np.abs(_qx)/0.05,0,1)**2-0.09*np.clip((0.045-_qz)/0.04,0,1)**1.5-0.2*np.clip((0.01-_qz)/0.02,0,1)   # rounded hairline curving down the temples
        _sd=_qy-_yl                                     # signed distance above the hairline
        HAIR['F']=HAIR['F'][~(_sd<0)[HAIR['F']].any(1)]
        HAIR['dring']=np.minimum(HAIR['dring'],np.clip(_sd/0.0015,0,99))   # feather the new edge too
        _off=_off*np.clip(HAIR['dring']/5,0.25,1)[:,None]                    # thins to the scalp at the hairline (no ledge)
    # (hair around the ears is trimmed against the new ear shells in the EARM block below)
    _mel=__import__('os').environ.get('HAIR_MELANIN')
    if _mel is not None:
        _rgb=hair_rgb(float(_mel),float(__import__('os').environ.get('HAIR_PHEO','0.15')))
        _lum=HAIR['col'].mean(1,keepdims=True); _lum=_lum/np.median(_lum)    # keep the photo's strand light/dark variation
        HAIR['col']=np.clip(_rgb[None]*_lum**0.6,0,1)
    # root-to-tip gradient: roots a touch darker (shadowed, denser), tips lighter
    HAIR['col']=HAIR['col']*(0.86+0.22*HAIR['tip'])[:,None]
    _fe=np.clip(HAIR['dring']/float(__import__('os').environ.get('HAIR_FEATHER','3.0')),0,1)[:,None]*(1-0.35*(_st['thick']<0.3))   # buzz: scalp shows through   # clean soft edge: the outer rings fade into the scalp colour under them
    HAIR['col']=HAIR['col']*_fe+COL[HAIR['idx']]*(1-_fe)
    HAIR['rough']=float(__import__('os').environ.get('HAIR_ROUGH','0.5'))
    HAIR['V']=Vm[HAIR['idx']]+_off; HAIR['off']=_off
    F=np.r_[F,HAIR['F']+_h0]; COL=np.r_[COL,HAIR['col']]
    print('hair layer',HAIR_STYLE,'verts',len(HAIR['idx']),'faces',len(HAIR['F']),'thick mm max',round(float(np.linalg.norm(_off,axis=1).max())*1000,1))
if not BALD and not __import__('os').environ.get('NO_HAIR') and __import__('os').path.exists(O+'hair7.npz'):
    HAIR=dict(np.load(O+'hair7.npz')); _h0=len(Vm)+len(eyeV)+len(linV); HAIR['tip']=HAIR['tip']*np.clip(HAIR['dring']/10,0,1)   # edges stay attached
    # head shape under and with the hair (Edgar 04:54Z "too poofy", 05:32Z "hair messed up on the sides, ears tucked in more,
    # top of head too high"): one smooth envelope instead of separate trims (those left ledges). Everything outside the face front
    # (skull, hair shell, ears) is pulled in sideways to a target half-width W(y), and the crown is lowered a little. The field is
    # smoothed over the mesh so there is no step anywhere; the ears ride with the head side, so they sit closer.
    HAIR_TRIM=float(__import__('os').environ.get('HAIR_TRIM','1'))
    _V=Vm[:nA]; _c=(Vm[nS+234]+Vm[nS+454])/2; _x=(_V-_c)@G['xa']; _y=(_V-_c)@G['ya']; _z=(_V-_c)@G['fwd']
    _Ft=G['F'][(G['F']<nA).all(1)]; _Ia=np.r_[_Ft[:,0],_Ft[:,1],_Ft[:,2],_Ft[:,1],_Ft[:,2],_Ft[:,0]]; _Ib=np.r_[_Ft[:,1],_Ft[:,2],_Ft[:,0],_Ft[:,0],_Ft[:,1],_Ft[:,2]]
    import scipy.sparse as _sp2; _Ad=_sp2.csr_matrix((np.ones(len(_Ia)),(_Ia,_Ib)),shape=(nA,nA)); _Ad.data[:]=1; _dg=np.asarray(_Ad.sum(1)).ravel()+1e-9
    if HAIR_TRIM>0:
        W=0.077+0.003*np.clip((_y+0.01)/0.03,0,1)                         # ear level -> temple (with hair)
        _top=np.clip((_y-0.045)/0.06,0,1); W=W*np.sqrt(np.clip(1-_top**2*0.55,0.05,1))   # round over toward the crown
        _keep=np.clip((_z-0.0)/0.012,0,1)*(1-np.clip((_y-0.05)/0.02,0,1))    # face front (below the hair) stays
        _low=np.clip((_y+0.045)/0.02,0,1)                                    # nothing below the earlobes (jaw/neck)
        ex=np.clip(np.abs(_x)-W,0,None)*(1-_keep)*_low
        for _ in range(35): ex=(_Ad@ex)/_dg
        ex*=HAIR_TRIM
        dy=0.006*np.clip((_y-0.045)/0.04,0,1)**1.5*HAIR_TRIM                 # lower the crown ~6 mm
        for _ in range(10): dy=(_Ad@dy)/_dg
        D=-(np.sign(_x)*ex)[:,None]*G['xa'][None]-dy[:,None]*G['ya'][None]
        Vm[:nA]+=D; HAIR['V']=HAIR['V']+D[HAIR['idx']]
    # stringier fringe (Edgar 05:02Z): cut the front edge into strand tips of uneven length (skin shows between them) and stripe the colour
    _hc=(Vm[nS+234]+Vm[nS+454])/2; _hx=(HAIR['V']-_hc)@G['xa']; _hz=(HAIR['V']-_hc)@G['fwd']
    _front=np.clip((_hz+0.01)/0.02,0,1)
    _ph=np.sin(2*np.pi*_hx/0.012+1.2*np.sin(2*np.pi*_hx/0.031)+0.6*np.sin(2*np.pi*_hx/0.017+1.3))
    _tipL=1.0+6.0*np.clip(0.5-0.5*_ph,0,1)**1.2          # rings cut back from the edge between strands
    _gap=(HAIR['dring']<_tipL)&(_front>0.5)
    _fF=HAIR['F'][_gap[HAIR['F']].all(1)]; HAIR['F']=HAIR['F'][~_gap[HAIR['F']].all(1)]
    _str=0.5+0.5*np.sin(2*np.pi*_hx/0.0022+2.0*np.sin(2*np.pi*_hx/0.009))
    _fw2=_front*np.clip(1-HAIR['dring']/18,0,1)
    HAIR['col']=HAIR['col']*(1-_fw2*(0.10-0.20*_str))[:,None]
    _ez=EAR_W[HAIR['idx']]>0.30; HAIR['F']=HAIR['F'][~_ez[HAIR['F']].any(1)]   # no hair over the ears
    HAIR['wsc']=HAIR['wsc']*(EAR_W<0.15)
    F=np.r_[F,HAIR['F']+_h0]; COL=np.r_[COL,HAIR['col']]; HAIR['off']=HAIR['V']-Vm[HAIR['idx']]
# ---- eye definition (Edgar 02:22Z): lash lines on the lid margins, a lid crease, socket depth, all as distance fields so the shader draws them crisp per pixel ----
_EUP=[[133,173,157,158,159,160,161,246,33],[362,398,384,385,386,387,388,466,263]]   # inner corner -> outer corner
_ELO=[[133,155,154,153,145,144,163,7,33],[362,382,381,380,374,373,390,249,263]]
def _pdist(poly):
    pc=_cn['UV'][poly]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pc,axis=0),axis=1))]; d=np.full(len(_UV),9.0); tt=np.zeros(len(_UV))
    for i,(a,b) in enumerate(zip(pc[:-1],pc[1:])):
        u=np.clip(((_UV-a)@(b-a))/((b-a)@(b-a)),0,1); dd=np.linalg.norm(_UV-(a+u[:,None]*(b-a)),axis=1); m=dd<d; d[m]=dd[m]; tt[m]=(L[i]+u[m]*(L[i+1]-L[i]))/L[-1]
    return d,tt
EYE_U=np.full(len(Vm),0.2); EYE_L=np.full(len(Vm),0.2); EYE_T=np.zeros(len(Vm)); EYE_A=np.zeros(len(Vm))
for e in range(2):
    du,tu=_pdist(_EUP[e]); dl,tl=_pdist(_ELO[e]); up=du<dl
    m=np.minimum(du,dl)<0.06; EYE_U[_fi[m]]=np.where(up[m],du[m],0.2); EYE_L[_fi[m]]=np.where(~up[m],dl[m],0.2)
    EYE_T[_fi[m]]=np.where(up[m],tu[m],tl[m]); EYE_A[_fi[m]]=1.0
# crease: a soft fold ~5 mm above the upper lid margin, pushed in slightly so it reads as depth, not paint
EYE_CREASE_D=float(__import__('os').environ.get('EYE_CREASE_D','0.028'))
_cz=EYE_A*np.exp(-((EYE_U-EYE_CREASE_D)/0.007)**2)*np.clip(np.sin(np.pi*np.clip(EYE_T,0,1))*1.6,0,1)
Vm[:nA]-=(_cz[:nA,None]*G['fwd'][None])*0.0005
# lash strips (Edgar 02:22Z "eyes look flat/detached"): a thin dark ribbon rooted on each lid margin, so the lid edge reads as a lash line
# from every angle and overlaps the top of the eyeball. Rooted on the posed skin, so it blinks with the lids.
LASH=None
if not __import__('os').environ.get('NO_LASH'):
    _lr=[];_lo=[];_lf=[];_lc=[]; _n0=len(Vm)+len(eyeV)+len(linV)+(len(HAIR['idx']) if HAIR is not None else 0)
    for e,li in ((0,1),(1,2)):
        l=np.array(G['loops'][li],int); ids=nS+l; ctr=Vm[ids].mean(0)
        dup=EYE_U[ids]; dlo=EYE_L[ids]; up=dup<=dlo; tt=np.clip(EYE_T[ids],0,1)
        ur=Vm[ids]-ctr; ur-=np.outer(ur@G['fwd'],G['fwd']); ur/=np.linalg.norm(ur,axis=1,keepdims=True)
        L=np.where(up,0.0005+0.0009*np.clip(tt,0,1)**0.8,0.00040+0.0002*tt)*np.clip(np.minimum(tt,1-tt)/0.16,0.08,1)
        off_r=-ur*0.00025+G['fwd'][None]*0.0002                      # root: tucked just over the eyeball edge
        off_t=ur*(L*0.55)[:,None]+G['fwd'][None]*(L*0.85)[:,None]     # tip: out and forward (lashes curl away from the eye)
        k=len(_lr)*0; base=_n0+sum(len(x) for x in _lr)*2
        n=len(ids); i0=np.arange(n); i1=(i0+1)%n; same=up[i0]==up[i1]
        q=np.c_[i0,i1,i1+n,i0+n][same]+base
        _lf.append(np.r_[q[:,[0,1,2]],q[:,[0,2,3]],q[:,[0,2,1]],q[:,[0,3,2]]])   # two-sided
        _lr.append(ids); _lo.append((off_r,off_t))
        c=np.where(up[:,None],np.array([0.12,0.085,0.07])[None],np.array([0.24,0.18,0.15])[None]); _lc+= [c,c*1.15]
    LASH={'ids':np.concatenate(_lr),'or':np.concatenate([o[0] for o in _lo]),'ot':np.concatenate([o[1] for o in _lo])}
    _nl=[len(x) for x in _lr]
    LASH['order']=_nl
    F=np.r_[F,np.concatenate(_lf)]; COL=np.r_[COL,np.concatenate(_lc)]
def _lashV(V):
    out=[];j=0
    for n in LASH['order']:
        sl=slice(j,j+n); r=V[LASH['ids'][sl]]; out+=[r+LASH['or'][sl],r+LASH['ot'][sl]]; j+=n
    return np.concatenate(out)
_X=np.load(O+'face_final.npz')['X']; _C=np.load(O+'paint_cams.npy',allow_pickle=True).item()
_R,_t=_C[11]; _pc=_X@_R.T+_t; _uv=_pc[:,:2]/_pc[:,2:]*2658.08+[1500,2000]
_im=cv2.imread('/tmp/claude-0/cohen/orig/o11.jpg')[...,::-1].astype(float)/255
_cols=[]
for ic,ring in ((468,range(469,473)),(473,range(474,478))):
    c=_uv[ic]; r=np.mean([np.linalg.norm(_uv[j]-c) for j in ring])
    yy,xx=np.mgrid[int(c[1]-r):int(c[1]+r)+1,int(c[0]-r):int(c[0]+r)+1]; d=np.hypot(xx-c[0],yy-c[1]); m=(d>r*0.45)&(d<r*0.85)
    _cols.append(np.median(_im[yy[m],xx[m]],0))
IRIS_MEAS=np.mean(_cols,0); IRIS=np.array([0.16,0.29,0.47]); IRIS=(0.62*IRIS+0.38*IRIS.mean())*0.80   # Edgar 05:02Z: too blue -> greyer blue   # deeper and a little less saturated (it read as painted)   # blue-grey, as in his photos (measured ring is shadowed by lashes)
ECOL=[]
for e in range(2):
    ctr,Re,ic_,ri=EY[e,:3],EY[e,3],EY[e,4:7],EY[e,7]*0.91   # iris a touch smaller (Edgar 05:02Z)
    P=eyeV[e*nE:(e+1)*nE]; g=(ic_-ctr)/np.linalg.norm(ic_-ctr); ca=((P-ctr)/Re)@g; rr=np.sqrt(np.clip(1-ca*ca,0,1))*Re
    upc=((P-ctr)/Re)@G['ya']; sclera=np.array([0.50,0.465,0.45])*(0.80+0.12*np.clip(ca,0,1)-0.22*np.clip(upc,0,1))[:,None]
    iris=IRIS[None]*(0.98-0.40*np.clip(rr/ri,0,1)**2)[:,None]*(1+0.22*np.clip(-((P-ctr)/Re)@G['ya']/0.5,0,1))[:,None]   # light pools in the lower iris under the cornea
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
    col*= (1-0.62*np.clip((upc+0.05)/0.35,0,1))[:,None]   # upper lid and lash shadow
    ECOL.append(col)
COL[len(Vm):len(Vm)+len(eyeV)]=np.concatenate(ECOL)
# corneal bulge (Edgar 18:21Z): the clear cornea stands ~0.6 mm proud of the eyeball over the iris, so highlights slide across it
CORNEA=float(__import__('os').environ.get('CORNEA','0.0006'))
for e in range(2):
    ctr,Re,ic_,ri=EY[e,:3],EY[e,3],EY[e,4:7],EY[e,7]*0.91; sl=slice(e*nE,(e+1)*nE); P=eyeV[sl]
    g=(ic_-ctr)/np.linalg.norm(ic_-ctr); ca=((P-ctr)/Re)@g; rr=np.sqrt(np.clip(1-ca*ca,0,1))*Re
    b_=CORNEA*np.clip(1-(rr/(ri*1.12))**2,0,1)**0.8*(ca>0); eyeV[sl]=P+((P-ctr)/Re)*b_[:,None]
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
# lower lip (Edgar 03:06Z "looks like he's biting his lower lip"): fuller, the red grown ~1 mm down, pouted forward;
# while talking its inner edge drops away from the upper teeth so a dark mouth gap shows between them
_lo=_cn['UV'][_LOUT]; _sdl=np.full(len(_UV),9.0)
for _a,_b in zip(_lo[:-1],_lo[1:]):
    _u=np.clip(((_UV-_a)@(_b-_a))/((_b-_a)@(_b-_a)),0,1); _sdl=np.minimum(_sdl,np.linalg.norm(_UV-(_a+_u[:,None]*(_b-_a)),axis=1))
_li=_cn['UV'][_LINN]; _sdli=np.full(len(_UV),9.0)
for _a,_b in zip(_li[:-1],_li[1:]):
    _u=np.clip(((_UV-_a)@(_b-_a))/((_b-_a)@(_b-_a)),0,1); _sdli=np.minimum(_sdli,np.linalg.norm(_UV-(_a+_u[:,None]*(_b-_a)),axis=1))
_cwl=np.clip(1-np.abs(_UV[:,0]-0.5)/0.10,0,1)**0.7
LOLIP_X=float(__import__('os').environ.get('LOLIP_X','0.0040'))
_lw=np.where(_inL,1.0,np.where((~_inU)&(_UV[:,1]>0.70),np.clip((LOLIP_X*_cwl-_sdl)/0.0025+0.5,0,1),0.0))
LOLIP_W=np.zeros(len(Vm)); LOLIP_W[_fi]=_lw*np.clip(_cwl*1.5,0,1)
LOLIP_IN=np.zeros(len(Vm)); LOLIP_IN[_fi]=np.where(_inL|(_sdli<0.004),np.clip(1-_sdli/0.018,0,1),0)*_cwl
COL[:len(Vm)]=COL[:len(Vm)]*(1-0.45*LOLIP_W[:,None])+0.45*LOLIP_W[:,None]*(_lipc*np.array([1.0,0.95,0.96]))[None]
Vm[:nA]+=LOLIP_W[:nA,None]*(G['fwd']*0.0007-G['ya']*0.0003)[None]
# Edgar 17:16Z: fatten the bottom lip a little, toward the upper lip and outward: the red body swells forward and its top edge rises
LOLIP_FAT=float(__import__('os').environ.get('LOLIP_FAT','1.3'))
_lb=LOLIP_W[:nA]*np.clip(LOLIP_IN[:nA]/max(LOLIP_IN.max(),1e-6),0,1)**0.7*np.clip(_cwl.max()*0+LOLIP_W[:nA],0,1)   # smooth: upper part of the lower lip, fading to the corners
_lbody=LOLIP_W[:nA]*(1-np.clip(LOLIP_IN[:nA]/max(LOLIP_IN.max(),1e-6)*1.6,0,1))**1.2   # the lip body swells, the edge meeting the upper lip stays put
Vm[:nA]+=LOLIP_FAT*(_lbody[:,None]*G['fwd'][None]*0.0012)
# the upward fullness only shows once the lips part (closed, it would push through the upper lip)
LOLIP_UP=np.zeros(len(Vm)); LOLIP_UP[:nA]=LOLIP_FAT*_lb*0.0006
UPLIP_POUT=float(__import__('os').environ.get('UPLIP_POUT','0.0007'))
# smooth the photo paint around the upper lip first (removes dark specks of the old thin lip line), THEN paint the crisp red on top
_lb=(np.maximum(UPLIP_W2,LIP_ROLL)[:nA]>0).astype(float)
for _ in range(3): _lb=np.maximum(_lb,(_A@_lb)/_deg)
_c=COL[:nA].copy()
for _ in range(6): _c=np.where(_lb[:,None]>0,(_A@_c)/_deg[:,None],_c)
COL[:nA]=_c
_skinc=COL[:len(Vm)].copy()
_sdv=np.where(_inU,-_segd,_segd)-_ext
LIP_SD=np.full(len(Vm),0.05); LIP_SD[_fi]=_sdv
LIP_Z=np.zeros(len(Vm)); LIP_Z[_fi]=np.where((_out|_inU)&(_UV[:,1]<0.70),np.clip((0.014-_sdv)/0.004,0,1),0)*np.clip(_cw*2.5,0,1)
_lipU=_lipc*np.array([1.03,0.98,0.99])   # upper lip a touch deeper than the lower (less light falls on it)
COL[:len(Vm)]=COL[:len(Vm)]*(1-0.78*UPLIP_W2[:,None])+0.78*UPLIP_W2[:,None]*_lipU[None]
COL[:len(Vm)]*=(1-0.10*LIP_LINE[:,None]*np.array([0.7,1.0,1.0])[None])          # deeper red right at the border
COL[:len(Vm)]=COL[:len(Vm)]*(1+0.08*LIP_ROLL[:,None])+0.012*LIP_ROLL[:,None]  # pale skin roll above it
Vm[:nA]+=(UPLIP_W2[:nA,None]*(G['fwd']*UPLIP_POUT+G['ya']*0.00015)[None])
Vm[:nA]+=LIP_ROLL[:nA,None]*G['fwd'][None]*0.00035                       # the roll is a small ridge, so it catches light
_fz=np.arange(nS,nS+int(G['nface']))
_near=[_fz[np.linalg.norm(Vm[_fz]-EY[e,:3],axis=1)<EY[e,3]+0.008] for e in range(2)]
_NEAR_R0=[np.linalg.norm(Vm[_near[e]]-EY[e,:3],axis=1) for e in range(2)]
_NEAR_W=[np.clip(1-(_NEAR_R0[e]-EY[e,3])/0.0035,0,1)**1.5 for e in range(2)]   # 1 on the lid margin, 0 by 3.5 mm out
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
# ---- face folds and shadows (Edgar 03:04Z, marked: under the eyes, long nasolabial folds, chin crease, cheek/jaw sides by the ears) ----
# Each is a 3D polyline on the rest head; a soft dark groove along it, a faint highlight on its upper/outer lip, and a shallow indent
# so the 3/4 view shows real relief. Static strength is gentle (he's a kid); smiles deepen the nasolabial and under-eye ones.
FOLD_K=float(__import__('os').environ.get('FOLD_K','0.5'))
def _pl(V,pts):
    d=np.full(len(V),9.0); tt=np.zeros(len(V)); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    for i,(a,b) in enumerate(zip(pts[:-1],pts[1:])):
        u=np.clip(((V-a)@(b-a))/((b-a)@(b-a)),0,1); dd=np.linalg.norm(V-(a+u[:,None]*(b-a)),axis=1); m=dd<d; d[m]=dd[m]; tt[m]=(L[i]+u[m]*(L[i+1]-L[i]))/L[-1]
    return d,tt
def _folds():
    V=Vm[:nA]; P=lambda i: Vm[nS+i]; xa,ya,fw=G['xa'],G['ya'],G['fwd']
    dark=np.zeros(nA); hi=np.zeros(nA); dent=np.zeros(nA); smile=np.zeros(nA)
    def add(pts,w,amp,dep,hl_dir,sm=0.0,taper=(0.12,0.12)):
        d,tt=_pl(V,np.array(pts)); env=np.clip(tt/taper[0],0,1)*np.clip((1-tt)/taper[1],0,1)
        g=np.exp(-(d/w)**2)*env
        side=((V-np.array(pts).mean(0))@hl_dir)
        h=np.exp(-((d-1.6*w)/w)**2)*env*(side>0)
        nonlocal dark,hi,dent,smile
        dark=np.maximum(dark,amp*g); hi=np.maximum(hi,0.4*amp*h); dent=np.maximum(dent,dep*g); smile=np.maximum(smile,sm*g)
    for s_,al,mc,ch in ((-1,129,61,172),(1,358,291,397)):
        x=xa*s_
        # nasolabial: from the nose wing, around the mouth corner, fading out beside the chin
        A=P(al)+x*0.003-ya*0.001; B=P(mc)+x*0.0075+ya*0.0015; C=P(mc)+x*0.0065-ya*0.012; D=P(mc)+x*0.004-ya*0.022
        add([A,(A+B)/2+x*0.0015,B,C,D],0.0022,0.09,0.0006,x,sm=0.20,taper=(0.06,0.35))
        # under the eye: lower-lid crease close under the lashes, and the soft tear-trough arc below it
        e0,e1,e2=(133,145,33) if s_<0 else (362,374,263)
        lc=[P(e0)-ya*0.0025,P(e1)-ya*0.0035,P(e2)-ya*0.002+x*0.002]
        add(lc,0.0013,0.10,0.0002,-ya,sm=0.10,taper=(0.10,0.25))
        tr=[P(e0)-ya*0.006+x*0.001,P(e1)-ya*0.0095,P(e2)-ya*0.009+x*0.004]
        add(tr,0.0026,0.07,0.0004,-ya,sm=0.08,taper=(0.05,0.45))
        # cheek/jaw side by the ear: shadow where the cheek turns under toward the jaw
        J=[P(234 if s_<0 else 454)-fw*0.002-ya*0.010,P(132 if s_<0 else 361)-fw*0.001,P(ch)+ya*0.004]
        add(J,0.0045,0.12,0.0,fw,taper=(0.25,0.25))
    # chin crease: an arc under the lower lip
    c0=P(17)*0.7+P(152)*0.3+fw*0.0005
    arc=[c0+xa*sx*0.012+ya*0.0035*abs(sx)**1.5 for sx in np.linspace(-1,1,9)]
    add(arc,0.0022,0.13,0.0006,-ya,taper=(0.15,0.15))
    return dark*FOLD_K,hi*FOLD_K,dent*FOLD_K,smile*FOLD_K
_FD,_FH,_FN,_FS=_folds()
COL[:nA]*=(1-_FD)[:,None]*np.array([1.0,0.985,0.985])[None]+0.0
COL[:nA]=COL[:nA]*(1+_FH[:,None])
COL[:nA]*=(1-0.28*_NOTCH)[:,None]   # shadow behind/under the free lobe
_nrm=_tm.Trimesh(Vm[:nA],G['F'][(G['F']<nA).all(1)],process=False).vertex_normals
Vm[:nA]-=_nrm*_FN[:,None]
_FOLD=np.maximum(_FOLD,_FS/0.20)
def smile_col(sm):
    if sm<=0.01: return COL
    c=COL.copy(); k=float(np.clip(sm,0,1))
    c[:nA]*=(1-0.20*k*_FOLD-0.10*k*_LID)[:,None]
    c[:nA]=c[:nA]*(1+0.05*k*_AP)[:,None]+np.array([0.035,-0.005,-0.005])[None]*(k*_AP)[:,None]
    return c
# Edgar 15:57Z "mouth too narrow corner to corner": mouth width / outer eye corners is 0.58 in his front photos and video
# (photos 0,9,10,11,13 median 0.56-0.58, video median 0.586) vs 0.516 on the model. Widen the rest mouth: stretch the lips
# laterally (linear to the corners, easing out past them), sliding every vertex along the face surface so nothing lifts off.
MOUTH_WIDEN=float(__import__('os').environ.get('MOUTH_WIDEN','0.19'))
if MOUTH_WIDEN:
    import trimesh as _tm
    _mc=(Vm[nS+61]+Vm[nS+291])/2; _xc=float(np.linalg.norm(Vm[nS+61]-Vm[nS+291])/2)
    _hx=(Vm-_mc)@G['xa']; _hy=(Vm-_mc)@G['ya']; _ax=np.abs(_hx)
    _prof=np.where(_ax<=_xc,_ax,_xc*np.exp(-((_ax-_xc)/0.012)**2))
    _env=np.exp(-(_hy/0.016)**2)*((tag==0)|(tag==1))*((Vm-_mc)@G['fwd']>-0.03)
    _dxw=MOUTH_WIDEN*np.sign(_hx)*_prof*_env
    _Fh=F[(F<nA).all(1)]; _surf=_tm.Trimesh(Vm[:nA].copy(),_Fh,process=False)
    _new=Vm+_dxw[:,None]*G['xa'][None]
    _mv=np.where((np.abs(_dxw)>1e-5)&(np.arange(len(Vm))<nA))[0]
    _cp,_,_=_tm.proximity.closest_point(_surf,_new[_mv])
    _new[_mv]=_cp
    _pv=np.where((np.abs(_dxw)>1e-5)&(tag==1))[0]; _new[_pv]-=(np.abs(_dxw[_pv])*0.5)[:,None]*G['fwd'][None]
    Vm[:]=_new
# Edgar 14:08Z "corners of his mouth still look too stiff": his corners travel 3-9x further than the morph rig moves them
# (video, head pose removed: lateral std 1.8 mm vs 0.5, vertical 4 mm vs 0.5). Free corner handles, in mm, per side:
# cornerOutA/B slide each corner out (and back round the teeth), cornerUpA/B lift it; the lips stretch between.
_FW=float(np.linalg.norm(Vm[nS+234]-Vm[nS+454]))
_mid=(Vm[nS+234]+Vm[nS+454])/2; _xs=(Vm-_mid)@G['xa']
_mv=(tag==0)|(tag==1); _mv[nA:]&=(tag[nA:]==1)
CORNER=[]
for _li in (61,291):
    _c=Vm[nS+_li]; _sg=np.sign((_c-_mid)@G['xa']); _d=np.linalg.norm(Vm-_c,axis=1)
    _w=np.exp(-(_d/float(__import__('os').environ.get('CORNER_R','0.011')))**2)*np.clip(0.5+_sg*_xs/0.008,0,1)*_mv
    CORNER.append((_w,_sg))
# lip seal field (Edgar 19:01Z "closed lips", M/B/P): pairs of inner-lip landmarks (upper/lower) are pulled together, each lip half
# the way, the pull spread to the lip verts near each pair (gaussian 3 mm, by rest distance); lipSeal 0..1 = fraction closed
_SU=[191,80,81,82,13,312,311,310,415]; _SLw=[95,88,178,87,14,317,402,318,324]
def _seal_w():
    V=Vm[:nA]; mc=(Vm[nS+78]+Vm[nS+308])/2; cand=np.where((np.linalg.norm(V-mc,axis=1)<0.035)&(tag[:nA]==0))[0]
    Pu=Vm[nS+np.array(_SU)]; Pl=Vm[nS+np.array(_SLw)]
    du=np.linalg.norm(V[cand,None]-Pu[None],axis=2); dl=np.linalg.norm(V[cand,None]-Pl[None],axis=2)
    _dj=Dm[names.index('jawOpen')][cand]@G['ya']; _d14=float(Dm[names.index('jawOpen')][nS+14]@G['ya'])
    up=_dj>0.5*_d14                                       # lower lip rides the jaw down; upper lip barely moves with it
    D=np.where(up[:,None],du,dl)
    W=np.exp(-(D/0.003)**2); W/=W.sum(1,keepdims=True)+1e-12
    # falloff by distance to the lip-line POLYLINE (not to the landmark points), so seam verts between landmarks close fully
    def _pl(P_,X_):
        d_=np.full(len(X_),9.0)
        for a_,b_ in zip(P_[:-1],P_[1:]):
            u_=np.clip(((X_-a_)@(b_-a_))/((b_-a_)@(b_-a_)),0,1); d_=np.minimum(d_,np.linalg.norm(X_-(a_+u_[:,None]*(b_-a_)),axis=1))
        return d_
    _ru=Vm[nS+np.array([78]+_SU+[308])]; _rl=Vm[nS+np.array([78]+_SLw+[308])]
    dpl=np.where(up,_pl(_ru,V[cand]),_pl(_rl,V[cand]))
    W*=np.clip(1-(dpl-0.0025)/0.004,0,1)[:,None]
    globals()['_SDPL']=dpl
    return cand,up,W
_SC,_SUP,_SW=_seal_w()
def _seal(V,s):
    Rk=V[nS+np.array(_SLw)]-V[nS+np.array(_SU)]          # lower minus upper, per pair
    d=_SW@Rk; sg=np.where(_SUP,0.55,-0.55)[:,None]
    V[_SC]+=s*sg*d
    # lips press together (they meet past the midline a little and the ragged inner edges overlap, so no seam gaps)
    pr=float(__import__('os').environ.get('LIP_PRESS','0.0007'))
    V[_SC]+=(s*pr*_SW.sum(1)*np.where(_SUP,-1.0,1.0))[:,None]*G['ya'][None]
    return V
def _corners(V,w):
    for (cw,sg),s_ in zip(CORNER,'AB'):
        o=w.get('cornerOut'+s_,0.0)*0.001; u=w.get('cornerUp'+s_,0.0)*0.001
        if o or u: V+=cw[:,None]*(o*(sg*G['xa']-0.35*G['fwd'])+u*G['ya']-0.25*abs(u)*G['fwd'])[None]
    return V
def posed(w,gaze=(0.0,0.0),head=(0.0,0.0,0.0),hair_lag=(0.0,0.0)):
    V=Vm.copy(); w=dict(w)
    if gaze[1]<0:   # looking down: upper lids come down with the iris
        for k in ('eyeBlinkLeft','eyeBlinkRight'): w[k]=min(1.0,w.get(k,0.0)+0.015*(-gaze[1]))
    elif gaze[1]>0:  # looking up: lids open with it
        for k in ('eyeWideLeft','eyeWideRight'): w[k]=w.get(k,0.0)+0.018*gaze[1]
    if w.get('cheekSquint',0): V=V+_DCHEEK*w['cheekSquint']
    # Edgar 16:53Z: in a real smile the lower lip pulls down and out to the sides, showing the lower teeth (it was staying up, so the
    # upper teeth looked buck)
    _smw=(w.get('mouthSmileLeft',0.0)+w.get('mouthSmileRight',0.0))/2
    if _smw>0:
        for k_ in ('mouthLowerDownLeft','mouthLowerDownRight'): w[k_]=max(w.get(k_,0.0),float(__import__('os').environ.get('SMILE_LOWER','0.9'))*_smw)
        # Edgar 19:06Z smile photos: his corners travel well up and out toward the cheeks in a smile (ours barely moved)
        _cu=float(__import__('os').environ.get('SMILE_CU','7.0')); _co=float(__import__('os').environ.get('SMILE_CO','3.0'))
        if 'lipSeal' not in w:   # posed smile only (the video carries his tracked corners and lip gap)
            for s_ in 'AB': w['cornerUp'+s_]=w.get('cornerUp'+s_,0.0)+_cu*_smw; w['cornerOut'+s_]=w.get('cornerOut'+s_,0.0)+_co*_smw   # a posed open smile (rig/test poses): lips part over both rows of teeth like his smile photos; tracked video keeps his own gap
            w['jawOpen']=max(w.get('jawOpen',0.0),float(__import__('os').environ.get('SMILE_JAW','0.22'))*_smw)
    # jaw couplings (Edgar 18:21Z): opening the jaw also lifts the upper lip a little and rounds the lips (funnel); smiling holds the
    # funnel back; pucker/funnel narrow the jaw-driven stretch. Keeps the lips alive instead of a hinged "chomp".
    _jw=w.get('jawOpen',0.0)
    if _jw>0:
        for k_ in ('mouthUpperUpLeft','mouthUpperUpRight'): w[k_]=min(w.get(k_,0.0),0.15+0.8*_smw)   # talking: upper lip stays down over the teeth
        for k_ in ('mouthSmileLeft','mouthSmileRight'): w[k_]=w.get(k_,0.0)*(1-0.15*min(1.0,_jw*2))
    _pf=max(w.get('mouthPucker',0.0),w.get('mouthFunnel',0.0))
    if _pf>0:
        for k_ in ('mouthStretchLeft','mouthStretchRight'): w[k_]=w.get(k_,0.0)*(1-0.6*_pf)
    for k,v in w.items():
        if v and k in names: V=V+Dm[names.index(k)]*v*GAIN.get(k,1.0)
    if _jw>0: V=V+DSUB*_jw
    V=_corners(V,w)
    # the rest seal only applies to a closed mouth: as the jaw opens, the lips return to where the photos put them (upper lip back up off the teeth)
    _o=min(1.0,2.5*w.get('jawOpen',0.0)+2.0*w.get('lipGap',0.0)+1.5*max(w.get('mouthUpperUpLeft',0.0),w.get('mouthUpperUpRight',0.0)))
    if _o>0: V[lp]-=_sealD*_o
    # talking: the upper lip everts (rolls out and down) instead of tucking in over the teeth (Edgar 01:12Z)
    _ev=min(1.0,1.6*w.get('jawOpen',0.0)+0.6*(w.get('mouthSmileLeft',0.0)+w.get('mouthSmileRight',0.0))/2+0.8*max(w.get('mouthUpperUpLeft',0.0),w.get('mouthUpperUpRight',0.0)))
    # lower lip parts from the upper teeth as soon as the jaw opens (no biting look); it stays full, rolling slightly out
    _lv=min(1.0,3.0*w.get('jawOpen',0.0)+1.2*max(w.get('mouthLowerDownLeft',0.0),w.get('mouthLowerDownRight',0.0)))*(1-0.7*min(1.0,w.get('mouthClose',0.0)*3)); _lv=max(_lv,w.get('lipGap',0.0))
    if _lv>0: V[:len(LOLIP_IN)]+=(LOLIP_IN[:,None]*_lv)*(-G['ya']*0.0022+G['fwd']*0.0006)[None]
    if _lv>0.3: V+=LOLIP_UP[:,None]*min(1.0,(_lv-0.3)/0.4)*G['ya'][None]
    if _ev>0: V[:len(UPLIP_IN)]+=(UPLIP_IN[:,None]*_ev)*(G['fwd']*UPLIP_EVF-G['ya']*UPLIP_EVD)[None]
    # smiling: the upper lip lifts and stretches thinner over the teeth, rolling out at the border (not tucking in)
    _sm=(w.get('mouthSmileLeft',0.0)+w.get('mouthSmileRight',0.0))/2
    if _sm>0: V[:len(UPLIP_W2)]+=(UPLIP_W2[:,None]*_sm)*(G['ya']*0.0007+G['fwd']*0.0003)[None]
    # Edgar 16:53Z: in his smile the upper lip rises off the teeth and thins, showing most of each upper crown; ours stayed down over them
    if _sm>0: V[:len(UPLIP_IN)]+=(UPLIP_IN[:,None]*_sm)*(G['ya']*float(__import__('os').environ.get('SMILE_ULIFT','0.0065'))-G['fwd']*0.0004)[None]
    # closed lids never sink into the eyeball
    if 'lipSeal' not in w:   # a relaxed closed mouth is sealed (no seam holes); it lets go as the mouth opens
        _op=w.get('jawOpen',0.0)+w.get('lipGap',0.0)+0.5*max(w.get('mouthLowerDownLeft',0.0),w.get('mouthLowerDownRight',0.0))+0.5*_smw
        w['lipSeal']=float(np.clip(1-_op*8,0,1))
    _sl=w.get('lipSeal',0.0)   # 0..1: close the lip line last (render7 matches his lip gap frame by frame; closures seal fully)
    if _sl: V=_seal(V,min(1.0,_sl))
    _fv=w.get('lipFV',0.0)   # F/V: the lower lip tucks up and back under the upper incisor edges
    if _fv:
        _lo=_SC[~_SUP]; _wl=_SW[~_SUP].sum(1); _te=Vm[TEETH_UP]; _edge=_te[np.argmin(_te@G['ya'])]
        _tgt=(_edge-V[nS+14])@G['ya']
        V[_lo]+=(_fv*_wl)[:,None]*(G['ya']*(_tgt+0.0008)-G['fwd']*0.0025)[None]
    # lids blink along the eyeball's arc (Edgar 18:21Z): lid skin close to the globe keeps its rest distance from the eye centre as it
    # moves, so it slides over the sphere (and over the corneal bulge) instead of cutting a straight chord through it
    for e in range(2):
        ids=_near[e]; d=V[ids]-EY[e,:3]; r=np.linalg.norm(d,axis=1); r0=_NEAR_R0[e]
        tgt=np.maximum(EY[e,3]+0.0007+CORNEA*0.6,r0*_NEAR_W[e]+r*(1-_NEAR_W[e]))
        V[ids]=EY[e,:3]+d/r[:,None]*tgt[:,None]
    V[:nA]=V[:nA]*(1-EAR_LOCK[:,None])+Vm[:nA]*EAR_LOCK[:,None]   # ears never move with expressions or the jaw
    E=eyeV.copy()
    if gaze[0] or gaze[1]:
        Rg=_rotm(_ya,gaze[0])@_rotm(_xa,-gaze[1])
        for e in range(2): sl=slice(e*nE,(e+1)*nE); E[sl]=(E[sl]-EY[e,:3])@Rg.T+EY[e,:3]
    A=np.r_[V,E,linV]
    if HAIR is not None:   # hair rides on the skin under it (brows, forehead) plus its own follow-through lag when the head turns
        Hh=V[HAIR['idx']]+HAIR['off']
        if hair_lag[0] or hair_lag[1]:
            for ax_,ang in ((_ya,hair_lag[0]),(_xa,hair_lag[1])):
                Rl=_rotm(ax_,ang); t_=HAIR['tip'][:,None]
                Hh=Hh*(1-t_)+((Hh-HEAD_PIV)@Rl.T+HEAD_PIV)*t_
        A=np.r_[A,Hh]
    if LASH is not None: A=np.r_[A,_lashV(V)]
    if EARM is not None: A=np.r_[A,EARM['V']]   # ears: own shells, rigid on the head
    if any(head):
        Rh=_rotm(_ya,head[0])@_rotm(_xa,head[1])@_rotm(_fw,head[2]); A=(A-HEAD_PIV)@Rh.T+HEAD_PIV
    return A
# ---- material maps for the detail shader (skin7.py via hr.render mat=MAT) ----
def _mat():
    A0=posed({}); n=len(A0); z=np.zeros(n)
    skin=z.copy(); fp=np.arange(nS,nS+int(G['nface'])); skin[fp]=1.0
    if EARM is not None: skin[n-EARM['n']:]=0.8   # ears get pores and sheen too
    lit=z.copy()
    if EARM is not None: lit[n-EARM['n']:]=1.0
    ch=Vm[nS+152]; below=(Vm[:nA]-ch)@G['ya']<0.0; skin[:nA][below]=np.maximum(skin[:nA][below],1.0)
    lip=z.copy(); lip[_fi[_inL]]=1.0; lip[:len(LOLIP_W)]=np.maximum(lip[:len(LOLIP_W)],LOLIP_W); lip[:len(UPLIP_W2)]=np.maximum(lip[:len(UPLIP_W2)],UPLIP_W2)
    if 'BALD_SKIN' in globals(): skin[:nA]=np.maximum(skin[:nA],BALD_SKIN)   # scalp gets the same skin detail as the face
    skin=np.clip(skin-lip,0,1)
    g=lambda c,r: np.exp(-(np.linalg.norm(A0-c,axis=1)/r)**2)
    freck=np.clip(g(Vm[nS+6],0.016)+g(Vm[nS+1],0.012)+0.8*g(Vm[nS+50]+G['ya']*0.008,0.016)+0.8*g(Vm[nS+280]+G['ya']*0.008,0.016),0,1)
    rosy=np.clip(g(Vm[nS+50],0.02)+g(Vm[nS+280],0.02)+0.7*g(Vm[nS+1],0.009),0,1)
    eye=z.copy(); e0=len(Vm); eye[e0:e0+len(eyeV)]=1.0
    hair=z.copy()
    htip=z.copy()
    if HAIR is not None: _h0=len(Vm)+len(eyeV)+len(linV); hair[_h0:_h0+len(HAIR['idx'])]=1.0; htip[_h0:_h0+len(HAIR['idx'])]=HAIR['tip']
    pad=lambda a,v: np.r_[a,np.full((n-len(a),)+a.shape[1:],v)]
    return {'eyu':pad(EYE_U,0.2),'eyl':pad(EYE_L,0.2),'eyt':pad(EYE_T,0.0),'eya':pad(EYE_A,0.0),'lipsd':pad(LIP_SD,0.05),'lipz':pad(LIP_Z,0.0),'skinc':pad(_skinc,0.5),'lipcol':_lipU,'rest':A0,'skin':skin,'lip':lip,'freck':freck,'rosy':rosy,'eye':eye,'hair':hair,'htip':htip,'lit':lit,'hrough':(HAIR['rough'] if HAIR is not None and 'rough' in HAIR else 0.5),'crown':Vm[nS+10]-G['fwd']*0.06+G['ya']*0.04,'ax':(G['xa'],G['ya'],G['fwd'])}
if HAIR is not None and not BALD:
    # under the fringe the skin is forehead (seen between the strands), shaded a little by the hair; scalp colour elsewhere
    _hc0=(Vm[nS+234]+Vm[nS+454])/2; _zf=(Vm[:nA]-_hc0)@G['fwd']; _fr=np.clip((_zf+0.01)/0.02,0,1)[:,None]
    _fh=(Vm[nS+151]+Vm[nS+9])/2; _fsel=np.arange(nS,nS+int(G['nface']))[(HAIR['wsc'][nS:nS+int(G['nface'])]==0)&(np.linalg.norm(Vm[nS:nS+int(G['nface'])]-_fh,axis=1)<0.02)]
    _fhc=np.median(COL[_fsel],0)*0.84   # in the fringe's shadow
    _sc=HAIR['scalp'][None]*(1-_fr)+_fhc[None]*_fr
    _wf=np.maximum(HAIR['wsc'],HAIR['H'].astype(float)*_fr[:,0])   # the whole fringe zone, edge included (gaps between strands)
    for _ in range(3): _wf=np.maximum(_wf,((_Ad@_wf)/_dg)*_fr[:,0])
    COL[:nA]=COL[:nA]*(1-_wf[:,None])+_sc*_wf[:,None]   # scalp only where the hair covers (was overwriting the whole head paint)
# Edgar 14:54Z (mouth-aligned sheet): his lips thin out to nothing at the corners and the mouth line runs on past the red as a fine
# crease; ours stayed full and red right to a blunt rounded end. Taper the lips into each corner: flatten toward the mouth line,
# tuck the corner back, fade the red to his skin, and draw the line a few mm past the corner.
_env=__import__('os').environ
CT_R=float(_env.get('CT_R','0.011')); CT_K=float(_env.get('CT_K','1.0'))
_hv=np.arange(nA); print("nan before",np.isnan(COL).sum()) if __import__("os").environ.get("CT_DBG") else None
for (_w_,_sg_),_li,_ii in zip(CORNER,(61,291),(78,308)):
    _c=Vm[nS+_li]; _lat=(Vm[_hv]-_c)@G['xa']*_sg_          # + = outward past the corner
    _d=np.linalg.norm(Vm[_hv]-_c,axis=1)
    _tc=np.clip(1-_d/CT_R,0,1)**1.3*np.clip(1+_lat/0.002,0,1)*CT_K
    _dy=(Vm[_hv]-_c)@G['ya']
    Vm[_hv]-=(_tc*0.45*_dy)[:,None]*G['ya'][None]                  # lips flatten toward the line at the corner
    Vm[_hv]-=(_tc*0.0012)[:,None]*G['fwd'][None]                    # corner tucks back
    _ring=_hv[(_lat>0.004)&(_lat<0.008)&(np.abs(_dy)<0.004)]
    _skn=np.nanmedian(COL[_ring],0); print("corner ring",len(_ring),_skn) if __import__("os").environ.get("CT_DBG") else None
    _f=np.clip(_tc*0.85,0,1)
    COL[_hv]=COL[_hv]*(1-_f[:,None])+_skn[None]*_f[:,None]
    _skinc[_hv]=_skinc[_hv]*(1-_f[:,None])+_skn[None]*_f[:,None]
    LIP_Z[_hv]*=(1-_f); LOLIP_W[_hv]*=(1-_f); UPLIP_W2[_hv]*=(1-_f)
    # the mouth line continues past the corner as a fine crease, tilting slightly up
    _dir=_sg_*G['xa']+0.30*G['ya']; _dir/=np.linalg.norm(_dir); _L=float(_env.get('CT_LINE','0.0035'))
    _q=Vm[_hv]-_c; _s=np.clip(_q@_dir,0,_L); _dl=np.linalg.norm(_q-_s[:,None]*_dir[None],axis=1)
    _ln=0.30*np.exp(-(_dl/0.0008)**2)*(1-_s/_L)**0.7*(_q@_dir>-0.0005)
    COL[_hv]*=(1-_ln)[:,None]; _skinc[_hv]*=(1-_ln)[:,None]
# a small soft pocket of shadow just outside each mouth corner (commissure), so the corner reads as a fold, not a drawn point
for (_w_,_sg_),_li in zip(CORNER,(61,291)):
    _pc=Vm[nS+_li]+_sg_*G['xa']*0.0018+G['ya']*0.0008; _dd=np.linalg.norm(Vm[:nA]-_pc,axis=1)
    _sh=float(__import__('os').environ.get('CORNER_SH','0.15'))*np.exp(-(_dd/0.0032)**2)
    COL[:nA]*=(1-_sh)[:,None]; _skinc[:nA]*=(1-_sh)[:,None]
# ---- "chompy" mouth fixes (Edgar 18:21Z) ----
# 1) jaw skinning falloff: the jawOpen shape is smoothed as a field over the lower cheeks, nasolabial area and under the chin, so
#    the skin stretches gradually from the moving jaw to the still midface (no hinge line). Lips, teeth and the mouth inside keep theirs.
JAW_SMOOTH=int(__import__('os').environ.get('JAW_SMOOTH','30'))
if 'jawOpen' in names and JAW_SMOOTH>0 and '_Ad' in globals():
    _ji=names.index('jawOpen'); _D=Dm[_ji][:nA].copy()
    _hc=(Vm[nS+234]+Vm[nS+454])/2; _mc=(Vm[nS+61]+Vm[nS+291])/2
    _y=(Vm[:nA]-_mc)@G['ya']; _dm=np.linalg.norm(Vm[:nA]-_mc,axis=1)
    _ynose=float((Vm[nS+2]-_mc)@G['ya'])
    _sw=np.clip((_dm-0.012)/0.010,0,1)*np.clip((_ynose-_y)/0.008,0,1)*(1-EAR_LOCK)   # outside the lips, below the nose
    _sw*=np.clip(1-np.abs((Vm[:nA]-_hc)@G['xa'])/0.075,0,1)**0.5
    for _ in range(JAW_SMOOTH): _D=_D+0.5*_sw[:,None]*((_Ad@_D)/_dg[:,None]-_D)
    Dm[_ji][:nA]=_D
    # 2) under-chin (submental / upper neck) corrective driven by jawOpen: the soft tissue between chin and throat follows the
    #    chin down part way and bunches forward a little instead of staying put and creasing
    _chin=Vm[nS+152]; _cy=(Vm[:nA]-_chin)@G['ya']; _cz=(Vm[:nA]-_chin)@G['fwd']
    _sub=np.clip(-_cy/0.006,0,1)*np.clip(1+_cy/0.045,0,1)*np.clip((_cz+0.055)/0.03,0,1)*np.clip(1-np.abs((Vm[:nA]-_hc)@G['xa'])/0.055,0,1)
    for _ in range(10): _sub=(_Ad@_sub+_sub)/(_dg+1)
    _Dc=Dm[_ji][nS+152]
    DSUB=np.zeros_like(Vm); DSUB[:nA]=_sub[:,None]*(0.30*_Dc[None]+G['fwd'][None]*0.0008)
else: DSUB=np.zeros_like(Vm)
# 3) mouth interior occlusion: teeth and tongue darken with depth behind the lips (back molars, tongue root sit in shadow)
_ti=np.where(tag==2)[0]; _td=np.clip((((Vm[lp].mean(0)-Vm[_ti])@G['fwd'])-0.006)/0.025,0,1)
COL[_ti]*=(1-float(__import__('os').environ.get('MOUTH_AO','0.25'))*_td)[:,None]
EARM=None
if NEW_EAR and '_Ad' in globals():
    _we=np.maximum(np.clip(EAR_W[:nA]/0.25,0,1),np.clip(_NOTCH/0.25,0,1))
    for _ in range(int(__import__('os').environ.get('EAR_FLAT','80'))): Vm[:nA]=Vm[:nA]+0.5*_we[:,None]*((_Ad@Vm[:nA])/_dg[:,None]-Vm[:nA])
    import ear7 as _ear7
    _eo=len(posed({}))
    # old scan ear paint (its shadows, the dark lobe spot) becomes plain skin diffused from around it; the new ears cover the root
    _fx=(_we<0.02)&np.isfinite(COL[:nA]).all(1); _Ce=COL[:nA].copy()
    for _ in range(150): _Ce=np.where(_fx[:,None],_Ce,(_Ad@_Ce)/_dg[:,None])
    COL[:nA]=COL[:nA]*(1-_we[:,None])+_Ce*_we[:,None]
    _skinc[:nA]=_skinc[:nA]*(1-_we[:,None])+_Ce*_we[:,None]
    _EV,_EF,_EC=_ear7.place_ears(Vm,G,nS,nA,COL,angle=float(__import__('os').environ.get('EAR_ANGLE','12')),L=float(__import__('os').environ.get('EAR_L','0.051')))
    EARM={'V':_EV,'n':len(_EV)}; F=np.r_[F,_EF+_eo]; COL=np.r_[COL,_EC]
    if HAIR is not None:
        # hair sits around the ears: drop hair faces whose strands would pass through the ear (within 3 mm of the shell) and
        # flatten the hair toward the scalp within ~12 mm of the ear so it tucks behind/above it instead of swallowing it
        from scipy.spatial import cKDTree as _KD
        _h0=len(Vm)+len(eyeV)+len(linV); _nh=len(HAIR['idx'])
        _de,_=_KD(_EV).query(Vm[HAIR['idx']]+HAIR['off'])
        _dr,_=_KD(_EV).query(Vm[HAIR['idx']])
        _dd=np.minimum(_de,_dr)
        HAIR['off']=HAIR['off']*np.clip((_dd-0.003)/0.010,0.15,1)[:,None]
        _hf=(F>=_h0).all(1)&(F<_h0+_nh).all(1)
        _bad=np.zeros(len(F),bool); _bad[_hf]=(_dd[F[_hf]-_h0]<0.003).any(1)
        F=F[~_bad]
        print('hair faces dropped at ears',int(_bad.sum()))
MAT=_mat()
