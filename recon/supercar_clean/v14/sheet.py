import sys
from PIL import Image
pre, views, out = sys.argv[1], sys.argv[2].split(','), sys.argv[3]
ims=[Image.open(f'{pre}_{v}.png') for v in views]
W,H=ims[0].size; r=(len(ims)+1)//2; S=Image.new('RGB',(W*2,H*r),'white')
for i,im in enumerate(ims): S.paste(im,((i%2)*W,(i//2)*H))
S.resize((W,H*r//2)).save(out)
