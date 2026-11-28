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
lw=np.linalg.norm(VA[nS+61]-VA[nS+291]); up_c=VA[nS+13]; lo_c=VA[nS+14]
def band(top,h,back):
    th=np.linspace(-1,1,40); rad=lw*0.42
    P=[];Fb=[]
    for k,yy in enumerate((0,-h)):
        for t_ in th:
            P.append(top-fwd*(back+rad*(1-np.cos(t_*1.05)))+xa*rad*np.sin(t_*1.05)+ya*yy)
    for i in range(39): Fb+=[[i,40+i,i+1],[i+1,40+i,41+i]]
    return np.array(P),np.array(Fb)
tu,fu=band(up_c+ya*0.003,0.0075,0.0105); tl,fl=band(lo_c-ya*0.004+ya*0.0065,0.0065,0.0115)
piv=RG['piv']; ang=float(RG['JAW']); ax=R[:,0]/np.linalg.norm(R[:,0])
def rot(P,a):
    q=P-piv; K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); Rm=np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
    return q@Rm.T+piv
sgn=1.0
# choose the rotation sign that moves the chin down
if (rot(VA[[nS+152]],ang)-VA[[nS+152]])[0]@ya>0: sgn=-1.0
Dtl=np.zeros((len(names),len(tl),3)); Dtl[names.index('jawOpen')]=rot(tl,sgn*ang)-tl
for nm in ('jawLeft','jawRight'):
    j=names.index(nm); Dtl[j]=D[j,nS+152][None]   # shift with the chin
Dmc=D[names.index('mouthClose')]
o=len(allV); allV=np.r_[allV,tu,tl]; F=np.r_[F,fu+o,fl+o+len(tu)]
Dfull=np.concatenate([D,Dp,Dcap,np.zeros((len(names),len(tu),3)),Dtl],1)
col_tag=np.r_[np.zeros(len(VA)),np.ones(len(V)+1),2*np.ones(len(tu)+len(tl))]
np.savez(O+'mouth7.npz',V=allV,F=F,D=Dfull.astype(np.float32),tag=col_tag,names=np.array(names),nA=len(VA))
print('pouch verts',len(V),'teeth verts',len(tu)+len(tl),'jaw sign',sgn)
