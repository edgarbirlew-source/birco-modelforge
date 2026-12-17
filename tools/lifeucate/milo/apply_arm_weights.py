import sys;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)));from load import *
from scipy.spatial import cKDTree
src,npz,dst=sys.argv[1:4]
g,B,P,J,Wt,I,acc=load(src); names=[g['nodes'][j]['name'] for j in g['skins'][0]['joints']]
z=np.load(npz); bn=list(z['names']); MP=z['MP']; MW=z['MW']
G=np.c_[MP[:,0],MP[:,2],-MP[:,1]]  # blender -> gltf
d,k=cKDTree(G).query(P); print('match max dist',d.max())
H=np.zeros((len(P),17)); 
for i,n in enumerate(bn): H[:,names.index(n)]=MW[k,i]
O=np.zeros((len(P),17)); np.add.at(O,(np.repeat(np.arange(len(P)),4),J.ravel()),Wt.ravel())
armj=[names.index(n) for n in names if n.startswith(('upperarm','forearm','hand'))]
am=np.maximum(O[:,armj].sum(1),H[:,armj].sum(1))
from frame import Frame
fr=Frame(g,P); y=fr.to_milo(P)[:,1]  # Milo frame (identity for Milo)
sel=(am>0.02)&(y<0.31)
# fade out toward the stabilized head band
f=np.clip((0.31-y)/0.04,0,1)*sel
Hn=H/np.maximum(H.sum(1,keepdims=True),1e-9)
N=O*(1-f[:,None])+Hn*f[:,None]
top=np.argsort(-N,1)[:,:4]; tw=np.take_along_axis(N,top,1); tw/=tw.sum(1,keepdims=True)
print('changed',int((f>0).sum()))
b=bytearray(open(src,'rb').read()); n=struct.unpack_from('<I',b,12)[0]; base=28+n
pr=g['meshes'][0]['primitives'][0]['attributes']
def write(ai,arr,dt):
    a=g['accessors'][ai]; v=g['bufferViews'][a['bufferView']]; off=base+v.get('byteOffset',0)+a.get('byteOffset',0)
    st=v.get('byteStride',0) or arr.shape[1]*np.dtype(dt).itemsize; assert st==arr.shape[1]*np.dtype(dt).itemsize
    raw=arr.astype(dt).tobytes(); b[off:off+len(raw)]=raw
write(pr['JOINTS_0'],top,np.uint8); write(pr['WEIGHTS_0'],tw,np.float32)
open(dst,'wb').write(b)
