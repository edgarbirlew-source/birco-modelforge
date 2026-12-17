# Limit the twist of arm bones in every clip: each rotation key relative to the rest pose is split into swing (where the
# bone points) and twist (spin around the bone's own axis); the twist is clamped to +-MAX degrees. Linear-blend skinning
# wrings the shoulder and elbow into a "candy wrapper" when an arm bone spins far around itself (Cheer had 91 degrees).
# Upper arms also have their swing (how far the arm lifts from the rest pose, arms down) capped at SWING degrees (default 120): lifting a
# skinned arm from hanging down to straight up (Cheer, 160) stretches the armpit into a web; 120 still reads as arms up (a wide V).
# usage: clip_twist.py IN.glb OUT.glb [MAX_DEG=20] [bone substrings, default upperarm,forearm] [SWING=135]
import sys,os,json,struct;import numpy as np
from scipy.spatial.transform import Rotation as R
src,dst=sys.argv[1:3]; MAX=float(sys.argv[3]) if len(sys.argv)>3 else 20.0
KEYS=(sys.argv[4] if len(sys.argv)>4 and sys.argv[4] else 'upperarm,forearm').split(',')
SWING=float(sys.argv[5]) if len(sys.argv)>5 else 120.0
b=bytearray(open(src,'rb').read()); n=struct.unpack_from('<I',b,12)[0]; g=json.loads(b[20:20+n]); base=28+n
def view(ai):
    a=g['accessors'][ai]; v=g['bufferViews'][a['bufferView']]; k={'VEC4':4,'VEC3':3,'SCALAR':1}[a['type']]
    off=base+v.get('byteOffset',0)+a.get('byteOffset',0); return off,np.frombuffer(bytes(b[off:off+4*k*a['count']]),np.float32).reshape(a['count'],k).copy()
done=set(); report=[]
for an in g.get('animations',[]):
    for ch in an['channels']:
        ni=ch['target']['node']; nd=g['nodes'][ni]; nm=nd.get('name','')
        if ch['target']['path']!='rotation' or not any(k in nm for k in KEYS): continue
        kids=nd.get('children',[])
        if not kids: continue
        ax=np.array(g['nodes'][kids[0]].get('translation',[0,1,0]),float); ax/=np.linalg.norm(ax)
        ai=an['samplers'][ch['sampler']]['output']
        if ai in done: continue
        done.add(ai); off,Q=view(ai); rest=R.from_quat(nd.get('rotation',[0,0,0,1])); worst=0; wsw=0
        for i,q in enumerate(Q):
            rel=rest.inv()*R.from_quat(q); x,y,z,w=rel.as_quat(); p=np.dot([x,y,z],ax)*ax
            tw=np.array([*p,w]); nt=np.linalg.norm(tw)
            if nt<1e-9: continue
            tw/=nt; twist=R.from_quat(tw); swing=rel*twist.inv()
            ang=2*np.degrees(np.arctan2(np.dot(tw[:3],ax),tw[3])); ang=(ang+180)%360-180; worst=max(worst,abs(ang))
            if 'upperarm' in nm:
                rv=swing.as_rotvec(); th=np.degrees(np.linalg.norm(rv)); wsw=max(wsw,th)
                if th>SWING: swing=R.from_rotvec(rv*SWING/th)
            cl=np.clip(ang,-MAX,MAX); newrel=swing*R.from_rotvec(np.radians(cl)*ax)
            Q[i]=(rest*newrel).as_quat()
        raw=Q.astype(np.float32).tobytes(); b[off:off+len(raw)]=raw; report.append(f"{an['name']}/{nm}: twist {worst:.0f} -> <= {MAX:.0f}"+(f", lift {wsw:.0f} -> <= {SWING:.0f}" if wsw>SWING else ''))
open(dst,'wb').write(bytes(b)); print('\n'.join(report))
