# Closet items for Milo: bald scalp (hair layer) and bare chest (top layer), each its own GLB on the same rig.
import sys;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)));from load import *
src,outdir=sys.argv[1:3]
g,B,P,J,Wt,I,acc=load(src)
def part(name):
    m=[k for k,me in enumerate(g['meshes']) if me['name']==name][0]
    return acc(g['meshes'][m]['primitives'][0]['indices']).reshape(-1,3)
def vnormals(V,T):
    N=np.zeros_like(V); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    for k in range(3): np.add.at(N,T[:,k],fn)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def write(path,T,V,color,name,rough=0.7):
    used=np.unique(T); remap=-np.ones(len(V),int); remap[used]=np.arange(len(used)); TT=remap[T]
    VV=V[used].astype(np.float32); NN=vnormals(VV,TT).astype(np.float32); JJ=J[used].astype(np.uint8); WW=Wt[used].astype(np.float32)
    ib=g['accessors'][g['skins'][0]['inverseBindMatrices']]; ibm=acc(g['skins'][0]['inverseBindMatrices']).astype(np.float32)
    blobs=[VV.tobytes(),NN.tobytes(),JJ.tobytes(),WW.tobytes(),TT.astype(np.uint32).tobytes(),ibm.tobytes()]
    views=[];off=0;data=b''
    for bl in blobs:
        views.append({'buffer':0,'byteOffset':off,'byteLength':len(bl)}); data+=bl+b'\0'*((-len(bl))%4); off=len(data)
    accs=[{'bufferView':0,'componentType':5126,'count':len(VV),'type':'VEC3','min':VV.min(0).tolist(),'max':VV.max(0).tolist()},
          {'bufferView':1,'componentType':5126,'count':len(VV),'type':'VEC3'},
          {'bufferView':2,'componentType':5121,'count':len(VV),'type':'VEC4'},
          {'bufferView':3,'componentType':5126,'count':len(VV),'type':'VEC4'},
          {'bufferView':4,'componentType':5125,'count':TT.size,'type':'SCALAR'},
          {'bufferView':5,'componentType':5126,'count':len(ibm),'type':'MAT4'}]
    nodes=json.loads(json.dumps([n for n in g['nodes'][:19]]))
    for n in nodes: n.pop('extras',None)
    nodes[0]={'name':'model'}
    layer,opt=name.split('__')
    nodes.append({'name':name,'mesh':0,'skin':0,'extras':{'mf_layer':layer,'mf_option':opt}})
    gg={'asset':{'version':'2.0','generator':'ModelForge milo closet'},'scene':0,'scenes':[{'nodes':[1,19]}],'nodes':nodes,
        'skins':[{'name':'rig','skeleton':1,'joints':g['skins'][0]['joints'],'inverseBindMatrices':5}],
        'meshes':[{'name':name,'primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'JOINTS_0':2,'WEIGHTS_0':3},'indices':4,'material':0}]}],
        'materials':[{'name':name,'pbrMetallicRoughness':{'baseColorFactor':color,'metallicFactor':0,'roughnessFactor':rough}}],
        'accessors':accs,'bufferViews':views,'buffers':[{'byteLength':len(data)}]}
    j=json.dumps(gg,separators=(',',':')).encode(); j+=b' '*((-len(j))%4)
    open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(data))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(data),0x004E4942)+data)
    print(path,len(TT),'tris')
srgb=lambda c:[(v/255)**2.2 for v in c]+[1.0]
# bald: hair pulled onto a fitted skull ellipsoid
Th=part('hair'); hv=np.unique(Th)
body=part('body'); bv=np.unique(body)
C=np.load(__import__('os').path.join(__import__('os').environ.get('MILO_WORK','/tmp/milo'),'vcol.npy')); x,y,z=P.T
from frame import Frame
fr=Frame(g,P); Q=fr.to_milo(P)  # skull fitted in Milo frame, mapped back
c0=np.array([0.005,0.555,-0.005]); rx,ry,rz=0.207,0.225,0.218
print('skull',c0,rx,ry,rz)
V=P.copy(); dv=Q[hv]-c0; e=np.sqrt((dv[:,0]/rx)**2+(dv[:,1]/ry)**2+(dv[:,2]/rz)**2)
s=np.minimum(1.0,1.0/np.maximum(e,1e-6)); V[hv]=fr.from_milo((c0+dv*s[:,None]).astype(P.dtype)) if not fr.off else c0+dv*s[:,None]
write(f'{outdir}/hair__bald.glb',Th,V,srgb((70,45,35)),'hair__bald',0.9)
# bare chest: tank pulled 1.5 mm inward, skin colour
Tt=part('top'); tv=np.unique(Tt); N=vnormals(P,Tt); V=P.copy(); V[tv]-=N[tv]*0.0015
write(f'{outdir}/top__bare.glb',Tt,V,srgb((236,170,125)),'top__bare',0.6)
