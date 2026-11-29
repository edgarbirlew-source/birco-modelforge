# Per-pixel skin, lip and eye detail for the CPU renderer (no texture yet; positions are REST-pose so detail never swims).
# Pores, fine tonal variation, light freckles, lip grain, wet eye highlight. Amplitudes are gentle on purpose.
import numpy as np
# multipliers set from the three-API review (shader block of ai_fixes.json); 1 = as designed
LEVEL={k:1.0 for k in ('skin_pores','skin_mottle','freckles','cheek_nose_redness','skin_sheen','lip_grain','eye_wetness','eye_catchlight','iris_detail','mouth_depth','teeth_shading','hair_strands','hair_sheen','lip_border','lip_roll','lash_line','lid_crease','socket_shadow')}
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
    if 'lipsd' in mats and mats.get('lipcol') is not None:   # crisp upper-lip vermilion border per pixel (Cupid's bow), deeper red line, pale skin roll above
        z=mats['lipz'][...,None]; sd=mats['lipsd']
        r=np.clip(-sd/0.0011+0.5,0,1)[...,None]
        line=np.exp(-((sd+0.0028)/0.0026)**2)[...,None]; roll=np.exp(-((sd-0.0035)/0.0030)**2)[...,None]
        crisp=mats['skinc']*(1+LEVEL['lip_roll']*0.09*roll*(1-r))+LEVEL['lip_roll']*0.010*roll*(1-r)
        crisp=crisp*(1-0.78*r)+0.78*r*mats['lipcol']*(1-LEVEL['lip_border']*0.12*line*np.array([0.7,1.0,1.0]))
        out=out*(1-z)+crisp*z
    if 'eyu' in mats:   # eye definition: dark upper lash line (thicker to the outer corner), thin lower line, lid crease and socket shading
        ea=mats['eya']; du=mats['eyu']; dl=mats['eyl']; tt=np.clip(mats['eyt'],0,1)
        wu=0.0060+0.0065*tt**1.5                       # upper line width (UV), ~0.6 mm inner -> 1.2 mm outer
        lu=np.clip(1-du/wu,0,1)**0.8*np.clip(tt/0.08,0,1)
        ll=np.clip(1-dl/0.0038,0,1)*np.clip(tt/0.15,0,1)*np.clip((1-tt)/0.1,0,1)
        cr=np.exp(-((du-0.028)/0.0055)**2)*np.clip(np.sin(np.pi*tt)*1.6,0,1)
        so=np.clip(1-du/0.030,0,1)*np.clip(1-tt/0.5,0,1)   # inner upper socket sits in shadow
        k=1-ea*(LEVEL['lash_line']*(0.72*lu+0.35*ll)+LEVEL['lid_crease']*0.13*cr+LEVEL['socket_shadow']*0.08*so)
        out=out*k[...,None]
        out=out+(ea*LEVEL['lash_line']*lu*0.72)[...,None]*np.array([0.05,0.035,0.03])   # lashes are dark brown, not black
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
    if 'eyl' in mats:   # tear line: thin wet strip along the lower lid margin catching the light
        eyespec=eyespec+LEVEL['eye_wetness']*0.10*mats['eya']*np.clip(1-mats['eyl']/0.0025,0,1)*np.clip(np.clip(mats['eyt'],0,1)/0.1,0,1)*np.clip((1-np.clip(mats['eyt'],0,1))/0.1,0,1)*nh**30
    out=out+(sheen+eyespec)[...,None]
    if 'hair' in mats and mats['crown'] is not None:   # hair: fine strands flowing out from the crown, root-to-tip shading, anisotropic sheen band
        hw=mats['hair'][...,None]; up=ax[1]; d=P-mats['crown']
        T=d-np.sum(d*N,-1,keepdims=True)*N; T/=np.linalg.norm(T,axis=-1,keepdims=True)+1e-9   # strand direction ~ away from the crown along the surface
        az=np.arctan2(d@ax[0],d@ax[2]); rr=np.linalg.norm(d,axis=-1)
        Q=np.stack([az*0.09/0.00035,rr/0.010,np.zeros_like(rr)],-1)   # thin across, long along
        st=vnoise(Q,1.0,41)*0.6+vnoise(Q*np.array([2.1,1.7,1]),1.0,43)*0.4
        out=out*(1-hw*LEVEL['hair_strands']*0.22*(st[...,None]-0.5))
        th=np.sum(T*H,-1); kaj=np.sqrt(np.clip(1-th*th,0,1))**12
        ht=mats['htip'][...,None] if 'htip' in mats else 0.5
        g=float(mats.get('hrough',0.5)); kaj2=np.sqrt(np.clip(1-th*th,0,1))**(4+20*g)   # glossier hair = tighter, brighter band
        tt=np.sum(T*N,-1)*0; sh2=np.sqrt(np.clip(1-(th+0.12)**2,0,1))**(3+8*g)            # secondary (tinted) lobe shifted toward the tip
        out=out+hw*LEVEL["hair_sheen"]*(0.03+0.04*g)*kaj2[...,None]*np.array([1.0,0.95,0.85])*(0.6+0.8*st[...,None])*(0.7+0.5*ht)
        out=out+hw*LEVEL["hair_sheen"]*0.02*sh2[...,None]*out*(0.5+ht)
        if 'htip' in mats: out=out*(1-hw*0.18*np.clip(1-ht*3,0,1))          # clean, darker roots where the hair meets the scalp (occlusion)
    return out
