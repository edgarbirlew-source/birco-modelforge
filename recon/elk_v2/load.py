import json,struct,numpy as np
from PIL import Image
import io
def load(path):
    b=open(path,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); bin_=b[20+n+8:]
    def acc(i):
        a=j['accessors'][i]; bv=j['bufferViews'][a['bufferView']]; dt={5126:np.float32,5125:np.uint32,5123:np.uint16}[a['componentType']]
        k={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]; o=bv.get('byteOffset',0)+a.get('byteOffset',0)
        return np.frombuffer(bin_,dt,a['count']*k,o).reshape(-1,k) if k>1 else np.frombuffer(bin_,dt,a['count'],o)
    p=j['meshes'][0]['primitives'][0]
    P=acc(p['attributes']['POSITION']).astype(np.float64); UV=acc(p['attributes']['TEXCOORD_0']).astype(np.float64); F=acc(p['indices']).reshape(-1,3).astype(np.int64)
    im=j['images'][0]; bv=j['bufferViews'][im['bufferView']]; tex=Image.open(io.BytesIO(bin_[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']])).convert('RGB')
    node=[nd for nd in j['nodes'] if nd.get('name')=='mf_real_size']
    return P,UV,F,tex,(node[0] if node else None)
def weld(P,F):
    q=np.round(P*1e5).astype(np.int64); _,first,inv=np.unique(q,axis=0,return_index=True,return_inverse=True)
    inv=inv.ravel(); return P[first],inv[F],inv
