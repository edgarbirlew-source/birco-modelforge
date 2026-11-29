# Per-pixel skin, lip and eye detail for the CPU renderer (no texture yet; positions are REST-pose so detail never swims).
# Pores, fine tonal variation, light freckles, lip grain, wet eye highlight. Amplitudes are gentle on purpose.
import numpy as np
# multipliers set from the three-API review (shader block of ai_fixes.json); 1 = as designed
LEVEL={k:1.0 for k in ('skin_pores','skin_mottle','freckles','cheek_nose_redness','skin_sheen','lip_grain','eye_wetness','eye_catchlight','iris_detail','mouth_depth','teeth_shading')}
def _hash(ix,iy,iz,seed):
    h=(ix*73856093)^(iy*19349663)^(iz*83492791)^(seed*2654435761)
    h=(h^(h>>13))*1274126177; h=h^(h>>16)
    return (h&0xFFFF).astype(np.float32)/65535.0
def vnoise(P,scale,seed=0):
    q=P/scale; i=np.floor(q).astype(np.int64); f=q-i; u=f*f*(3-2*f)
    out=0
    for dx in (0,1):
        for dy in (0,1):
            for dz in (0,1):
                wgt=(u[...,0] if dx else 1-u[...,0])*(u[...,1] if dy else 1-u[...,1])*(u[...,2] if dz else 1-u[...,2])
                out=out+wgt*_hash(i[...,0]+dx,i[...,1]+dy,i[...,2]+dz,seed)
    return out   # 0..1
def fbm(P,scale,octs=3,seed=0):
    s=0;a=1;n=0
    for o in range(octs): s=s+a*vnoise(P,scale/(2**o),seed+o); n+=a; a*=0.5
    return s/n
def shade(base,P,mats,N,Vdir,L,ax):
    # base (h,w,3) colour, P rest positions (h,w,3) metres, mats dict of per-pixel weights, N normals, Vdir view dirs, L light, ax=(xa,ya,fwd)
    sk=mats['skin'][...,None]; lip=mats['lip'][...,None]; fr=mats['freck'][...,None]; ey=mats['eye'][...,None]; ru=mats['rosy'][...,None]
    out=base.copy()
    # pores: fine cellular-ish dips (0.35 mm), stronger on nose/cheeks (freck zone), weaker forehead
    pn=vnoise(P,0.00035,1); pore=np.clip((0.30-pn)/0.30,0,1)**2
    out=out*(1-LEVEL['skin_pores']*sk*(0.035+0.03*fr)*pore[...,None])
    # mottling / tonal variation (4 mm and 12 mm), slightly redder in the rosy zone
    m1=fbm(P,0.004,2,7)-0.5; m2=vnoise(P,0.012,11)-0.5
    out=out*(1+LEVEL['skin_mottle']*sk*(0.05*m1+0.05*m2)[...,None])
    out=out+LEVEL['cheek_nose_redness']*sk*ru*np.array([0.025,-0.006,-0.008])*(0.6+0.8*m2[...,None])
    # freckles: sparse soft 1-2 mm spots on nose bridge and upper cheeks
    fn=vnoise(P,0.0014,21); spot=np.clip((fn-0.80)/0.12,0,1)**1.5
    out=out*(1-LEVEL['freckles']*fr*sk*spot[...,None]*np.array([0.10,0.14,0.17]))
    # lips: vertical grain (fine lines running up-down), a bit of sheen variation
    gx=(P@ax[0])/0.00045; grain=0.5+0.5*np.sin(gx*2*np.pi+3*vnoise(P,0.001,31))
    out=out*(1-LEVEL['lip_grain']*lip*0.05*grain[...,None])
    # micro-normal from noise for a skin/lip specular sheen (soft, broad) + wet eye highlight (sharp catchlight)
    H=L+Vdir; H/=np.linalg.norm(H,axis=-1,keepdims=True)+1e-9
    nh=np.clip(np.sum(N*H,-1),0,1)
    sheen=LEVEL['skin_sheen']*(0.035*sk[...,0]*(1-0.6*pore)+0.06*lip[...,0])*nh**18
    eyespec=ey[...,0]*(LEVEL['eye_catchlight']*0.75*nh**900+LEVEL['eye_wetness']*0.06*nh**40)
    out=out+(sheen+eyespec)[...,None]
    return out
