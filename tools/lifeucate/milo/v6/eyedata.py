import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); from gl import *
def setup(path):
    G0=G(path); g=G0.g; W=G0.worlds(); pr=G0.prim(0)
    P=G0.acc(pr['attributes']['POSITION']).astype(float); T=G0.acc(pr['indices']).reshape(-1,3).astype(np.int64)
    key=np.round(P*2e4).astype(np.int64); _,wid=np.unique(key,axis=0,return_inverse=True); wid=wid.ravel(); nw=wid.max()+1
    Tw=wid[T]; E=np.sort(np.vstack([Tw[:,[0,1]],Tw[:,[1,2]],Tw[:,[2,0]]]),1); E=E[E[:,0]!=E[:,1]]
    eu,ec=np.unique(E,axis=0,return_counts=True)
    Pw=np.zeros((nw,3)); Pw[wid]=P
    # body node world (skin: positions in bind space = world of mesh? assume body node identity)
    return G0,g,W,pr,P,T,wid,nw,Tw,eu,ec,Pw
def loops(edges):
    from collections import defaultdict
    adj=defaultdict(list)
    for a,b in edges: adj[a].append(b); adj[b].append(a)
    seen=set(); out=[]
    for s in adj:
        if s in seen: continue
        L=[s]; seen.add(s); prev=None; cur=s
        while True:
            nx=[n for n in adj[cur] if n!=prev and n not in seen]
            if not nx: break
            prev,cur=cur,nx[0]; L.append(cur); seen.add(cur)
        out.append(L)
    return out
if __name__=='__main__':
    G0,g,W,pr,P,T,wid,nw,Tw,eu,ec,Pw=setup(sys.argv[1])
    bnode=[i for i,n in enumerate(g['nodes']) if n.get('mesh')==0][0]; print('body node',g['nodes'][bnode].get('name'),np.round(W[bnode],3).tolist()[0:3])
    bl=loops(eu[ec==1])
    for sd in 'LR':
        S=W[G0.node('eyeSocket.'+sd)]; Si=np.linalg.inv(S)
        for L in bl:
            Q=tx(Si,Pw[L]); r=np.linalg.norm(Q,axis=1)
            if r.mean()<1.6 and len(L)>10:
                d=Q/r[:,None]; el=np.degrees(np.arcsin(d[:,1])); ps=np.degrees(np.arctan2(d[:,0],d[:,2]))
                print(sd,'loop',len(L),'r',r.min().round(3),r.mean().round(3),r.max().round(3),'el',el.min().round(1),el.max().round(1),'psi',ps.min().round(1),ps.max().round(1))
def rings(Tw,nw,ring0,n=4):
    import numpy as np
    E=np.vstack([Tw[:,[0,1]],Tw[:,[1,2]],Tw[:,[2,0]]])
    lvl=np.full(nw,-1); lvl[ring0]=0
    for k in range(1,n+1):
        m=(lvl[E[:,0]]==k-1)&(lvl[E[:,1]]<0); lvl[E[m,1]]=k
        m=(lvl[E[:,1]]==k-1)&(lvl[E[:,0]]<0); lvl[E[m,0]]=k
    return lvl
