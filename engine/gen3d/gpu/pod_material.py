"""Runs INSIDE a RunPod GPU pod (called by pod_job.py for model "material_sdxl"): one seamless base-colour image for a
PDF 17 material master. Travels in the job archive like pod_trellis2.py.

Model: Stable Diffusion XL base 1.0 (stabilityai/stable-diffusion-xl-base-1.0, CreativeML Open RAIL++-M licence,
commercial use allowed under its use restrictions). Seamless: every Conv2d in the UNet and the VAE uses circular padding,
so the picture wraps at its edges (the standard tiling trick). The prompt asks for a flat, evenly lit, straight-on
texture with no shadows or perspective. Output: /out/albedo.png (1024 x 1024) and meta fields. The other maps are derived
on the GitHub runner (engine/materials/derive_pbr.py), which costs nothing.

UNTESTED ON A GPU when added (2026-11-29): written to the same protocol as pod_trellis2.py; the first paid run is the test.
"""
import os, time

MODEL = 'stabilityai/stable-diffusion-xl-base-1.0'
NEG = ('perspective, vanishing point, shadow, cast shadow, vignette, lighting gradient, highlight, glare, reflection of a room, '
       'object, furniture, person, text, watermark, logo, border, frame, seam, blurry, lowres')


def prompt_for(job):
    m = job.get('material') or {}
    words = job.get('prompt') or job.get('name') or 'material'
    return ('seamless tileable texture of %s, %s, flat orthographic top-down photograph, evenly lit diffuse light, '
            'no shadows, physically based albedo, real-world scale about %s m across, highly detailed, sharp'
            % (words, m.get('class', 'material'), m.get('tile_m', 1)))


def run(job, jd, OUT, status, log, sh, meta):
    t0 = time.time()
    status('installing diffusers')
    sh('pip install -q "diffusers==0.31.0" "transformers==4.48.3" "accelerate==1.2.1" "huggingface-hub==0.27.1" safetensors')
    import torch
    from diffusers import StableDiffusionXLPipeline
    status('loading SDXL base 1.0')
    pipe = StableDiffusionXLPipeline.from_pretrained(MODEL, torch_dtype=torch.float16, variant='fp16', use_safetensors=True).to('cuda')
    n = 0
    for mod in (pipe.unet, pipe.vae):
        for layer in mod.modules():
            if isinstance(layer, torch.nn.Conv2d):
                layer.padding_mode = 'circular'; n += 1
    log('circular padding on %d conv layers' % n)
    p = prompt_for(job)
    status('drawing the base colour')
    g = torch.Generator('cuda').manual_seed(int(job.get('seed', 1234)))
    img = pipe(prompt=p, negative_prompt=NEG, width=1024, height=1024, num_inference_steps=int(job.get('steps', 36)),
               guidance_scale=float(job.get('guidance', 6.5)), generator=g).images[0]
    img.save(os.path.join(OUT, 'albedo.png'))
    meta.update(device=torch.cuda.get_device_name(0), model=MODEL, licence='CreativeML Open RAIL++-M', prompt=p, negative=NEG,
                seamless='circular padding (UNet + VAE)', px=1024, gen_s=round(time.time() - t0, 1))
