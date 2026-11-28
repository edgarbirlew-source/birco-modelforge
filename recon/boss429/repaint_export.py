import trimesh, numpy as np, sys, json
from trimesh.visual.material import PBRMaterial
body_hex = sys.argv[2] if len(sys.argv) > 2 else '#0b0c0e'
out = sys.argv[1]
sc = trimesh.load('boss/app_model.glb'); m = sc.to_geometry()
cls = np.load('boss/cls.npy')
def lin(h): h=h.lstrip('#'); v=np.array([int(h[i:i+2],16)/255 for i in (0,2,4)]); return np.where(v<=0.04045, v/12.92, ((v+0.055)/1.055)**2.4)
# name, node name, colour(sRGB hex), metal, rough, alpha
MATS = {0:('paint_body','body',body_hex,0.0,0.32,1.0), 1:('glass_dark','glass','#0d1217',0.0,0.06,1.0),
        2:('rubber','tyres','#141414',0.0,0.92,1.0), 3:('wheel_metal','wheels','#c9ccd1',1.0,0.22,1.0),
        4:('chrome','bumpers_chrome','#e8eaee',1.0,0.08,1.0), 5:('lamp_front','headlamps','#f4f1e6',0.0,0.1,1.0),
        6:('lamp_rear','tail_lamps','#9a0d0d',0.0,0.2,1.0), 7:('trim_black','grille_black_trim','#0a0a0a',0.0,0.55,1.0),
        8:('chassis_mech','underbody','#121212',0.0,0.85,1.0)}
s = trimesh.Scene()
c = m.triangles_center
WH = {'fl':(-1.44,-1),'fr':(-1.44,1),'rl':(1.32,-1),'rr':(1.32,1)}
groups = []
for k in MATS:
    idx = np.where(cls==k)[0]
    if k in (2,3):
        for w,(wx,zs) in WH.items():
            sel = idx[(np.sign(c[idx,2])==zs) & (np.sign(c[idx,0])==np.sign(wx))]
            groups.append((k, sel, f"wheel_{w}" + ('_tyre' if k==2 else '_rim')))
    else: groups.append((k, idx, MATS[k][1]))
for k, idx, node in groups:
    mn,_,hx,mt,rf,al = MATS[k]
    if not len(idx): continue
    sub = m.submesh([idx], append=True, repair=False)
    sub.visual = trimesh.visual.TextureVisuals(material=PBRMaterial(name=mn, baseColorFactor=np.r_[lin(hx), al], metallicFactor=mt, roughnessFactor=rf, doubleSided=(k==1)))
    s.add_geometry(sub, node_name=node, geom_name=node)
s.export(out, include_normals=True)
print('wrote', out)
