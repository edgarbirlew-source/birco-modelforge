import numpy as np, json, struct
class GLB:
    def __init__(s): s.bin=bytearray(); s.j={'asset':{'version':'2.0','generator':'ModelForge face rig'},'buffers':[],'bufferViews':[],'accessors':[],'meshes':[],'nodes':[],'materials':[],'textures':[],'images':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}],'scenes':[{'nodes':[]}],'scene':0,'animations':[]}
    def _view(s,data,target=None):
        while len(s.bin)%4: s.bin.append(0)
        off=len(s.bin); s.bin+=data; v={'buffer':0,'byteOffset':off,'byteLength':len(data)}
        if target: v['target']={'ARRAY_BUFFER':34962,'ELEMENT_ARRAY_BUFFER':34963}[target]
        s.j['bufferViews'].append(v); return len(s.j['bufferViews'])-1
    def acc(s,a,kind,target=None,minmax=False,ctype=None):
        a=np.ascontiguousarray(a)
        if ctype is None: ctype=5126 if a.dtype.kind=='f' else 5125
        a=a.astype(np.float32 if ctype==5126 else (np.uint32 if ctype==5125 else np.uint16))
        cnt=a.shape[0]; bv=s._view(a.tobytes(),target)
        d={'bufferView':bv,'componentType':ctype,'count':int(cnt),'type':kind}
        if minmax:
            r=a.reshape(cnt,-1); d['min']=[float(x) for x in r.min(0)]; d['max']=[float(x) for x in r.max(0)]
        s.j['accessors'].append(d); return len(s.j['accessors'])-1
    def image(s,jpgbytes,mime='image/jpeg'):
        bv=s._view(jpgbytes); s.j['images'].append({'bufferView':bv,'mimeType':mime}); s.j['textures'].append({'source':len(s.j['images'])-1,'sampler':0}); return len(s.j['textures'])-1
    def material(s,name,color=(1,1,1,1),tex=None,rough=0.8,metal=0.0,double=False):
        m={'name':name,'pbrMetallicRoughness':{'baseColorFactor':list(map(float,color)),'metallicFactor':metal,'roughnessFactor':rough}}
        if tex is not None: m['pbrMetallicRoughness']['baseColorTexture']={'index':tex}
        if double: m['doubleSided']=True
        s.j['materials'].append(m); return len(s.j['materials'])-1
    def mesh(s,name,V,F,N=None,UV=None,mat=None,targets=None,target_names=None,COL=None):
        at={'POSITION':s.acc(V,'VEC3','ARRAY_BUFFER',True)}
        if N is not None: at['NORMAL']=s.acc(N,'VEC3','ARRAY_BUFFER')
        if UV is not None: at['TEXCOORD_0']=s.acc(UV,'VEC2','ARRAY_BUFFER')
        if COL is not None: at['COLOR_0']=s.acc(COL,'VEC3','ARRAY_BUFFER')
        p={'attributes':at,'indices':s.acc(np.asarray(F).reshape(-1),'SCALAR','ELEMENT_ARRAY_BUFFER',ctype=5125),'mode':4}
        if mat is not None: p['material']=mat
        m={'name':name,'primitives':[p]}
        if targets:
            p['targets']=[]
            for t in targets:
                tt={'POSITION':s.acc(t['POSITION'],'VEC3','ARRAY_BUFFER',True)}
                if 'NORMAL' in t: tt['NORMAL']=s.acc(t['NORMAL'],'VEC3','ARRAY_BUFFER')
                p['targets'].append(tt)
            m['weights']=[0.0]*len(targets); m['extras']={'targetNames':list(target_names)}
        s.j['meshes'].append(m); return len(s.j['meshes'])-1
    def node(s,name,mesh=None,children=None,t=None,r=None,root=False,extras=None):
        n={'name':name}
        if mesh is not None: n['mesh']=mesh
        if children: n['children']=children
        if t is not None: n['translation']=[float(x) for x in t]
        if r is not None: n['rotation']=[float(x) for x in r]
        if extras: n['extras']=extras
        s.j['nodes'].append(n); i=len(s.j['nodes'])-1
        if root: s.j['scenes'][0]['nodes'].append(i)
        return i
    def animation(s,name,channels):
        # channels: list of (node, path, times, values(flat ok), interp)
        a={'name':name,'channels':[],'samplers':[]}; cache={}
        for node,path,times,vals,interp in channels:
            key=(id(times),id(vals),path)
            if key not in cache:
                ti=s.acc(np.asarray(times,np.float32),'SCALAR',None,True)
                kind={'weights':'SCALAR','rotation':'VEC4','translation':'VEC3'}[path]
                vi=s.acc(np.asarray(vals,np.float32).reshape(-1,{'SCALAR':1,'VEC4':4,'VEC3':3}[kind]) if kind!='SCALAR' else np.asarray(vals,np.float32).reshape(-1),kind)
                a['samplers'].append({'input':ti,'output':vi,'interpolation':interp}); cache[key]=len(a['samplers'])-1
            a['channels'].append({'sampler':cache[key],'target':{'node':node,'path':path}})
        s.j['animations'].append(a)
    def save(s,path):
        if not s.j['animations']: del s.j['animations']
        while len(s.bin)%4: s.bin.append(0)
        s.j['buffers']=[{'byteLength':len(s.bin)}]
        js=json.dumps(s.j,separators=(',',':')).encode();
        while len(js)%4: js+=b' '
        out=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(s.bin))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(s.bin),0x004E4942)+bytes(s.bin)
        open(path,'wb').write(out)
