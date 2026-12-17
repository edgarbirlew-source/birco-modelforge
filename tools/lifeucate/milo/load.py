import json,struct,numpy as np
def load(p):
    b=open(p,'rb').read(); n=struct.unpack_from('<I',b,12)[0]; g=json.loads(b[20:20+n]); B=b[28+n:]
    def acc(i):
        a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]
        ct={5126:np.float32,5121:np.uint8,5123:np.uint16,5125:np.uint32}[a['componentType']]
        k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        off=v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride',0)
        it=np.dtype(ct).itemsize
        if st and st!=k*it:
            raw=np.frombuffer(B,np.uint8,count=st*a['count'],offset=off).reshape(-1,st)[:,:k*it].copy()
            return raw.view(ct).reshape(a['count'],k)
        return np.frombuffer(B,ct,count=a['count']*k,offset=off).reshape(a['count'],k) if k>1 else np.frombuffer(B,ct,count=a['count'],offset=off)
    pr=g['meshes'][0]['primitives'][0]; at=pr['attributes']
    return g,B,acc(at['POSITION']),acc(at['JOINTS_0']),acc(at['WEIGHTS_0']),acc(pr['indices']),acc
def joint_world(g):
    W={}
    def rec(i,p):
        t=np.array(g['nodes'][i].get('translation',[0,0,0]));W[i]=p+t
        for c in g['nodes'][i].get('children',[]): rec(c,W[i])
    rec(1,np.zeros(3)); return W
