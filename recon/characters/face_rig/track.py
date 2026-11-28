from lm import *; from PIL import Image; import glob
d=landmarker(video=True)
fs=sorted(glob.glob('../clip/frames/*.jpg')); out={'L':[],'bs':[],'M':[],'ok':[]}; names=None
for i,f in enumerate(fs):
    rgb=np.asarray(Image.open(f).convert('RGB'))
    r=detect(d,rgb,int(i*1000/30))
    if r is None:
        out['ok'].append(0); out['L'].append(np.zeros((478,3))); out['bs'].append(np.zeros(52)); out['M'].append(np.eye(4)); continue
    L,bs,M=r; names=list(bs.keys())
    out['ok'].append(1); out['L'].append(L); out['bs'].append(np.array(list(bs.values()))); out['M'].append(M)
np.savez('../clip/track.npz', L=np.array(out['L']), bs=np.array(out['bs']), M=np.array(out['M']), ok=np.array(out['ok']), names=np.array(names))
print('frames',len(fs),'detected',sum(out['ok']))
