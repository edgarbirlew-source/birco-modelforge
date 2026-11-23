# Repaint Recon's eyes so both match: same iris size, colour, highlight and gaze.
# usage: eyes_fix.py -- in.blend out.blend [measure]
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index("--")+1:]; src,out=a[0],a[1]; MEASURE=len(a)>2 and a[2]=='measure'
bpy.ops.wm.open_mainfile(filepath=src)
o=bpy.data.objects["geometry_0"]; arm=bpy.data.objects["recon_rig"]; arm.data.pose_position='REST'
me=o.data; img=bpy.data.images["recon_color"]; W,H=img.size
px=np.array(img.pixels[:],dtype=np.float32).reshape(H,W,4)
uvl=me.uv_layers.active.data; mi=[i for i,m in enumerate(me.materials) if m.name=='model'][0]
me.calc_loop_triangles()
EYES={'R':(-0.059,1.162),'L':(0.088,1.165)}   # rough sclera centres (front view x,z)
T=[]  # texel records: (row,col,x,y,z,eye)
for t in me.loop_triangles:
    if t.material_index!=mi: continue
    P=[me.vertices[v].co for v in t.vertices]
    cx=sum(p.x for p in P)/3; cz=sum(p.z for p in P)/3; cy=sum(p.y for p in P)/3
    eye=None
    for k,(ex,ez) in EYES.items():
        if (cx-ex)**2+(cz-ez)**2<0.062**2 and cy<-0.05: eye=k
    if eye is None or t.normal.y>-0.1: continue
    U=np.array([[uvl[l].uv.x*W,uvl[l].uv.y*H] for l in t.loops])
    x0,y0=np.floor(U.min(0)).astype(int); x1,y1=np.ceil(U.max(0)).astype(int)
    gx,gy=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
    A=np.array([[U[0,0]-U[2,0],U[1,0]-U[2,0]],[U[0,1]-U[2,1],U[1,1]-U[2,1]]])
    if abs(np.linalg.det(A))<1e-9: continue
    Ai=np.linalg.inv(A); r=np.stack([gx.ravel()-U[2,0],gy.ravel()-U[2,1]])
    l12=Ai@r; l3=1-l12.sum(0); L=np.vstack([l12,l3])
    # include texels up to ~1.5 px outside the triangle so bilinear filtering at UV seams sees painted colour
    e=[np.linalg.norm(U[(i+1)%3]-U[(i+2)%3]) for i in range(3)]; area2=abs(np.linalg.det(A))
    tol=np.array([1.6*ei/area2 for ei in e])[:,None]
    ok=(L>=-tol).all(0)
    if not ok.any(): continue
    Pa=np.array([[p.x,p.y,p.z] for p in P]); pos=(L[:,ok].T@Pa)
    fp=np.sqrt(np.linalg.norm(np.cross(Pa[1]-Pa[0],Pa[2]-Pa[0]))/area2)   # metres per texel here
    cols=np.floor(gx.ravel()[ok]).astype(int); rows=np.floor(gy.ravel()[ok]).astype(int)
    for c_,r_,p in zip(cols,rows,pos):
        if 0<=c_<W and 0<=r_<H: T.append((r_,c_,p[0],p[1],p[2],eye,fp))
print("texels",len(T))
rows=np.array([t[0] for t in T]); cols=np.array([t[1] for t in T]); X=np.array([t[2] for t in T]); Y=np.array([t[3] for t in T]); Z=np.array([t[4] for t in T]); E=np.array([t[5] for t in T]); F=np.array([t[6] for t in T])
C=px[rows,cols,:3]; lum=C@np.array([0.3,0.59,0.11]); sat=C.max(1)-C.min(1)
stats={}
for k in (EYES if MEASURE else []):
    m=E==k
    br=m&(lum>0.62)&(sat<0.2)                     # white of the eye
    dk=m&(lum<0.12)                               # pupil/iris core and lid line
    ex,ez=X[br].mean(),Z[br].mean()
    # iris = dark texels well inside the white
    d=np.hypot(X-ex,Z-ez)
    core=dk&(d<0.03)
    print(k,"white n=%d centre (%.4f,%.4f) x[%.4f,%.4f] z[%.4f,%.4f] y %.4f"%(br.sum(),ex,ez,X[br].min(),X[br].max(),Z[br].min(),Z[br].max(),Y[br].mean()),
          " dark core n=%d centre (%.4f,%.4f) r~%.4f"%(core.sum(),X[core].mean(),Z[core].mean(),np.sqrt(core.sum())), " y at centre %.4f"%Y[m&(d<0.01)].mean())
    stats[k]=(ex,ez,X[br].min(),X[br].max(),Z[br].min(),Z[br].max(),X[core].mean(),Z[core].mean())
if MEASURE: sys.exit(0)
# ---- paint (eye openings measured from front close-ups of v4: centre x,z and half-width/height)
OPEN={'R':(-0.058,1.154,0.038,0.031),'L':(0.089,1.154,0.036,0.032)}
SCL=np.array([0.94,0.93,0.91]); IRIS_OUT=np.array([0.24,0.14,0.08]); IRIS_IN=np.array([0.09,0.05,0.03]); PUP=np.array([0.02,0.016,0.016]); RIM=np.array([0.05,0.03,0.025])
RI=float(a[3]) if len(a)>3 else 0.0215; RP=RI*0.58; INW=0.006; AA=0.0011
AAv=None
def cov(sd): return np.clip(sd/AAv+0.5,0,1)      # soft edge from a signed distance (metres, + inside)
def over(base,col,al): return base*(1-al[:,None])+col*al[:,None]
AAv=np.maximum(AA,1.0*F)
print("texel size mm: median %.2f max %.2f"%(np.median(F)*1000,F.max()*1000))
for k in EYES:
    scx,scz,sx,sz=OPEN[k]
    ix=scx-np.sign(scx)*INW; iz=scz-0.002          # both look the same way: a touch toward the nose
    m=E==k; d=np.hypot(X-ix,Z-iz)
    er=np.sqrt(((X-scx)/sx)**2+((Z-scz)/sz)**2)
    sh=np.clip(1.0-0.20*np.clip((Z-scz)/sz,0,1),0.78,1.0)
    NC=C.copy()
    # 1) clear the old iris and the orange/red/blue rings; keep the original white and the dark lid line
    junk=m&(er<1.12)&(sat>0.13)
    junk_lid=junk&(er>=0.95)
    NC[junk&~junk_lid]=SCL*sh[junk&~junk_lid,None]
    NC[junk_lid]=np.array([0.12,0.09,0.08])
    # whole inner white repainted clean (old iris, smudges), fading into the original near the lid
    # clean white inside, then one even dark lid line round the opening, fading back to the original fur
    em=(1.0-er)*min(sx,sz)                      # ~metres inside the opening edge
    NC=np.where(m[:,None],over(NC,SCL*sh[:,None],cov(em-0.0012)),NC)
    lid=np.clip(1-np.abs(em+0.0002)/0.0028,0,1)**0.7*(er>0.8)
    NC=np.where(m[:,None],over(NC,np.array([0.10,0.075,0.065]),lid),NC)
    # white left outside the new lid line (the old opening was a little bigger in places) becomes dark fur
    nl=NC@np.array([0.3,0.59,0.11]); stray=m&(em<-0.0025)&(er<1.25)&(nl>0.45)
    NC[stray]=np.array([0.13,0.10,0.085])
    # 2) new iris, pupil, rim and highlights with soft edges
    t=np.clip(d/RI,0,1)
    ic=IRIS_IN+(IRIS_OUT-IRIS_IN)*(t**1.4)[:,None]
    ic=over(ic,RIM,np.clip((t-0.88)/0.08,0,1))
    ic=over(ic,PUP,cov(RP-d))
    NC=np.where(m[:,None],over(NC,ic,cov(RI-d)),NC)
    for (ox,oz,rr,s_) in ((-0.36,0.38,0.26,1.0),(0.38,-0.36,0.11,0.85)):
        dh=np.hypot(X-(ix+ox*RI),Z-(iz+oz*RI))
        NC=np.where(m[:,None],over(NC,np.array([1,1,1])*s_,cov(rr*RI-dh)*0.97),NC)
    C[m]=NC[m]
    print(k,"iris at (%.4f,%.4f) r %.4f; cleared %d"%(ix,iz,RI,junk.sum()))
px[rows,cols,:3]=C
img.pixels[:]=px.ravel()
img.filepath_raw=out.replace('.blend','_color.png'); img.file_format='PNG'; img.save()
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED",out)
