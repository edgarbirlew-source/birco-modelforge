# Split Milo's fused mesh into swappable layers (body, hair, top, bottoms) on the same skeleton.
import sys;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)));from load import *
import scipy.sparse as sp
src,dst=sys.argv[1:3]
g,B,P,J,Wt,I,acc=load(src); C=np.load(__import__('os').path.join(__import__('os').environ.get('MILO_WORK','/tmp/milo'),'vcol.npy')); T=I.reshape(-1,3)
T=T[~((T[:,0]==T[:,1])&(T[:,1]==T[:,2]))]  # drop collapsed tris
from frame import Frame
r,gg,b=C.T; mx=C.max(1); Q=Frame(g,P).to_milo(P); x,y,z=Q.T  # thresholds below are in Milo frame
hsv=np.load(__import__('os').path.join(__import__('os').environ.get('MILO_WORK','/tmp/milo'),'hsv.npy')); H,S,Vv=hsv.T
cls=np.zeros(len(P),int)
cls[(S<0.28)&(Vv>0.45)&(y>-0.14)&(y<0.36)&(np.abs(x)<0.2)]=1          # top
cls[(H>0.11)&(H<0.26)&(Vv<0.5)&(y<0.0)&(y>-0.42)]=2                    # bottoms
dark=(H<0.055)&(Vv<0.5)&(S>0.25)
face=(np.abs(x)<0.15)&(y<0.648)&(z>0.11)
cls[dark&(y>0.42)&~face]=3                                             # hair
if __import__('os').environ.get('LIFEUCATE_HAIR')=='nonskin':  # any hair or headwear colour (grey, red, hijab, turban)
    cls[(y>0.42)&~face&~((H>0.02)&(H<0.11)&(S>0.2)&(Vv>0.35))&(cls==0)]=3
skinhue=(H>0.035)&(H<0.11)&(S>0.28)&(Vv>0.55)
cls[(y>0.66)&~skinhue&(cls==0)]=3
c0=np.array([0.005,0.555,-0.005]); rad=np.array([0.207,0.225,0.218]); ell=np.sqrt((((Q-c0)/rad)**2).sum(1))
cls[(cls==0)&(y>0.6)&((ell>1.06)|((y>0.66)&(z<0.15)))&~((np.abs(x)>0.17)&(y<0.66))]=3
tc=np.array([np.bincount(c,minlength=4).argmax() for c in cls[T]])
# smooth triangle labels over shared edges (welded by position)
key=np.round(P*2e4).astype(np.int64); _,wid=np.unique(key,axis=0,return_inverse=True); wid=wid.ravel()
WT=wid[T]; nt=len(T)
e=np.r_[np.sort(WT[:,[0,1]],1),np.sort(WT[:,[1,2]],1),np.sort(WT[:,[2,0]],1)]; tid=np.r_[np.arange(nt)]*1
tid=np.r_[np.arange(nt),np.arange(nt),np.arange(nt)]
ek=e[:,0]*10**7+e[:,1]; o=np.argsort(ek); ek=ek[o]; tid=tid[o]
same=ek[1:]==ek[:-1]; a=tid[1:][same]; bb=tid[:-1][same]
A=sp.csr_matrix((np.ones(2*len(a)),(np.r_[a,bb],np.r_[bb,a])),shape=(nt,nt))
for _ in range(4):
    oh=np.eye(4)[tc]; tc=(A@oh+oh*1.5).argmax(1)
names=['body','top','bottoms','hair']
for k in range(4): print(names[k],(tc==k).sum())
# build parts
pr=g['meshes'][0]['primitives'][0]; extra=bytearray()
bin0=B; blen=len(bin0)+((-len(bin0))%4)
nodes_new=[]
meshnode=[i for i,n in enumerate(g['nodes']) if n.get('mesh')==0][0]
labels={'body':('base','Milo (skin)'),'top':('tank','Cream tank top'),'bottoms':('shorts','Olive shorts'),'hair':('curls','Brown curls')}
labels.update({k:tuple(v) for k,v in json.loads(__import__('os').environ.get('LIFEUCATE_LABELS','{}')).items()})
g['meshes']=[]
for k,nm in enumerate(names):
    tri=T[tc==k].astype(np.uint32).ravel(); data=tri.tobytes()
    off=blen+len(extra); extra+=data+b'\0'*((-len(data))%4)
    g['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(data),'target':34963})
    g['accessors'].append({'bufferView':len(g['bufferViews'])-1,'componentType':5125,'count':len(tri),'type':'SCALAR'})
    p=dict(pr); p['indices']=len(g['accessors'])-1
    g['meshes'].append({'name':nm,'primitives':[p]})
    opt,lab=labels[nm]
    node={'name':f'{nm}__{opt}','mesh':k,'skin':0,'extras':{'mf_layer':nm,'mf_option':opt,'mf_label':lab,'mf_default':True}}
    if k==0: g['nodes'][meshnode].update(node); g['nodes'][meshnode].pop('translation',None)
    else: g['nodes'].append(node); g['scenes'][0]['nodes'].append(len(g['nodes'])-1)
binb=bytes(bin0)+b'\0'*((-len(bin0))%4)+bytes(extra)
g['buffers'][0]['byteLength']=len(binb)
g['scenes'][0].setdefault('extras',{})['layers']=names
j=json.dumps(g,separators=(',',':')).encode(); j+=b' '*((-len(j))%4)
open(dst,'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(binb))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(binb),0x004E4942)+binb)
