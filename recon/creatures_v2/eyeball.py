"""Glossy eyeballs for a finished animal: a UV sphere per eye around its look axis with pupil, iris (amber or dark brown)
and a dark rim, the same eye finish.py --eyeball makes. Used by mouth.py --eyeball for models whose eyes were only painted
(Edgar 2026-11-29 on the black bear: "the black bear needs eyes" - painted eyes vanish in black fur)."""
import numpy as np
from PIL import Image

IRIS = {'amber': ([.62, .42, .12], [.30, .17, .05]), 'dark': ([.34, .20, .09], [.12, .07, .035])}


def sink(V, VN, e, r, fwd):
    """press a socket into the skin round eye centre e and raise soft lids; returns the eye's look axis"""
    dv = np.linalg.norm(V - e, axis=1); n = VN[dv < 1.5 * r].mean(0); n /= np.linalg.norm(n)
    n = n + .25 * fwd; n /= np.linalg.norm(n)
    ring = (dv > .8 * r) & (dv < 1.5 * r); V[ring] += n * (.16 * r * np.sin(np.pi * (dv[ring] - .8 * r) / (.7 * r)))[:, None]
    ins = dv <= .8 * r; V[ins] -= n * (.12 * r * (1 - dv[ins] / (.8 * r)))[:, None]
    return n


def eyeball_part(balls, r, iris='amber'):
    """balls: [(centre, look axis)] -> a glTF part dict named 'eyes'"""
    up = np.array([0, 1., 0]); nu, nv = 48, 32
    th = np.linspace(0, np.pi, nv + 1); ph = np.linspace(0, 2 * np.pi, nu + 1)
    TH, PH = np.meshgrid(th, ph, indexing='ij')
    loc = np.c_[(np.sin(TH) * np.cos(PH)).ravel(), (np.sin(TH) * np.sin(PH)).ravel(), np.cos(TH).ravel()]
    uv = np.c_[(PH / (2 * np.pi)).ravel(), (TH / np.pi).ravel()]
    q = [(i * (nu + 1) + j, (i + 1) * (nu + 1) + j, (i + 1) * (nu + 1) + j + 1, i * (nu + 1) + j + 1) for i in range(nv) for j in range(nu)]
    fs = np.array([(a, b, c) for a, b, c, _ in q] + [(a, c, d) for a, _, c, d in q])
    a = np.linspace(0, 180, 256)[:, None]  # degrees from the look axis, one row per image line
    t = np.clip((a - 11) / 19, 0, 1); col = np.array(IRIS[iris][0]) * (1 - t) + np.array(IRIS[iris][1]) * t
    col = np.where(a < 11, np.array([.02, .015, .01]), col)
    col = np.where((a >= 30) & (a < 36), np.array([.05, .035, .02]), col)
    col = np.where(a >= 36, np.array([.10, .07, .04]), col)
    fib = 1 + .18 * np.random.default_rng(3).standard_normal(64)
    eimg = np.clip(col[:, None, :] * np.where(((a >= 11) & (a < 30))[:, :, None], fib[None, :, None], 1), 0, 1)
    tex = Image.fromarray((eimg * 255).astype(np.uint8)).resize((128, 256))
    EP, EF, EN, EU = [], [], [], []
    for c, n in balls:
        x = np.cross(n, up); x /= np.linalg.norm(x); y = np.cross(n, x); R = np.c_[x, y, n]
        k = sum(len(p) for p in EP); EP.append(c + (loc @ R.T) * r); EN.append(loc @ R.T); EF.append(fs + k); EU.append(uv)
    return {'name': 'eyes', 'P': np.vstack(EP), 'F': np.vstack(EF), 'N': np.vstack(EN), 'UV': np.vstack(EU), 'tex': tex,
            'rough': .08, 'metal': 0.0}
