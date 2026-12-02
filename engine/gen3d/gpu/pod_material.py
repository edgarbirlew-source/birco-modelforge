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


# Class hints and pattern guards (2026-11-30 AI review, 0/3 votes: brushed stainless came out like wicker, snow and gravel
# like cobblestone). The words lead the prompt, the leading "make" is dropped, and patterns the words do not ask for go
# in the negative prompt. v2 (same day): rusted iron came out as scattered pieces on grey and frosted glass as cells, so
# the prompt now asks for a full-frame surface and the negative bans isolated objects, backgrounds and cell patterns.
HINTS = {
    'metal': 'one continuous solid metal surface, no pattern',
    'glass': 'uniform fine matte frosted surface, almost even pale colour, subtle fine grain, no pattern',
    'leather': 'finished leather hide, visible pores and natural crease lines, soft satin sheen only as grain, no grid',
    'plastic': 'one continuous smooth molded surface, no pattern',
    'organic': 'natural irregular surface, random organic distribution, no grid, no repeating shapes',
    'stone': 'natural stone surface, irregular natural variation',
    'concrete': 'one continuous cast surface, irregular natural variation',
}
GROUND_WORDS = ('snow', 'gravel', 'sand', 'soil', 'mud', 'dirt', 'ice', 'water', 'grass', 'leaves', 'moss', 'asphalt')
GUARDS = [  # (negative words, words in the request that allow them)
    ('isolated object, scattered pieces, plain background', ()),
    ('voronoi cells, crackle, mosaic, stained glass, lead came, turtle shell, honeycomb',
     ('crack', 'craquel', 'dry earth', 'mud', 'cell', 'mosaic', 'stained')),
    ('cobblestone, bricks, tiles, grout lines',
     ('brick', 'tile', 'cobble', 'paver', 'paving', 'mosaic', 'flagstone', 'fieldstone')),
    ('wicker, woven, basket weave',
     ('weave', 'woven', 'wicker', 'rattan', 'fabric', 'linen', 'carpet', 'basket', 'denim', 'canvas', 'cloth')),
]


def words_of(job):
    w = (job.get('prompt') or job.get('name') or 'material').strip()
    w = w[5:] if w.lower().startswith('make ') else w
    return w.strip() or 'material'


def prompt_for(job):
    m = job.get('material') or {}
    words = words_of(job)
    cls = m.get('class', 'material')
    lw = words.lower()
    hint = 'loose natural ground surface, random irregular distribution, no grid, no repeating shapes' \
        if any(g in lw for g in GROUND_WORDS) else HINTS.get(cls, '')
    if 'leather' in lw or 'suede' in lw:
        hint = HINTS['leather']
    if cls == 'glass' or 'glass' in lw:
        if any(k in lw for k in ('frost', 'etched', 'sandblast', 'matte', 'translucent')):
            hint = 'full-frame even milky frosted glass, fine uniform grain, soft light diffusion, no cells'
        else:
            hint = hint or HINTS.get('glass', '')
    if cls == 'metal' and 'brushed' in lw:
        hint += ', fine straight parallel brushed grain lines'
    return ('full-frame close-up photograph of a %s surface filling the entire image edge to edge, seamless tileable texture, '
            '%s%sflat orthographic top-down, evenly lit diffuse light, no shadows, real-world scale about %s m across, detailed'
            % (words, cls + ' material, ' if cls not in lw else '', hint + ', ' if hint else '', m.get('tile_m', 1)))


def negative_for(job):
    lw = words_of(job).lower()
    extra = [neg for neg, allow in GUARDS if not any(a in lw for a in allow)]
    # Guards first: CLIP reads only 77 tokens, so the base list (least important at its end) is what gets cut.
    return ', '.join(extra + [NEG])


def cuda_check(log):
    """Fail in seconds on a machine whose GPU will not start, before the 7 GB model download (2026-11-30: a community
    RTX 3090 downloaded SDXL for 170 s, then torch failed with 'CUDA unknown error'). runpod_run.py retries such a job
    once on another machine."""
    import torch
    try:
        torch.cuda.init()
        torch.zeros(1, device='cuda').add_(1)
        log('CUDA ok: %s, torch %s' % (torch.cuda.get_device_name(0), torch.__version__))
    except Exception as e:
        raise RuntimeError('BAD_GPU_MACHINE: CUDA did not start on this pod: %s' % str(e)[:300])


def run(job, jd, OUT, status, log, sh, meta):
    t0 = time.time()
    status('checking the GPU')
    cuda_check(log)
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
    n_p = negative_for(job)
    img = pipe(prompt=p, negative_prompt=n_p, width=1024, height=1024, num_inference_steps=int(job.get('steps', 36)),
               guidance_scale=float(job.get('guidance', 6.5)), generator=g).images[0]
    img.save(os.path.join(OUT, 'albedo.png'))
    meta.update(device=torch.cuda.get_device_name(0), model=MODEL, licence='CreativeML Open RAIL++-M', prompt=p, negative=n_p,
                seamless='circular padding (UNet + VAE)', px=1024, gen_s=round(time.time() - t0, 1))
