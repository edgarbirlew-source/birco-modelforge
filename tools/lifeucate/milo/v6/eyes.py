import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); from eyedata import *
src,dst=sys.argv[1:3]
R0=float(__import__('os').environ.get('R0','1.004')); R1=float(__import__('os').environ.get('R1','1.075'))
G0,g,W,pr,P,T,wid,nw,Tw,eu,ec,Pw=setup(src)
import os
RE=float(os.environ.get('RE','0.0405'))
bE=eu[ec==1]; bv=np.unique(bE)
head=G0.node('head'); RIM={}
for sd in 'LR':
    si=G0.node('eyeSocket.'+sd); S=W[si]; Si=np.linalg.inv(S); Q=tx(Si,Pw); r=np.linalg.norm(Q,axis=1)
    RIM[sd]=bv[np.abs(r[bv]-1.066)<0.003]; rim=Pw[RIM[sd]]
    c=S[:3,3].copy(); fwd=S[:3,2]/np.linalg.norm(S[:3,2])
    for it in range(50):   # gauss-newton: rim points on a sphere of radius RE*1.0
        d=rim-c; L=np.linalg.norm(d,axis=1); Jm=-d/L[:,None]; res=L-RE
        c=c-np.linalg.lstsq(Jm,res,rcond=None)[0]
    if ((rim.mean(0)-c)@fwd)<0: print('fit landed in front!',sd)
    R3=S[:3,:3]/np.linalg.norm(S[:3,:3],axis=0)
    M=np.eye(4); M[:3,:3]=R3*RE; M[:3,3]=c
    Ml=np.linalg.inv(W[head])@M; sc=np.linalg.norm(Ml[:3,:3],axis=0); Rl=Ml[:3,:3]/sc
    from numpy.linalg import det
    # quaternion from Rl
    m=Rl; tr=np.trace(m)
    w=np.sqrt(max(0,1+tr))/2; x=np.sqrt(max(0,1+m[0,0]-m[1,1]-m[2,2]))/2; y=np.sqrt(max(0,1-m[0,0]+m[1,1]-m[2,2]))/2; z=np.sqrt(max(0,1-m[0,0]-m[1,1]+m[2,2]))/2
    x=np.copysign(x,m[2,1]-m[1,2]); y=np.copysign(y,m[0,2]-m[2,0]); z=np.copysign(z,m[1,0]-m[0,1])
    n=g['nodes'][si]; print(sd,'socket centre',np.round(S[:3,3],4),'->',np.round(c,4),'radii',np.round(n['scale'],4),'->',np.round(sc,4), 'rim fit err mm',np.round(1000*np.abs(np.linalg.norm(rim-c,axis=1)-RE).max(),1))
    n['translation']=Ml[:3,3].tolist(); n['rotation']=[float(x),float(y),float(z),float(w)]; n['scale']=sc.tolist()
W=G0.worlds()
fr0=g['nodes'][[i for i,n in enumerate(g['nodes']) if n.get('mesh')==0][0]]['extras']['faceRig']
ls=fr0.get('lookScale',{}); 
if 'eyeball.L' in ls: ls['eyeball.R']=ls['eyeball.L']
mL=g['meshes'][g['nodes'][G0.node('eyeball.L')]['mesh']]; mR=g['meshes'][g['nodes'][G0.node('eyeball.R')]['mesh']]
mR['primitives'][0]['material']=mL['primitives'][0]['material']   # one eye paint for both eyes (same size now)
g['nodes'][G0.node('eyeball.R')]['rotation']=[-g['nodes'][G0.node('eyeball.L')]['rotation'][0]*0+g['nodes'][G0.node('eyeball.L')]['rotation'][0], -g['nodes'][G0.node('eyeball.L')]['rotation'][1]]+g['nodes'][G0.node('eyeball.L')]['rotation'][2:]
g['nodes'][G0.node('eyeball.R')]['extras']['rest']=g['nodes'][G0.node('eyeball.R')]['rotation']
bE=eu[ec==1]; bv=np.unique(bE)
Pn=Pw.copy(); touched=np.zeros(nw,bool); info={}
for sd in 'LR':
    S=W[G0.node('eyeSocket.'+sd)]; Si=np.linalg.inv(S); Q=tx(Si,Pw); r=np.linalg.norm(Q,axis=1); D=Q/r[:,None]
    r0=RIM[sd]; s0=set(r0.tolist()); lv=rings(Tw,nw,r0,3)
    # boundary neighbours among ring0
    nb={v:[] for v in r0}
    for a,b in bE:
        if a in s0 and b in s0: nb[a].append(b); nb[b].append(a)
    Dn=D.copy(); c0=D[r0].mean(0); c0/=np.linalg.norm(c0)
    ext0=np.linalg.norm(D[r0]-c0,axis=1)
    for it in range(25):
        Dt=Dn.copy()
        for v in r0:
            if nb[v]: Dt[v]=0.5*Dn[v]+0.5*np.mean(Dn[nb[v]],0)
        Dt[r0]/=np.linalg.norm(Dt[r0],axis=1,keepdims=True); Dn=Dt
    # undo shrink: keep each point's distance from the opening centre on average
    ext1=np.linalg.norm(Dn[r0]-c0,axis=1); k=ext0.mean()/ext1.mean()
    Dn[r0]=c0+(Dn[r0]-c0)*k; Dn[r0]/=np.linalg.norm(Dn[r0],axis=1,keepdims=True)
    mv=np.degrees(np.arccos(np.clip((Dn[r0]*D[r0]).sum(1),-1,1)))
    Qn=Q.copy(); Qn[r0]=Dn[r0]*R0
    m1=lv==1; Qn[m1]=D[m1]*np.maximum(r[m1],R1)[:,None]
    Pn[r0]=tx(S,Qn[r0]); Pn[m1]=tx(S,Qn[m1]); touched|=(lv>=0)&(lv<=3)
    near=(lv<0)|(lv>=2); ins=near&(r<1.09)&(D[:,2]>-0.3)
    print(sd,'face points inside the eyeball zone pushed out:',int(ins.sum()), 'min r',r[ins].min().round(3) if ins.any() else '-')
    Qn[ins]=D[ins]*1.09; Pn[ins]=tx(S,Qn[ins]); touched|=ins
    el=np.degrees(np.arcsin(Dn[r0][:,1])); ps=np.degrees(np.arctan2(Dn[r0][:,0],Dn[r0][:,2]))
    top=el[np.abs(ps)<8].max(); bot=-el[np.abs(ps)<8].min()
    info[sd]=(top,bot); print(sd,'rim smoothed: moved up to',mv.max().round(1),'deg; top',top.round(1),'bottom',bot.round(1))
# write positions back (all copies of each welded point)
P2=Pn[wid]
# normals: recompute for touched points (area-weighted, welded)
N0=G0.acc(pr['attributes']['NORMAL']).astype(float)
fn=np.cross(Pn[Tw[:,1]]-Pn[Tw[:,0]],Pn[Tw[:,2]]-Pn[Tw[:,0]]); Nw=np.zeros((nw,3))
for k in range(3): np.add.at(Nw,Tw[:,k],fn)
Nw/=np.maximum(np.linalg.norm(Nw,axis=1,keepdims=True),1e-12)
N2=N0.copy(); tv=touched[wid]; N2[tv]=Nw[wid][tv]
pr['attributes']['POSITION']=G0.add(P2.astype(np.float32),5126,'VEC3',34962,True)
pr['attributes']['NORMAL']=G0.add(N2.astype(np.float32),5126,'VEC3',34962)
# lids, lining and old skin lip
import math
def qx(deg): a=math.radians(deg)/2; return [math.sin(a),0.0,0.0,math.cos(a)]
fr=g['nodes'][[i for i,n in enumerate(g['nodes']) if n.get('mesh')==0][0]]['extras']['faceRig']
ctl=fr['nodeControls']; MU=float(__import__('os').environ.get('MU','5'))
for sd in 'LR':
    nm='Left' if sd=='L' else 'Right'; top,bot=info[sd]
    so=G0.node('eyeSocket.'+sd)
    for part in ('eyeLip','socket'):
        i=G0.node(part+'.'+sd); g['nodes'][so]['children'].remove(i)
    up_open=top+MU; lo_open=-(bot+MU); blink=up_open+bot+3
    u=G0.node('lidUpper.'+sd); l=G0.node('lidLower.'+sd)
    g['nodes'][u]['rotation']=qx(-up_open); g['nodes'][u]['extras']['rest']=qx(-up_open); g['nodes'][u]['scale']=[0.995]*3
    g['nodes'][l]['rotation']=qx(-lo_open); g['nodes'][l]['extras']['rest']=qx(-lo_open); g['nodes'][l]['scale']=[0.985]*3
    ctl['eyeBlink'+nm]=[{'node':'lidUpper.'+sd,'axis':[1,0,0],'deg':round(blink,2)},{'node':'lidLower.'+sd,'axis':[1,0,0],'deg':-2}]
    ctl['eyeSquint'+nm]=[{'node':'lidUpper.'+sd,'axis':[1,0,0],'deg':round(MU+0.3*(top+bot),2)},{'node':'lidLower.'+sd,'axis':[1,0,0],'deg':-(MU+0.15*(top+bot))}]
    e=fr['eyeballs'].get(sd) if isinstance(fr.get('eyeballs'),dict) else None
    print(sd,'upper lid open',round(up_open,1),'blink',round(blink,1),'lower open',round(lo_open,1))
fr.setdefault('eyeballs',{})['v6']='skin rolls in to the eyeball (rim radius %.3f), lids tuck under the rim when open'%R0
G0.save(dst)
