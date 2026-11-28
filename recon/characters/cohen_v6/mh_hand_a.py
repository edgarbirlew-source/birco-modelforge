# Step A: cut the left hand (+7 cm of forearm) out of the CC0 MakeHuman base mesh, relax the fingers, move it into
# the Cohen hand frame (wrist at 0, X toward the body/palm, Y along the fingers, Z forward), metres. Writes quads OBJ + joints.
import numpy as np, json
SRC='/tmp/claude-0/dl/mh/base.obj'; OUT='/tmp/claude-0/cohen/v6/'
V=[];G={};cur=None
for line in open(SRC):
    if line.startswith('v '): V.append([float(x) for x in line.split()[1:4]])
    elif line.startswith('g '): cur=line.split()[1]
    elif line.startswith('f '): G.setdefault(cur,[]).append([int(t.split('/')[0])-1 for t in line.split()[1:]])
V=np.array(V)
def jp(n): ids=np.unique(sum(G['joint-l-'+n],[])); return V[ids].mean(0)
wr=jp('hand'); k3=jp('finger-3-1'); k2=jp('finger-2-1'); k5=jp('finger-5-1')
Y=k3-wr; Y/=np.linalg.norm(Y)
Z=k2-k5; Z-=Y*(Z@Y); Z/=np.linalg.norm(Z)
X=np.cross(Y,Z)
M=np.stack([X,Y,Z])            # rows: world->local
S=float(__import__('os').environ.get('HSCALE','0.0876'))
loc=lambda P:(np.asarray(P)-wr)@M.T*S
F=np.array([f for f in G['body']],dtype=object)
P=loc(V)
# hand region: within 9 cm of the hand axis, from 7 cm up the forearm
keepv=(P[:,1]>-0.07)&(np.linalg.norm(P[:,[0,2]],axis=1)<0.10)&(P[:,1]<0.25)
faces=[f for f in G['body'] if all(keepv[i] for i in f)]
used=np.unique(np.concatenate(faces)); remap=-np.ones(len(V),int); remap[used]=np.arange(len(used))
Pv=P[used].copy()
J={}
for fi,name in enumerate(['thumb','index','middle','ring','pinky']):
    J[name]=[loc(jp('finger-%d-%d'%(fi+1,k))) for k in range(1,5)]
print('thumb tip local',J['thumb'][3].round(3),'middle tip',J['middle'][3].round(3),'verts',len(used),'faces',len(faces))
# relax: curl each finger at its 3 joints toward the palm (+X) with soft per-segment weights (simple FK skinning)
SPREAD_K=0.75; TH_IN=-14; TH_ROLL=18
CURL={'index':(10,22,12),'middle':(14,26,14),'ring':(18,30,16),'pinky':(22,32,16),'thumb':(4,12,10)}
def segd(P,a,b):
    ab=b-a; t=np.clip((P-a)@ab/(ab@ab),0,1); return np.linalg.norm(P-(a+t[:,None]*ab),axis=1)
segs=[('palm',np.zeros(3),J['middle'][0])]+[('palm',np.zeros(3),J[f][0]) for f in J]
for f in J:
    for k in range(3): segs.append((f+str(k+1),J[f][k],J[f][k+1]))
D=np.stack([segd(Pv,a,b) for _,a,b in segs],1)
W=np.exp(-(D-D.min(1,keepdims=True))/0.0035); W/=W.sum(1,keepdims=True)
def rot(axis,ang):
    a=axis/np.linalg.norm(axis); c,s=np.cos(ang),np.sin(ang); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]])
    return np.eye(3)+s*K+(1-c)*K@K
newJ={}
segT={}
for f in J:
    pts=[np.array(p) for p in J[f]]; T=[(np.eye(3),np.zeros(3))]  # cumulative affine
    # bring the spread fingers together (abduction about the palm normal, X) and tuck the thumb toward the palm
    d0=pts[3]-pts[0]; dm=J['middle'][3]-J['middle'][0]
    if f=='thumb': A=rot(np.array([0,1.0,0]),np.radians(-TH_ROLL))@rot(np.array([1.0,0,0]),np.radians(TH_IN))
    elif f=='middle': A=np.eye(3)
    else:
        ang=np.arctan2(d0[2],d0[1])-np.arctan2(dm[2],dm[1]); A=rot(np.array([1.0,0,0]),-SPREAD_K*ang)
    R=A; t=pts[0]-A@pts[0]; out=[pts[0]]
    for k in range(3):
        d=pts[k+1]-pts[k]; hinge=np.cross(d,np.array([1.0,0,0])) if f!='thumb' else np.cross(d,np.array([0.6,0,-0.8]))
        Rk=rot(hinge,np.radians(CURL[f][k]))
        # rotate about current (already moved) joint
        pj=R@pts[k]+t; R2=Rk@R; t2=Rk@(t-pj)+pj+ (0)
        t2=Rk@(R@np.zeros(3)+t-pj)+pj
        R,t=R2,t2; segT[f+str(k+1)]=(R.copy(),t.copy())
        out.append(R@pts[k+1]+t)
    newJ[f]=out
# check curl sign: tips should move toward +X
print('middle tip before/after',np.round(J['middle'][3],3),np.round(newJ['middle'][3],3))
NP=np.zeros_like(Pv)
for si,(n,a,b) in enumerate(segs):
    R,t=segT.get(n,(np.eye(3),np.zeros(3))); NP+=W[:,si:si+1]*(Pv@R.T+t)
with open(OUT+'mh_hand_L.obj','w') as fo:
    for p in NP: fo.write('v %.6f %.6f %.6f\n'%tuple(p))
    for f in faces: fo.write('f '+' '.join(str(remap[i]+1) for i in f)+'\n')
json.dump({f:[np.asarray(p).tolist() for p in newJ[f]] for f in newJ},open(OUT+'mh_joints_local.json','w'))
