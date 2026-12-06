# Copy the skeleton (bone node transforms + inverse bind matrices) of rig A into rig B (same bone names).
# Cohen v3 round 5: the body cut lower for a longer neck (CUT_DROP=0.035) shifted Rig it's joints a few mm and the
# arm weights then fused to the torso side; the skeleton of the CUT_DROP=0.015 rig keeps raised arms clean.
# usage: python3 tools/kid_rig_skeleton.py <skeleton_from.glb> <rigged.glb> <out.glb>
import json,struct,sys,numpy as np
def load(f):
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); o=20+n; ln=struct.unpack('<I',b[o:o+4])[0]; B=bytearray(b[o+8:o+8+ln]); return J,B
A,AB=load(sys.argv[1]); J,B=load(sys.argv[2])
an={x.get('name'):x for x in A['nodes']}
bones=set()
for sk in J['skins']:
    for j in sk['joints']: bones.add(J['nodes'][j]['name'])
for x in J['nodes']:
    if x.get('name') in bones or x.get('name','').startswith('socket.') or x.get('name')=='rig_root':
        for k in ('translation','rotation','scale'):
            if k in an[x['name']]: x[k]=an[x['name']][k]
            elif k in x: del x[k]
def accbytes(G,BB,i):
    a=G['accessors'][i]; v=G['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); return o, a['count']*64
for ska,skb in zip(A['skins'],J['skins']):
    na=[A['nodes'][j]['name'] for j in ska['joints']]; nb=[J['nodes'][j]['name'] for j in skb['joints']]; assert na==nb, (na,nb)
    oa,la=accbytes(A,AB,ska['inverseBindMatrices']); ob,lb=accbytes(J,B,skb['inverseBindMatrices']); assert la==lb
    B[ob:ob+lb]=AB[oa:oa+la]
js=json.dumps(J,separators=(',',':')).encode(); js+=b' '*((4-len(js)%4)%4)
while len(B)%4: B.append(0)
out=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(B))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(B),0x004E4942)+bytes(B)
open(sys.argv[3],'wb').write(out); print('ok', len(bones))
