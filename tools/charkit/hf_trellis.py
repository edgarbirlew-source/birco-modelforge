import sys,json,time,shutil
from gradio_client import Client, handle_file
def run(tag, imgs, multi=False, steps=12, simp=0.95, tex=1024, seed=7, algo='stochastic', ssg=7.5, slg=3.0):
    t0=time.time(); rec=dict(ts=time.strftime('%Y-%m-%d %H:%M:%S'),provider='hf-space',model='trellis-community/TRELLIS',tag=tag,images=imgs,multi=multi,steps=steps,simplify=simp,tex=tex,seed=seed,cost_usd=0.0)
    try:
        c=Client('trellis-community/TRELLIS')
        if multi:
            pre=c.predict(images=[{'image':handle_file(p),'caption':None} for p in imgs],api_name='/preprocess_images'); first=None; gal=pre
        else:
            first=c.predict(image=handle_file(imgs[0]),api_name='/preprocess_image'); gal=[]
        r=c.predict(image=handle_file(first) if first else None,multiimages=gal,seed=seed,ss_guidance_strength=ssg,ss_sampling_steps=steps,slat_guidance_strength=slg,slat_sampling_steps=steps,multiimage_algo=algo,mesh_simplify=simp,texture_size=tex,api_name='/generate_and_extract_glb')
        shutil.copy(r[2],f'{tag}.glb'); rec['status']='ok'; rec['out']=f'{tag}.glb'
    except Exception as e:
        rec['status']='error'; rec['error']=str(e)[:300]
    rec['sec']=round(time.time()-t0,1); open('ledger.jsonl','a').write(json.dumps(rec)+'\n'); print(rec,flush=True)
if __name__=='__main__':
    run('mv_noimg',['v0.png','v1.png','v2.png','v3.png'],multi=True)
    run('sv0_s25_t2048',['v0.png'],steps=25,simp=0.9,tex=2048,seed=11)
    run('sv1_3q',['v1.png'],steps=25,simp=0.9,tex=2048,seed=11)
