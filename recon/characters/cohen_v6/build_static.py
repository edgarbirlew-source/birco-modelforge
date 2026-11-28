# static parts GLB in A-pose, textured skin + black sneakers; also writes joints for the rig
import sys; sys.path.insert(0,'/tmp/claude-0/cohen/src')
import os; os.environ['MESH']='/tmp/claude-0/cohen/v4/skin.glb'
from common import *
import trimesh, json
from PIL import Image
D='/tmp/claude-0/cohen/v4/'
TEX=sys.argv[1]; OUT=sys.argv[2]; APOSE=float(sys.argv[3]) if len(sys.argv)>3 else 35.0
g,v,T=load_mesh(); f=np.asarray(g.faces)
pid=np.load(D+'skin_partid.npy'); assert len(pid)==len(f)
Z=np.load('/tmp/claude-0/cohen/work/uv.npz'); vmap,ind,uvs=Z['vmap'],Z['ind'],Z['uvs']
names=['body','sleeve.R','sleeve.L','hand.R','hand.L']   # .R here = +x (Cohen's LEFT); renamed below
anat={'body':'body','sleeve.R':'sleeve_L','sleeve.L':'sleeve_R','hand.R':'hand_L','hand.L':'hand_R'}
Jo=json.load(open(D+'joints_arm.json'))
piv={'+':np.array([0.154,1.149,-0.030]),'-':np.array([-0.154,1.149,-0.030])}
def rotz(a):
    c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1.0]])
R={'+':rotz(np.radians(APOSE)),'-':rotz(np.radians(-APOSE))}
img=Image.open(TEX).convert('RGB')
skinmat=trimesh.visual.material.PBRMaterial(name='cohen_skin',baseColorTexture=img,metallicFactor=0.0,roughnessFactor=0.85)
sc=trimesh.Scene()
VV=v[vmap]
for i,n in enumerate(names):
    if n.startswith('hand') and os.environ.get('NEWHANDS'): continue
    fi=np.nonzero(pid==i)[0]; F=ind[fi]; used=np.unique(F); rm=-np.ones(len(VV),int); rm[used]=np.arange(len(used))
    P=VV[used].copy(); UV=uvs[used].copy(); UV[:,1]=1-UV[:,1]
    if n!='body':
        sd='+' if P[:,0].mean()>0 else '-'
        P=(P-piv[sd])@R[sd].T+piv[sd]
    m=trimesh.Trimesh(P,rm[F],process=False,visual=trimesh.visual.TextureVisuals(uv=UV,material=skinmat))
    sc.add_geometry(m,geom_name=anat[n],node_name=anat[n])
if os.environ.get('NEWHANDS'):
    for side,sd in (('L','+'),('R','-')):
        z=np.load(os.environ.get('HANDDIR','/tmp/claude-0/cohen/v5/')+'hand_%s.npz'%side); P=(z['v']-piv[sd])@R[sd].T+piv[sd]
        c=np.clip(z['col'],0,1)**2.2; rgba=np.concatenate([c*255,np.full((len(c),1),255)],1).astype(np.uint8)
        m=trimesh.Trimesh(P,z['f'],process=False,vertex_colors=rgba)
        sc.add_geometry(m,geom_name='hand_'+side,node_name='hand_'+side)
for k,col,rough in (('upper',(16,16,18),0.6),('sole',(34,34,36),0.8)):
    m=trimesh.load(D+'p_shoe_%s.ply'%k,process=False)
    mat=trimesh.visual.material.PBRMaterial(name='shoe_'+k,baseColorFactor=[c/255 for c in col]+[1.0],metallicFactor=0.0,roughnessFactor=rough)
    m.visual=trimesh.visual.TextureVisuals(material=mat)
    sc.add_geometry(m,geom_name='shoe_'+k,node_name='shoe_'+k)
sc.export(OUT)
# joints (glTF coords), arms A-posed
J={}
for sd,an in (('+','L'),('-','R')):
    key='R' if sd=='+' else 'L'   # joints_arm.json used R for +x
    sh=piv[sd]; el=np.array(Jo['elbow.'+key]); wr=np.array(Jo['wrist.'+key])
    el=(el-sh)@R[sd].T+sh; wr=(wr-sh)@R[sd].T+sh
    tip=wr+(wr-el)/np.linalg.norm(wr-el)*0.09
    J['upperarm.'+an]=[sh.tolist(),el.tolist()]; J['forearm.'+an]=[el.tolist(),wr.tolist()]; J['hand.'+an]=[wr.tolist(),tip.tolist()]
J['hips']=[[0,0.72,-0.02],[0,0.85,-0.02]]; J['spine']=[[0,0.85,-0.02],[0,1.0,-0.02]]; J['chest']=[[0,1.0,-0.02],[0,1.18,-0.03]]
J['neck']=[[0,1.18,-0.03],[0,1.26,-0.03]]; J['head']=[[0,1.26,-0.03],[0,1.50,-0.02]]
for an,sx,kn,ank,toe in (('L',1,(0.108,0.41,-0.025),(0.150,0.085,-0.044),(0.176,0.025,0.104)),('R',-1,(-0.103,0.41,-0.025),(-0.140,0.085,-0.050),(-0.166,0.025,0.098))):
    J['thigh.'+an]=[[sx*0.085,0.72,-0.02],list(kn)]; J['shin.'+an]=[list(kn),list(ank)]; J['foot.'+an]=[list(ank),list(toe)]
if os.environ.get('NEWHANDS'):
    FJ=json.load(open(os.environ.get('HANDDIR','/tmp/claude-0/cohen/v5/')+'finger_joints.json'))
    for side,sd in (('L','+'),('R','-')):
        for k,(a,b) in FJ[side].items():
            J[k+'.'+side]=[((np.array(a)-piv[sd])@R[sd].T+piv[sd]).tolist(),((np.array(b)-piv[sd])@R[sd].T+piv[sd]).tolist()]
json.dump(J,open(os.environ.get('JOUT',D+'rig/joints.json'),'w'),indent=1)
print('static parts',[ (k,len(x.faces)) for k,x in sc.geometry.items()], 'total',sum(len(x.faces) for x in sc.geometry.values()))
