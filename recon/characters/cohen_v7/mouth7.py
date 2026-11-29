# Mouth interior for the v7 head: a dark pouch behind the lips plus upper/lower teeth; morph deltas for all 29 targets.
import sys,numpy as np,trimesh; sys.path.insert(0,'/tmp/claude-0/cohen/src')
O='/tmp/claude-0/cohen/v8/'
G=np.load(O+'head_geo_c.npz',allow_pickle=True); RG=np.load(O+'rig7.npz')
nS=int(G['nS']); VA=G['V']; fwd=G['fwd']; R=G['Rc']; ya=G['ya']; xa=G['xa']
lip=np.array(G['loops'][3],dtype=int)+nS; D=RG['D']; names=list(RG['names'])
c=VA[lip].mean(0)
# pouch: rings shrinking back into the mouth
NR=7; V=[];src=[];ramp=[]
for r in range(1,NR+1):
    a=r/NR; shrink=1-0.55*a; depth=0.034*a**0.8
    ring=c+(VA[lip]-c)*shrink-fwd*depth+ya*0.004*a
    V.append(ring); src.append(lip); ramp.append(np.full(len(lip),1-0.6*a))
V=np.concatenate(V); src=np.concatenate(src); ramp=np.concatenate(ramp); n=len(lip)
F=[]
rows=[lip]+[np.arange(i*n,(i+1)*n)+10**7 for i in range(NR)]
def vid(q): return q
allV=np.r_[VA,V]; base=len(VA)
ring_idx=[lip]+[base+np.arange(i*n,(i+1)*n) for i in range(NR)]
for a,b in zip(ring_idx[:-1],ring_idx[1:]):
    for i in range(n):
        j=(i+1)%n; F+=[[a[i],b[i],a[j]],[a[j],b[i],b[j]]]
cap=len(allV); allV=np.r_[allV,[V[-n:].mean(0)]]; last=ring_idx[-1]
for i in range(n): F.append([last[i],cap,last[(i+1)%n]])
F=np.array(F)
# deltas for pouch verts: follow their lip vertex, fading deeper
Dp=D[:,src]*ramp[None,:,None]; Dcap=Dp[:,-n:].mean(1,keepdims=True)
# teeth: two curved bands behind the lips (upper fixed to skull, lower turns with the jaw)
lw=np.linalg.norm(VA[nS+61]-VA[nS+291]); stom=(VA[nS+13]+VA[nS+14])/2
# ---- real teeth: one crown per tooth on a parabolic arch (permanent teeth, his age), gums and tongue ----
def superq(w,h,d,e1=0.4,e2=0.35,nu=14,nv=10):
    u=np.linspace(-np.pi/2,np.pi/2,nu); v=np.linspace(-np.pi,np.pi,nv*2,endpoint=False)
    U,Vv=np.meshgrid(u,v,indexing='ij')
    def sp(x,e): return np.sign(x)*np.abs(x)**e
    yy=sp(np.sin(U),e1)*h/2; xx=sp(np.cos(U),e1)*sp(np.cos(Vv),e2)*w/2; zz=sp(np.cos(U),e1)*sp(np.sin(Vv),e2)*d/2
    P=np.stack([xx,yy,zz],-1).reshape(-1,3); Fq=[]
    for i in range(nu-1):
        for j in range(nv*2):
            a_=i*nv*2+j; b_=i*nv*2+(j+1)%(nv*2); c_=(i+1)*nv*2+j; d_=(i+1)*nv*2+(j+1)%(nv*2); Fq+=[[a_,c_,b_],[b_,c_,d_]]
    return P,np.array(Fq),(U.ravel())
# widths, crown heights, thickness (m); central, lateral, canine, premolar 1, premolar 2
UP=[(0.0085,0.0102,0.0068),(0.0065,0.0088,0.0060),(0.0076,0.0098,0.0078),(0.0069,0.0080,0.0088),(0.0066,0.0074,0.0088),(0.0100,0.0070,0.0100)]   # + first molar (Edgar 16:53Z: no teeth past the front ones)
LO=[(0.0050,0.0088,0.0058),(0.0055,0.0090,0.0060),(0.0068,0.0098,0.0074),(0.0068,0.0080,0.0076),(0.0070,0.0076,0.0080),(0.0108,0.0070,0.0100)]
K4=85000.0
def arch(spec,front,k,edge_y,up=True,K4=K4):
    Ps=[];Fs=[];Cs_=[];o=0
    for side in (1,-1):
        s_=0.00015
        for ti,(w,h,d) in enumerate(spec):
            sc_=s_+w/2; s_+=w+0.0002
            # position along the parabola z=-k x^2 at arc length sc_
            xs=np.linspace(0,0.04,400); arc=np.r_[0,np.cumsum(np.sqrt(1+(2*k*xs[1:]+4*K4*xs[1:]**3)**2)*np.diff(xs))]
            x_=np.interp(sc_,arc,xs); z_=-k*x_*x_-K4*x_**4; tg=np.array([1.0,-2*k*x_-4*K4*x_**3]); tg/=np.linalg.norm(tg)
            P,Fq,U=superq(w,h,d)
            if ti<2: P[:,2]*=np.clip(0.55+0.45*((P[:,1]*(1 if up else -1))/(h/2)+1)/2,0.3,1)   # incisors thin toward the biting edge
            # local -> world: x along arch tangent, y up, z outward
            ex=side*tg[0]*xa+tg[1]*fwd; ez=tg[0]*fwd+tg[1]*xa*side*-1*-1
            ez=np.cross(ex,ya); ez*= np.sign(ez@fwd) if abs(ez@fwd)>1e-6 else 1
            ez=ez if (ez@ (fwd*np.cos(0)+0*xa))>-1 else -ez
            ey_=edge_y+(1 if up else -1)*0.0009*ti   # back teeth edges rise (curve of Spee), so they stay behind the cheeks/lips
            ctr=front+xa*side*x_+fwd*z_+ya*(ey_+(h/2 if up else -h/2))-ez*d/2
            ctr=ctr+(-ez)*0.0006*ti
            Ps.append(P[:,0:1]*ex+P[:,1:2]*ya+P[:,2:3]*ez+ctr); Fs.append(Fq+o); o+=len(P)
            # colour: ivory, darker toward the gum and for back teeth (inside the mouth)
            g=(P[:,1]*(1 if up else -1))/(h/2)   # +1 at the gum
            c=np.array([0.77,0.71,0.61])*(1-0.30*np.clip(g,0,1)**1.5)[:,None]*(1-0.17*ti)   # lip/gum shadow near the gum line
            _te=np.clip((-g-0.55)/0.45,0,1)[:,None]; c=c*(1-0.45*_te)+np.array([0.58,0.58,0.57])*0.45*_te   # translucent, greyer biting edge
            c=c*(0.80+0.20*np.clip((P[:,2]/(d/2)),0,1))[:,None]   # back faces darker
            c=c*(1-0.18*np.clip((np.abs(P[:,0])/(w/2)-0.8)/0.2,0,1)**1.5)[:,None]   # shade between teeth
            Cs_.append(c)
    if side==-1:
        pass
    return np.concatenate(Ps),np.concatenate(Fs),np.concatenate(Cs_)
# Edgar 16:53Z: big black gaps beside the teeth in a smile, front teeth look buck. The old arch (k 26, x^4 85000) swung back so fast
# that the canine sat 10 mm and the premolars 17-24 mm behind the incisors, leaving nothing at the (now wider) mouth corners.
# Broader arch matching typical teen dentition: canine ~x16.5/8.7 mm deep, premolars x20-23, first molar x26; front set back 0.8 mm more.
front_up=stom-fwd*0.0078
tu,fu,cu=arch(UP,front_up,24.0,-0.0022,True,K4=30000.0)   # incisal edge 2.2 mm below stomion: his upper crowns show fully under the lifted lip
tl,fl,cl=arch(LO,front_up-fwd*0.0030,27.0,0.0002,False,K4=36000.0)
# fix winding so normals face outward
def outward(P,Fq):
    m=trimesh.Trimesh(P,Fq,process=False); trimesh.repair.fix_normals(m,multibody=True); return m.faces
fu=outward(tu,fu); fl=outward(tl,fl)
# tongue: flattened ellipsoid on the mouth floor, behind the lower teeth
tg_=trimesh.creation.icosphere(3,1.0); Tv=tg_.vertices*np.array([0.018,0.005,0.022]); Tv=Tv[:,0:1]*xa+Tv[:,1:2]*ya+Tv[:,2:3]*fwd+stom-fwd*0.032-ya*0.0062
ct=np.tile([0.62,0.33,0.34],(len(Tv),1))*(0.75+0.25*np.clip(((Tv-stom)@fwd+0.03)/0.02,0,1))[:,None]
piv=RG['piv']; ang=float(RG['JAW']); ax=R[:,0]/np.linalg.norm(R[:,0])
def rot(P,a):
    q=P-piv; K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); Rm=np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
    return q@Rm.T+piv
sgn=1.0
if (rot(VA[[nS+152]],ang)-VA[[nS+152]])[0]@ya>0: sgn=-1.0
low=np.r_[tl,Tv]
Dtl=np.zeros((len(names),len(low),3)); Dtl[names.index('jawOpen')]=rot(low,sgn*ang)-low
for nm in ('jawLeft','jawRight'):
    j=names.index(nm); Dtl[j]=D[j,nS+152][None]
o=len(allV); allV=np.r_[allV,tu,low]; F=np.r_[F,fu+o,fl+o+len(tu),tg_.faces+o+len(tu)+len(tl)]
Dfull=np.concatenate([D,Dp,Dcap,np.zeros((len(names),len(tu),3)),Dtl],1)
col_tag=np.r_[np.zeros(len(VA)),np.ones(len(V)+1),2*np.ones(len(tu)+len(low))]
TCOL=np.r_[cu,cl,ct]
np.savez(O+'mouth7.npz',V=allV,F=F,D=Dfull.astype(np.float32),tag=col_tag,names=np.array(names),nA=len(VA),tcol=TCOL)
print('pouch verts',len(V),'teeth+tongue verts',len(tu)+len(low),'jaw sign',sgn)
