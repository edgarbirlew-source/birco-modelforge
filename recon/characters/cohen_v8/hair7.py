# Hair as its own layer (Edgar 02:22Z): cut the painted hair out of the head into a separate shell mesh.
# 1) hair mask on the head: skull above the ears + forehead fringe, by a colour classifier (hair vs skin samples) smoothed over the mesh
# 2) shell = hair vertices pushed out along the normal (3 mm on top, tapering to 0 at the hairline so the edge sits flush), own faces
# 3) the head under the hair is repainted as scalp/skin so the hair can be swapped or hidden
# Output v8/hair7.npz: idx (head vertex ids), V (rest shell), F, col, tip (0 hairline..1 crown/ends for motion), scalp_col (head colour fix)
import sys,numpy as np; sys.path.insert(0,'/tmp/claude-0/cohen/src')
import os; os.environ['NO_HAIR']='1'
from pose7 import *
import scipy.sparse as sp, trimesh
V=Vm[:nA]; C0=COL[:nA].copy(); Fh=G['F'][(G['F']<nA).all(1)]
ya,xa,fw=G['ya'],G['xa'],G['fwd']; ch=V[nS+152]; brow=(V[nS+105]+V[nS+334])/2; earL,earR=V[nS+234],V[nS+454]
y=(V-ch)@ya; yb=(brow-ch)@ya; ye=((earL+earR)/2-ch)@ya
A=sp.coo_matrix((np.ones(len(Fh)*6),(np.r_[Fh[:,0],Fh[:,1],Fh[:,2],Fh[:,1],Fh[:,2],Fh[:,0]],np.r_[Fh[:,1],Fh[:,2],Fh[:,0],Fh[:,0],Fh[:,1],Fh[:,2]])),shape=(nA,nA)).tocsr(); A.data[:]=1
deg=np.asarray(A.sum(1)).ravel()+1e-9
face=np.zeros(nA,bool); face[nS:nS+int(G['nface'])]=True
# colour classifier: hair = skull top; skin = cheeks/nose/chin of the face patch
hair_s=(~face)&(y>yb+0.05); skin_s=face&(y<yb-0.015)&(y>0.01)
fz=(C0[:,1]-C0[:,2])-(C0[:,0]-C0[:,1]); fz=fz-0.5*np.clip(0.30-C0.sum(1)/3,0,None)*0   # hair: g-b ~ r-g; skin: r-g >> g-b
print('feature hair',np.median(fz[hair_s]),'skin',np.median(fz[skin_s]))
thr=(np.median(fz[hair_s])+np.median(fz[skin_s]))/2
p=1/(1+np.exp(-(fz-thr)/0.015))
p_col=p.copy()
for _ in range(8): p=0.5*p+0.5*(A@p)/deg
# geometric prior: hair only above the ears/brows; never on the ears, lower face or neck; skull above brow+5cm is hair regardless
dE=np.minimum(np.linalg.norm(V-earL,axis=1),np.linalg.norm(V-earR,axis=1))
_bk=np.clip(((((earL+earR)/2-ch)@fw)-0.01-((V-ch)@fw))/0.02,0,1); prior=np.clip((y-(ye-0.035-0.04*_bk))/0.01,0,1)*np.clip((dE-0.022)/0.008,0,1)*np.where(face,np.clip((y-(yb-0.004))/0.01,0,1),1.0)
prior=np.maximum(prior*(1-face*0.0),0)
back=(~face)&(y>ye-0.01)&(((V-ch)@fw)<((brow-ch)@fw)-0.06)   # back of the head down to ear level is hair
p=np.where(back,np.maximum(p,0.9),p)
p=np.where((~face)&(y>yb+0.05),1.0,p)*prior
m=(p>0.5).astype(float)
for _ in range(14): m=(A@m)/deg   # smooth edge (more passes: the edge read ragged)
for _ in range(2):  # fill small holes / drop specks
    m=np.where((A@(m>0.5))/deg>0.6,1.0,np.where((A@(m>0.5))/deg<0.3,0.0,m))
H=m>0.5; print('hair verts',H.sum())
# keep the largest connected hair region
Fk=Fh[H[Fh].all(1)]; comp=trimesh.Trimesh(V,Fk,process=False).split(only_watertight=False)
idx=np.unique(Fk.ravel())
# distance-from-edge (in rings) -> thickness taper and tip weight
edge=H&((A@(~H).astype(float))>0); d=np.where(edge,0.0,np.inf); hv=np.where(H)[0]
cur=edge.copy(); ring=0
while cur.any() and ring<40:
    ring+=1; nxt=((A@cur.astype(float))>0)&H&~np.isfinite(d); d[nxt]=ring; cur=nxt
d=np.where(np.isfinite(d),d,40)
vn=trimesh.Trimesh(V,Fh,process=False).vertex_normals
thick=0.0030*np.clip(d/26,0,1)**1.2+0.0004   # long gentle taper: the old 12-ring step read as a band along the fringe
top=np.clip((y-yb)/0.10,0,1)
remap=-np.ones(nA,int); remap[idx]=np.arange(len(idx))
HV=V[idx]+vn[idx]*thick[idx,None]; HF=remap[Fk]
# boundary: tuck the edge 0.4 mm under the skin so no gap/flicker line shows
HV[d[idx]==0]-=vn[idx][d[idx]==0]*0.0008
# edge and thin-fringe verts carry skin colour from the photo paint (read as a pale band along the hairline in test 11):
# give them the hair's own colour, keep photo colour only where it is clearly hair
hm=np.median(C0[H&(d>8)&(p_col>0.7)&(y>yb+0.03)],0); _lm=lambda c: c.mean(-1,keepdims=True); q=(np.clip((d-1)/22,0,1)**1.3)[:,None]
_c7=(V[nS+234]+V[nS+454])/2; _fr7=np.clip((((V-_c7)@fw)+0.01)/0.02,0,1)[:,None]; q=1-(1-q)*_fr7   # recolour only the fringe edge; sides/back keep the photo hair colour
hc=np.where(q>0.6,C0,hm[None]*np.clip(_lm(C0)/_lm(hm[None]),0.8,1.15)); qq=(q[:,0]>0.6).astype(float)
for _ in range(0):   # pull the nearby real hair colour into the edge/fringe verts instead of one flat colour
    nb=(A@(hc*qq[:,None]))/np.maximum(A@qq,1e-6)[:,None]; grow=(qq<0.5)&((A@qq)>0)
    hc=np.where(grow[:,None],nb,hc); qq=np.where(grow,1.0,qq)
hcol=(C0*q+hc*(1-q))[idx]
# under-hair: scalp = skin tone sampled from the forehead, a touch darker and cooler; blend at the edge
skin=np.median(C0[skin_s],0); scalp=skin*np.array([0.93,0.90,0.90])
wsc=np.clip(d/3,0,1)*H
newC=C0*(1-wsc[:,None])+scalp[None]*wsc[:,None]
tip=np.clip(1-(y-ye)/((y[H].max()-ye)+1e-6),0,1)   # lower hair moves more (fringe/nape), crown least
np.savez(O+'hair7.npz',idx=idx,V=HV,F=HF,col=hcol,tip=tip[idx],dring=d[idx],scalp_col=newC,H=H,wsc=wsc,scalp=scalp)
print('shell verts',len(HV),'faces',len(HF),'components',len(comp))
