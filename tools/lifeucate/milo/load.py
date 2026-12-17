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
def repack(g,BIN):
    """drop accessors and buffer views nothing uses any more (tools that replace data append the new copy); returns the new BIN"""
    import json as _j
    used_a=set()
    def walk(o):
        if isinstance(o,dict):
            for k,v in o.items():
                if k in('POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1','COLOR_0','JOINTS_0','WEIGHTS_0','TANGENT','indices','input','output','inverseBindMatrices') and isinstance(v,int): used_a.add(v)
                else: walk(v)
        elif isinstance(o,list):
            for v in o: walk(v)
    walk(g.get('meshes',[])); walk(g.get('animations',[])); walk(g.get('skins',[]))
    amap={o:i for i,o in enumerate(sorted(used_a))}; acc=[g['accessors'][o] for o in sorted(used_a)]
    used_v=set()
    for a in acc:
        if 'bufferView' in a: used_v.add(a['bufferView'])
        sp=a.get('sparse')
        if sp: used_v.add(sp['indices']['bufferView']); used_v.add(sp['values']['bufferView'])
    for im in g.get('images',[]):
        if 'bufferView' in im: used_v.add(im['bufferView'])
    vmap={}; nb=bytearray(); views=[]
    for o in sorted(used_v):
        v=dict(g['bufferViews'][o]); nb+=b'\0'*((-len(nb))%4); s=v.get('byteOffset',0); raw=BIN[s:s+v['byteLength']]
        v['byteOffset']=len(nb); nb+=raw; vmap[o]=len(views); views.append(v)
    for a in acc:
        if 'bufferView' in a: a['bufferView']=vmap[a['bufferView']]
        sp=a.get('sparse')
        if sp: sp['indices']['bufferView']=vmap[sp['indices']['bufferView']]; sp['values']['bufferView']=vmap[sp['values']['bufferView']]
    for im in g.get('images',[]):
        if 'bufferView' in im: im['bufferView']=vmap[im['bufferView']]
    def remap(o):
        if isinstance(o,dict):
            for k,v in list(o.items()):
                if k in('POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1','COLOR_0','JOINTS_0','WEIGHTS_0','TANGENT','indices','input','output','inverseBindMatrices') and isinstance(v,int): o[k]=amap[v]
                else: remap(v)
        elif isinstance(o,list):
            for v in o: remap(v)
    remap(g.get('meshes',[])); remap(g.get('animations',[])); remap(g.get('skins',[]))
    g['accessors']=acc; g['bufferViews']=views; g['buffers'][0]['byteLength']=len(nb); return nb
