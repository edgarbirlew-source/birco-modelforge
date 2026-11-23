import sys, json
from PIL import Image, ImageDraw
pre=sys.argv[1]; m=json.load(open(pre+"_map.json")); S,R,cz=m["S"],m["R"],m["cz"]
for v in sys.argv[2].split(","):
    im=Image.open(f"{pre}_{v}.png").convert("RGB"); d=ImageDraw.Draw(im)
    px=lambda h: R/2+h/S*R
    for i in range(-8,9):
        x=px(i*0.1); d.line([(x,0),(x,R)],fill=(255,0,0) if i==0 else (255,160,160)); d.text((x+2,2),f"{i/10:+.1f}",fill=(200,0,0))
    for i in (range(-8,9) if v=="top" else range(0,15)):
        y=R/2-(i*0.1-(0 if v=="top" else cz))/S*R; d.line([(0,y),(R,y)],fill=(0,0,255) if i%5==0 else (160,160,255)); d.text((2,y-11),f"{i/10:.1f}",fill=(0,0,200))
    im.save(f"{pre}_{v}_grid.png")
