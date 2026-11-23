import sys
from PIL import Image
pre,n,out=sys.argv[1],int(sys.argv[2]),sys.argv[3]
ims=[Image.open(f'{pre}_{i:02d}.png').convert('RGB') for i in range(n)]
s=Image.new('RGB',(sum(i.width for i in ims),ims[0].height),'white'); x=0
for i in ims: s.paste(i,(x,0)); x+=i.width
s.save(out,quality=85)
