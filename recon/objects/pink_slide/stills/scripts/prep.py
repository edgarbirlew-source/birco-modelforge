import cv2,glob,os,sys,json
from PIL import Image, ImageOps
src="/mnt/user-data/uploads/Test Pictures/Pink Croc Slide"; S=sys.argv[1]
fs=sorted(glob.glob(src+'/*.jpg'))
for i,f in enumerate(fs):
    im=ImageOps.exif_transpose(Image.open(f)).convert('RGB')
    w,h=im.size; im=im.resize((w//2,h//2),Image.LANCZOS)
    im.save(f'{S}/img/P{i:02d}.jpg',quality=95)
json.dump({f'P{i:02d}.jpg':os.path.basename(f) for i,f in enumerate(fs)},open(S+'/names.json','w'),indent=1)
