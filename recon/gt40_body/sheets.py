"""Evidence sheets: each photo next to a render of the candidate from that photo's solved camera; orbit sheet."""
import os, sys, json
from PIL import Image, ImageDraw
from .views import AZ_NAME


def side_by_side(photo_dir, render_dir, jobs, gates, out, tw=640):
    rows = {r['file']: r for g in gates['gates'] if g['gate'].startswith('silhouette') for r in g['rows']}
    pairs = []
    for j in [j for j in jobs if 'K' in j]:
        f = '21_gt40_user_' + j['name'][4:] + '.png'
        ph = Image.open(os.path.join(photo_dir, f)).convert('RGB'); rd = Image.open(os.path.join(render_dir, j['name'] + '.png')).convert('RGB')
        th = int(tw * ph.size[1] / ph.size[0]); ph = ph.resize((tw, th)); rd = rd.resize((tw, th))
        r = rows.get(f, {}); pos = f[13:15]
        if 'outline_dev_vs_photo_scale_aligned_pct' in r:
            cap = (f"{AZ_NAME[pos]} | candidate {gates.get('candidate', 'GT40 G2')[5:]} Materials, same camera | outline vs photo: shape {r['outline_dev_vs_photo_scale_aligned_pct']:.2f}%, "
                   f"raw {r['outline_dev_vs_photo_pct']:.2f}% (photo {100 * (r['photo_scale_vs_candidate'] - 1):+.0f}% size)")
        else:
            cap = f"{AZ_NAME[pos]} | candidate G1, same camera | outline dev {r.get('outline_dev_vs_shell_pct', 0):.2f}% vs shell, {r.get('outline_dev_vs_photo_pct', 0):.2f}% vs photo"
        for im, lab in ((ph, f'{AZ_NAME[pos]} | photo {f[13:-4]}'), (rd, cap)):
            d = ImageDraw.Draw(im); d.rectangle([0, 0, tw, 18], fill=(255, 255, 255)); d.text((5, 3), lab[:118], fill=(0, 0, 0))
        pairs.append((ph, rd))
    W = 2 * tw + 12; H = sum(p[0].size[1] + 6 for p in pairs)
    sh = Image.new('RGB', (W, H), 'white'); y = 0
    for ph, rd in pairs: sh.paste(ph, (0, y)); sh.paste(rd, (tw + 12, y)); y += ph.size[1] + 6
    sh.save(out, quality=88)


def orbit_sheet(render_dir, jobs, out, tw=640):
    ims = [Image.open(os.path.join(render_dir, j['name'] + '.png')).convert('RGB') for j in jobs if 'orbit' in j and not j['name'].startswith('close_')]
    th = int(tw * ims[0].size[1] / ims[0].size[0]); cols = 4; rows = (len(ims) + cols - 1) // cols
    sh = Image.new('RGB', (tw * cols, th * rows), 'white')
    for i, im in enumerate(ims): sh.paste(im.resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
    sh.save(out, quality=88)


if __name__ == '__main__':
    photo_dir, run = sys.argv[1], sys.argv[2]
    jobs = json.load(open(os.path.join(run, 'render_jobs.json')))
    gf = next(f for f in ('gates_G3.json', 'gates_G2.json', 'gates_G1.json') if os.path.exists(os.path.join(run, f))); g = json.load(open(os.path.join(run, gf)))
    side_by_side(photo_dir, os.path.join(run, 'renders'), jobs, g, os.path.join(run, 'photos_vs_renders.jpg'))
    orbit_sheet(os.path.join(run, 'renders'), jobs, os.path.join(run, 'renders_8_orbit.jpg'))
    close = [j for j in jobs if j['name'].startswith('close_')]
    if close:
        ims = [Image.open(os.path.join(run, 'renders', j['name'] + '.png')).convert('RGB') for j in close]
        tw = 960; th = int(tw * ims[0].size[1] / ims[0].size[0]); sh = Image.new('RGB', (2 * tw, th * ((len(ims) + 1) // 2)), 'white')
        for i, im in enumerate(ims):
            im = im.resize((tw, th)); d = ImageDraw.Draw(im); d.rectangle([0, 0, tw, 18], fill=(255, 255, 255))
            d.text((5, 3), close[i]['name'].replace('close_', 'close-up: ').replace('_', ' '), fill=(0, 0, 0)); sh.paste(im, ((i % 2) * tw, (i // 2) * th))
        sh.save(os.path.join(run, 'closeups.jpg'), quality=90)
