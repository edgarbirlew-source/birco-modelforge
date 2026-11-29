import json,struct,io,numpy as np
def write_glb(path,meshes,root=None,extras=None):
    """meshes: list of dict(name, P, F, N, UV=None, tex=PIL|None, color=(r,g,b,a), rough, metal, normal_tex=None, attrs={"_NAME": float array}, double=False, spec=None). root: dict for a parent node (scale/translation). extras: dict stored as the file's extras (e.g. the mouth hinge for Rig it)."""
    bin_=bytearray(); bvs=[]; accs=[]; j={'asset':{'version':'2.0','generator':'BIRCO ModelForge elk_fix'},'scene':0,'scenes':[{'nodes':[]}],'nodes':[],'meshes':[],'materials':[],'accessors':accs,'bufferViews':bvs,'images':[],'textures':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}]}
    def add(data,target=None):
        while len(bin_)%4: bin_.append(0)
        o=len(bin_); bin_.extend(data); bv={'buffer':0,'byteOffset':o,'byteLength':len(data)}
        if target: bv['target']=target
        bvs.append(bv); return len(bvs)-1
    def acc(a,ct,typ,target,minmax=False):
        a=np.ascontiguousarray(a); i=add(a.tobytes(),target); d={'bufferView':i,'componentType':ct,'count':len(a),'type':typ}
        if minmax: d['min']=a.min(0).tolist(); d['max']=a.max(0).tolist()
        accs.append(d); return len(accs)-1
    def img(im,fmt='JPEG'):
        b=io.BytesIO(); im.save(b,fmt,quality=92) if fmt=='JPEG' else im.save(b,fmt); i=add(b.getvalue())
        j['images'].append({'bufferView':i,'mimeType':'image/jpeg' if fmt=='JPEG' else 'image/png'}); j['textures'].append({'sampler':0,'source':len(j['images'])-1}); return len(j['textures'])-1
    kids=[]
    for m in meshes:
        at={'POSITION':acc(m['P'].astype(np.float32),5126,'VEC3',34962,True),'NORMAL':acc(m['N'].astype(np.float32),5126,'VEC3',34962)}
        for k,v in (m.get('attrs') or {}).items(): at[k]=acc(np.asarray(v,np.float32),5126,'SCALAR',34962)
        mat={'name':m['name'],'pbrMetallicRoughness':{'baseColorFactor':list(m.get('color',(1,1,1,1))),'metallicFactor':m.get('metal',0.0),'roughnessFactor':m.get('rough',0.8)},'doubleSided':bool(m.get('double',False))}
        if m.get('UV') is not None:
            at['TEXCOORD_0']=acc(m['UV'].astype(np.float32),5126,'VEC2',34962)
            if m.get('tex') is not None: mat['pbrMetallicRoughness']['baseColorTexture']={'index':img(m['tex'])}
            if m.get('mr_tex') is not None: mat['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':img(m['mr_tex'])}; mat['pbrMetallicRoughness']['roughnessFactor']=1.0
            if m.get('normal_tex') is not None: mat['normalTexture']={'index':img(m['normal_tex'],'JPEG'),'scale':m.get('normal_scale',1.0)}
        if m.get('spec') is not None:   # KHR_materials_specular: 0 = no shine at all (inside of a mouth stays dark under bright light)
            mat['extensions']={'KHR_materials_specular':{'specularFactor':float(m['spec'])}}; j.setdefault('extensionsUsed',[]).append('KHR_materials_specular') if 'KHR_materials_specular' not in j.get('extensionsUsed',[]) else None
        j['materials'].append(mat)
        ind=acc(m['F'].astype(np.uint32).ravel(),5125,'SCALAR',34963)
        j['meshes'].append({'name':m['name'],'primitives':[{'attributes':at,'indices':ind,'material':len(j['materials'])-1}]})
        j['nodes'].append({'name':m['name'],'mesh':len(j['meshes'])-1}); kids.append(len(j['nodes'])-1)
    if root: j['nodes'].append(dict(root,children=kids)); j['scenes'][0]['nodes']=[len(j['nodes'])-1]
    else: j['scenes'][0]['nodes']=kids
    if extras: j['extras']=extras
    while len(bin_)%4: bin_.append(0)
    j['buffers']=[{'byteLength':len(bin_)}]
    js=json.dumps(j).encode(); js+=b' '*((4-len(js)%4)%4)
    out=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(bin_))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(bin_),0x004E4942)+bytes(bin_)
    with open(path, 'wb') as output:
        output.write(out)
    return len(out)
