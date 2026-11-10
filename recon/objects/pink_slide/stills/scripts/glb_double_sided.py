# Make every material in a GLB double-sided (the slide scans are open shells; one-sided faces vanish from behind).
import json,struct,sys
f=sys.argv[1]; b=open(f,'rb').read()
L=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+L]); rest=b[20+L:]
mats=j.setdefault('materials',[])
for m in mats: m['doubleSided']=True
for mesh in j['meshes']:
    for p in mesh['primitives']:
        if p.get('material') is None:
            mats.append({'name':'scan_colour','doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':[1,1,1,1],'metallicFactor':0.0,'roughnessFactor':0.8}}); p['material']=len(mats)-1
s=json.dumps(j,separators=(',',':')).encode(); s+=b' '*((4-len(s)%4)%4)
out=struct.pack('<III',0x46546C67,2,12+8+len(s)+len(rest))+struct.pack('<I',len(s))+b'JSON'+s+rest
open(f,'wb').write(out); print(f,[(m['name'],m['doubleSided']) for m in mats])
