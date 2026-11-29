# side-by-side: Edgar's STO photo panels vs build renders (ortho side/front/rear + 3/4s)
import sys, subprocess
from PIL import Image, ImageDraw
glb, out = sys.argv[1], sys.argv[2]
sheet = Image.open('/mnt/project-files/style_refs/sto/sto_viola_sheet.jpg').convert('RGB')
P = {'side': (136, 30, 1504, 640), 'front34': (180, 655, 1460, 1260), 'rear34': (210, 1275, 1430, 1880),
     'front': (90, 1900, 754, 2344), 'rear': (868, 1900, 1566, 2344)}
views = ['side', 'front34', 'rear34', 'front', 'rear']
tmp = out + '.r.jpg'
subprocess.run(['python3', '/home/claude/birco-modelforge/recon/cruiser/look.py', glb, tmp, '--size=640', '--view=AgX',
                '--exposure=-0.6', '--views=' + ','.join(views)], capture_output=True)
R = Image.open(tmp); cw = R.width // 2; chh = int(cw * 0.62)
cells = [R.crop(((i % 2) * cw, (i // 2) * chh, (i % 2 + 1) * cw, (i // 2 + 1) * chh)) for i in range(len(views))]
W = 640; rows = []
for v, c in zip(views, cells):
    ph = sheet.crop(P[v]); ph = ph.resize((W, int(ph.height * W / ph.width)))
    c = c.resize((W, int(W * 0.62))); h = max(ph.height, c.height)
    row = Image.new('RGB', (2 * W + 10, h + 24), 'white'); d = ImageDraw.Draw(row)
    d.text((4, 4), 'photo: ' + v, fill='black'); d.text((W + 14, 4), 'build: ' + v, fill='black')
    row.paste(ph, (0, 24)); row.paste(c, (W + 10, 24)); rows.append(row)
H = sum(r.height for r in rows); o = Image.new('RGB', (2 * W + 10, H), 'white'); y = 0
for r in rows: o.paste(r, (0, y)); y += r.height
o.save(out, quality=88)
