# Bake a uniform scale into a skinned GLB: vertex positions, joint translations, inverse bind matrices and
# translation keys all scale by S, so every viewer and checker sees the sheet height (no scale left on any node).
import sys,os,json,struct;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import numpy as np
src,dst,s=sys.argv[1],sys.argv[2],float(sys.argv[3]); dy=float(sys.argv[4]) if len(sys.argv)>4 else 0.0  # dy: lift after scaling (feet on y=0)
b=bytearray(open(src,'rb').read()); n=struct.unpack_from('<I',b,12)[0]; g=json.loads(b[20:20+n]); base=28+n
def view(ai):
    a=g['accessors'][ai]; v=g['bufferViews'][a['bufferView']]; assert a['componentType']==5126
    k={'VEC3':3,'VEC4':4,'MAT4':16,'SCALAR':1}[a['type']]; st=v.get('byteStride',4*k); assert st==4*k
    off=base+v.get('byteOffset',0)+a.get('byteOffset',0); arr=np.frombuffer(bytes(b[off:off+4*k*a['count']]),np.float32).reshape(a['count'],k).copy()
    return a,off,arr
def put(off,arr): raw=arr.astype(np.float32).tobytes(); b[off:off+len(raw)]=raw
done=set()
for me in g['meshes']:
    for p in me['primitives']:
        ai=p['attributes']['POSITION']
        if ai in done: continue
        done.add(ai); a,off,P=view(ai); P*=s; P[:,1]+=dy; put(off,P); a['min']=P.min(0).tolist(); a['max']=P.max(0).tolist()
for sk in g['skins']:
    a,off,M=view(sk['inverseBindMatrices']); M[:,12:15]*=s; M[:,12:15]-=dy*M[:,4:7]; put(off,M)
    for j in sk['joints']:
        nd=g['nodes'][j]
        if 'translation' in nd: nd['translation']=[t*s for t in nd['translation']]
    kids={c for nd in g['nodes'] for c in nd.get('children',[])}
    par={c:i for i,nd in enumerate(g['nodes']) for c in nd.get('children',[])}
    roots={j for j in sk['joints'] if par.get(j) not in sk['joints']}
    for j in roots:
        t=g['nodes'][j].setdefault('translation',[0,0,0]); t[1]+=dy
for an in g.get('animations',[]):
    for ch in an['channels']:
        if ch['target']['path']=='translation':
            ai=an['samplers'][ch['sampler']]['output']
            if ai in done: continue
            done.add(ai); a,off,V=view(ai); V*=s
            if ch['target']['node'] in roots: V[:,1]+=dy
            put(off,V)
            if 'min' in a: a['min']=V.min(0).tolist(); a['max']=V.max(0).tolist()
for nd in g['nodes']: nd.pop('scale',None) if nd.get('scale')==[1,1,1] else None
P_all=[g['accessors'][i]['max'][1]-g['accessors'][i]['min'][1] for i in done if g['accessors'][i]['type']=='VEC3' and 'max' in g['accessors'][i]]
g['scenes'][0].setdefault('extras',{})['height_m']=round(max(P_all),4)
j=json.dumps(g,separators=(',',':')).encode(); j+=b' '*((-len(j))%4)
rest=bytes(b[20+n:])
open(dst,'wb').write(struct.pack('<III',0x46546C67,2,12+8+len(j)+len(rest))+struct.pack('<II',len(j),0x4E4F534A)+j+rest)
print('scaled by',round(s,6),'height',g['scenes'][0]['extras']['height_m'])
