# rebuild each upper arm as one clean closed tube (v5 base mesh: upper arm is an open, ragged half-shell)
import sys,os,io; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); from gl import *
from PIL import Image
G0=G(sys.argv[1]); g=G0.g; out=sys.argv[2]; W_=G0.worlds()
pb=g['meshes'][0]['primitives'][0]; at=pb['attributes']
B=G0.acc(at['POSITION']).astype(float); N=G0.acc(at['NORMAL']).astype(float); UV=G0.acc(at['TEXCOORD_0']).astype(float)
J=G0.acc(at['JOINTS_0']).astype(int); Wt=G0.acc(at['WEIGHTS_0']).astype(float); T=G0.acc(pb['indices']).reshape(-1,3).astype(int)
NJ=len(g['skins'][0]['joints']); D=np.zeros((len(B),NJ))
for k in range(4): np.add.at(D,(np.arange(len(B)),J[:,k]),Wt[:,k])
key=np.round(B*5e4).astype(np.int64); _,wid=np.unique(key,axis=0,return_inverse=True); wid=wid.ravel(); nw=wid.max()+1
par_=np.arange(nw)
def f(a):
    while par_[a]!=a: par_[a]=par_[par_[a]]; a=par_[a]
    return a
Tw=wid[T]
for a,b,c in Tw:
    for x,y in ((a,b),(b,c)):
        rx,ry=f(x),f(y)
        if rx!=ry: par_[rx]=ry
comp=np.array([f(i) for i in range(nw)])[wid]
E=np.sort(np.vstack([Tw[:,[0,1]],Tw[:,[1,2]],Tw[:,[2,0]]]),1); ue,ce=np.unique(E,axis=0,return_counts=True); bndw=np.unique(ue[ce==1].ravel())
isb=np.isin(wid,bndw)
tex=g['materials'][pb['material']]['pbrMetallicRoughness']['baseColorTexture']['index']; im_i=g['textures'][tex]['source']
bv=g['bufferViews'][g['images'][im_i]['bufferView']]; img=np.asarray(Image.open(io.BytesIO(bytes(G0.B[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]))).convert('RGB')).astype(float); h,w=img.shape[:2]
NB=int(os.environ.get('NB','64')); ST=float(os.environ.get('ST','0.003')); INS=float(os.environ.get('INS','0.0012')); OVL=float(os.environ.get('OVL','0.012'))
keepT=np.ones(len(T),bool); newC=[]; newP=[];newUV=[];newD=[];newF=[]; base=len(B)
def gsm(A,s,axis,wrap):
    k=np.exp(-0.5*(np.arange(-3*s,3*s+1)/max(s,1e-6))**2) if s>0 else np.array([1.]); k/=k.sum(); out=np.zeros_like(A)
    for o,kk in zip(range(-(len(k)//2),len(k)//2+1),k):
        if wrap: out+=kk*np.roll(A,o,axis)
        else:
            idx=np.clip(np.arange(A.shape[axis])+o,0,A.shape[axis]-1); out+=kk*np.take(A,idx,axis)
    return out
for sd in 'LR':
    piv=W_[G0.node('upperarm.'+sd)][:3,3]; el=W_[G0.node('forearm.'+sd)][:3,3]; ax=(el-piv)/np.linalg.norm(el-piv); L0=np.linalg.norm(el-piv)
    e1=np.array([-np.sign(piv[0]),0,0.]); e1-=ax*(e1@ax); e1/=np.linalg.norm(e1); e2=np.cross(ax,e1)
    ci=comp[np.argmin(np.linalg.norm(B-el,axis=1)+1e9*(B[:,0]*piv[0]<0))]; m=comp==ci
    t=(B-piv)@ax; R=B-piv-t[:,None]*ax; r=np.linalg.norm(R,axis=1); th=np.arctan2(R@e2,R@e1)
    ub=m&isb&(t<L0*1.3)
    Tcut=t[ub].max()+float(os.environ.get('CUTX','0.008'))
    sel=m&(t<Tcut+OVL+0.01)
    Ttop=np.percentile(t[sel],float(os.environ.get('TP','1')))
    print(sd,'comp verts',m.sum(),'Ttop %.3f Tcut %.3f elbow %.3f'%(Ttop,Tcut,L0),'bnd verts',ub.sum())
    ts=np.arange(Ttop,Tcut+OVL+1e-9,ST); nt=len(ts); thb=np.linspace(-np.pi,np.pi,NB,endpoint=False)
    Rg=np.full((nt,NB),np.nan)
    ti=np.clip(np.round((t[sel]-Ttop)/ST).astype(int),0,nt-1); hi=np.round((th[sel]+np.pi)/(2*np.pi)*NB).astype(int)%NB; rs=r[sel]
    for a in range(nt):
        for b in range(NB):
            q=rs[(np.abs(ti-a)<=1)&(np.minimum((hi-b)%NB,(b-hi)%NB)<=1)]
            if len(q)>=2: Rg[a,b]=np.percentile(q,70)
    def lin(c): c=c/255.; return np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)
    selc=m&(t>Ttop-0.01)&(t<Tcut+OVL+0.02); tic=np.clip(np.round((t[selc]-Ttop)/ST).astype(int),0,nt-1); hic=np.round((th[selc]+np.pi)/(2*np.pi)*NB).astype(int)%NB
    colv=lin(img[np.clip((UV[selc,1]%1)*h,0,h-1).astype(int),np.clip((UV[selc,0]%1)*w,0,w-1).astype(int)])
    # forearm band just below the cut drives the bottom rows so the seam matches
    fb=(t[selc]>Tcut)
    Cg=np.full((nt,NB,3),np.nan)
    for a in range(nt):
        rowm=(np.abs(tic-a)<=2)&(fb if ts[a]>Tcut-0.012 else ~fb)
        for b in range(NB):
            q=colv[rowm&(np.minimum((hic-b)%NB,(b-hic)%NB)<=2)]
            if len(q)>=2: Cg[a,b]=np.median(q,0)
    for a in range(nt):
        v=np.isfinite(Cg[a,:,0])
        if v.sum()>=3:
            for ch in range(3): Cg[a,:,ch]=np.interp(thb,np.r_[thb[v]-2*np.pi,thb[v],thb[v]+2*np.pi],np.tile(Cg[a,v,ch],3))
    goodc=np.where(np.isfinite(Cg[:,:,0]).all(1))[0]
    for a in range(nt):
        if not np.isfinite(Cg[a]).all(): Cg[a]=Cg[goodc[np.argmin(np.abs(goodc-a))]]
    Cg=gsm(gsm(Cg,4,1,True),float(os.environ.get('SC','3')),0,False)
    cov=np.isfinite(Rg).mean(1); print(sd,'coverage by row',np.round(cov[::5],2))
    # fill gaps around theta (periodic), then rows with no data copy nearest row
    for a in range(nt):
        v=np.isfinite(Rg[a])
        if v.sum()>=3: Rg[a]=np.interp(thb,np.r_[thb[v]-2*np.pi,thb[v],thb[v]+2*np.pi],np.tile(Rg[a][v],3))
    good=np.where(np.isfinite(Rg).all(1))[0]
    for a in range(nt):
        if not np.isfinite(Rg[a]).all(): Rg[a]=Rg[good[np.argmin(np.abs(good-a))]]
    Rg=gsm(gsm(Rg,float(os.environ.get('SA','2')),1,True),float(os.environ.get('SB','1.5')),0,False)
    Rg-=INS
    # dome cap above Ttop
    rtop=Rg[0].mean(); capL=float(os.environ.get('CAP','0.8'))*rtop; nc=int(np.ceil(capL/ST))
    rows_t=list(ts); rows_r=list(Rg); rows_c=list(Cg)
    for k in range(1,nc):
        s=np.sqrt(max(1-(k*ST/capL)**2,0)); rows_t.insert(0,Ttop-k*ST); rows_r.insert(0,Rg[0]*s); rows_c.insert(0,Cg[0])
    rows_t=np.array(rows_t); rows_r=np.array(rows_r); rows_c=np.array(rows_c); NT2=len(rows_t)
    P3=piv+rows_t[:,None,None]*ax+rows_r[:,:,None]*(np.cos(thb)[None,:,None]*e1+np.sin(thb)[None,:,None]*e2)
    P3=P3.reshape(-1,3); pole=piv+(Ttop-capL)*ax; P3=np.vstack([P3,pole])
    F=[]
    for a in range(NT2-1):
        for b in range(NB):
            i0=a*NB+b; i1=a*NB+(b+1)%NB; i2=(a+1)*NB+(b+1)%NB; i3=(a+1)*NB+b; F+=[(i0,i1,i2),(i0,i2,i3)]
    pi_=len(P3)-1
    for b in range(NB): F.append((pi_,(b+1)%NB,b))
    F=np.array(F)
    n=np.cross(P3[F[:,1]]-P3[F[:,0]],P3[F[:,2]]-P3[F[:,0]]); cen=P3[F].mean(1); rad=cen-piv-((cen-piv)@ax)[:,None]*ax
    rad[len(F)-NB:]=-ax
    if np.sum((n*rad).sum(1)<0)>len(F)/2: F=F[:,::-1]
    # weights: inverse distance from nearest old arm verts
    idx=np.where(m&(t<Tcut+0.03))[0]; DW=np.zeros((len(P3),NJ))
    for c0 in range(0,len(P3),400):
        dd=np.linalg.norm(P3[c0:c0+400,None]-B[idx][None],axis=2); o=np.argsort(dd,1)[:,:8]; dk=np.take_along_axis(dd,o,1)+1e-4; wk=1/dk**2; wk/=wk.sum(1,keepdims=True)
        DW[c0:c0+400]=(wk[:,:,None]*D[idx][o]).sum(1)
    # skin colour texel: colour of the kept forearm just below the cut
    near=np.where(m&(t>Tcut)&(t<Tcut+0.03))[0]; px=np.clip((UV[near,0]%1)*w,0,w-1).astype(int); py=np.clip((UV[near,1]%1)*h,0,h-1).astype(int)
    med=np.median(img[py,px],0)*float(os.environ.get('DARK','1.0')); score=[]
    for k_ in range(len(near)):
        x_,y_=px[k_],py[k_]; nb_=img[max(y_-12,0):y_+12,max(x_-12,0):x_+12].reshape(-1,3); score.append(np.linalg.norm(nb_.mean(0)-med)+2*nb_.std(0).sum())
    score=np.array(score); lum=img[py,px].sum(1); okk=score<np.percentile(score,30); pick=near[np.where(okk)[0][np.argmax(lum[okk])]]
    c0=lin(img[int(np.clip((UV[pick,1]%1)*h,0,h-1)),int(np.clip((UV[pick,0]%1)*w,0,w-1))])
    VC=np.vstack([rows_c.reshape(-1,3),rows_c[0].mean(0)])/c0[None]; VC=np.clip(VC,0,1); newC.append(VC); print(sd,'vc range',VC.min(0).round(2),VC.max(0).round(2))
    uvl=np.c_[np.tile(thb,NT2),np.repeat(rows_t,NB)]; uvl=np.vstack([uvl,[0,Ttop-capL]]); uvl=(uvl-uvl.mean(0))/np.ptp(uvl,0).max()
    newUV.append(UV[pick][None]+float(os.environ.get('UVS','0.004'))*uvl)
    # remove old upper-arm triangles
    tc=t[T].mean(1); kill=m[T[:,0]]&(tc<Tcut)
    cu_,cc_=np.unique(comp,return_counts=True); small=np.isin(comp,cu_[cc_<60])
    inv=small&(t>Ttop-0.05)&(t<Tcut)&(r<0.07)&(B[:,0]*piv[0]>0); kc=np.unique(comp[inv])
    k2=np.isin(comp[T[:,0]],kc); print(sd,'stray small pieces',len(kc),'tris',k2.sum()); kill|=k2; keepT&=~kill
    kv=np.unique(T[keepT&m[T[:,0]]].ravel()); kv=kv[t[kv]<Tcut+0.002]
    B[kv]+=((Tcut+0.002)-t[kv])[:,None]*ax[None]; print(sd,'edge verts straightened',len(kv))
    print(sd,'removed old tris',kill.sum(),'tube verts',len(P3),'skin',med.astype(int))
    newP.append(P3); newD.append(DW); newF.append(F+base); base+=len(P3)
# also drop tiny stray pieces of the arm shells that end up fully disconnected after the cut
P3=np.vstack(newP); F=np.vstack(newF); T=T[keepT]
Pall=np.vstack([B,P3]); Tall=np.vstack([T,F])
fn=np.cross(P3[F[:,1]-len(B)]-P3[F[:,0]-len(B)],P3[F[:,2]-len(B)]-P3[F[:,0]-len(B)]); Nt=np.zeros_like(P3)
for k in range(3): np.add.at(Nt,F[:,k]-len(B),fn)
Nt/=np.maximum(np.linalg.norm(Nt,axis=1,keepdims=True),1e-12)
Dall=np.vstack([D,np.vstack(newD)]); J2=np.argsort(-Dall,1)[:,:4]; W2=np.take_along_axis(Dall,J2,1); W2/=W2.sum(1,keepdims=True)
at['POSITION']=G0.add(Pall.astype(np.float32),5126,'VEC3',34962,True); at['NORMAL']=G0.add(np.vstack([N,Nt]).astype(np.float32),5126,'VEC3',34962)
at['TEXCOORD_0']=G0.add(np.vstack([UV,np.vstack(newUV)]).astype(np.float32),5126,'VEC2',34962)
at['COLOR_0']=G0.add(np.vstack([np.ones((len(B),3)),np.vstack(newC)]).astype(np.float32),5126,'VEC3',34962)
at['JOINTS_0']=G0.add(J2.astype(np.uint16),5123,'VEC4',34962); at['WEIGHTS_0']=G0.add(W2.astype(np.float32),5126,'VEC4',34962)
pb['indices']=G0.add(Tall.ravel().astype(np.uint32),5125,'SCALAR',34963)
for tg in pb['targets']:
    a=g['accessors'][tg['POSITION']]
    if 'bufferView' not in a: a2=dict(a); a2['count']=len(Pall); g['accessors'].append(a2); tg['POSITION']=len(g['accessors'])-1
    else: old=G0.acc(tg['POSITION']).astype(np.float32); tg['POSITION']=G0.add(np.vstack([old,np.zeros((len(P3),3),np.float32)]),5126,'VEC3',34962,True)
    for kk in [k for k in tg if k!='POSITION']: tg.pop(kk)
G0.save(out); print('saved',out)
