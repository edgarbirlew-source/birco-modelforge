# Step 0: sample the base-colour texture at each vertex UV -> MILO_WORK/vcol.npy (RGB 0-255) and hsv.npy (0-1).
import sys,io,os,colorsys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from load import *
from PIL import Image
g,B,P,J,Wt,I,acc=load(sys.argv[1]); W=os.environ.get('MILO_WORK','/tmp/milo'); os.makedirs(W,exist_ok=True)
pr=g['meshes'][0]['primitives'][0]; uv=acc(pr['attributes']['TEXCOORD_0'])
ti=g['materials'][pr['material']]['pbrMetallicRoughness']['baseColorTexture']['index']; im=g['images'][g['textures'][ti]['source']]
v=g['bufferViews'][im['bufferView']]; a=np.asarray(Image.open(io.BytesIO(B[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGB')).astype(float)
h,w=a.shape[:2]; C=a[np.clip((uv[:,1]%1)*h,0,h-1).astype(int),np.clip((uv[:,0]%1)*w,0,w-1).astype(int)]
np.save(f'{W}/vcol.npy',C); np.save(f'{W}/hsv.npy',np.array([colorsys.rgb_to_hsv(*c) for c in C/255.]))
print('vertex colours',C.shape)
