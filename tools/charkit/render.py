import sys,os,shutil,json,subprocess,time,numpy as np,cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate
ROOT=gate.ROOT
def job(out,w,h,glb,yaw,cy,cz,ty,clip=None,t=0.0,fov=24,cx=None,tx=None):
    cfg=dict(glbs=[glb],cy=cy,cz=cz,ty=ty,fov=fov,mat='painted',noshadow=True,gap=1,yaw=yaw)
    if cx is not None: cfg['cx']=cx; cfg['tx']=cx if tx is None else tx
    if clip: cfg['clip']=clip; cfg['t']=t
    return subprocess.Popen([sys.executable,'chibi_render.py',out,str(w),str(h),json.dumps(cfg)],cwd=os.path.join(ROOT,'lifeucate','render'),stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
def run(jobs,workers=3,tries=4):
    good=lambda f: os.path.exists(f) and os.path.getsize(f)>12000
    for _ in range(tries):
        pend=[j for j in jobs if not good(j[0])]
        if not pend: return
        run_=[]
        while pend or run_:
            while pend and len(run_)<workers: run_.append(job(*pend.pop(0)))
            for r in list(run_):
                if r.poll() is not None: run_.remove(r)
            time.sleep(0.2)
def stage(glb,name):
    s=os.path.join(ROOT,'lifeucate','dist',f'_rr_{name}.glb'); shutil.copyfile(glb,s); return s,'dist/'+os.path.basename(s)
def sheet(glb,name,outdir,views=True,poses=True,W=420,H=640):
    os.makedirs(outdir,exist_ok=True); s,rel=stage(glb,name); jobs=[]
    try:
        if views:
            for vn,yaw in {'front':0,'side':np.pi/2,'back':np.pi,'q3':np.pi/4}.items(): jobs.append((f'{outdir}/{name}_{vn}.png',W,H,rel,yaw,.66,3.9,.62))
        if poses:
            for cl,t in (('walk',0.25),('arms up',0.45),('crouch',0.45),('reach',0.45)): jobs.append((f'{outdir}/{name}_p_{cl.replace(" ","")}.png',W,H,rel,0,.66,3.9,.62,cl,t))
        run(jobs)
    finally: os.remove(s)
    return [j[0] for j in jobs]
if __name__=='__main__':
    glb,name,out=sys.argv[1:4]; fs=sheet(glb,name,out)
    ims=[cv2.imread(f) for f in fs]; cv2.imwrite(f'{out}/{name}_all.jpg',np.vstack([np.hstack(ims[:4]),np.hstack(ims[4:])]),[cv2.IMWRITE_JPEG_QUALITY,90])
