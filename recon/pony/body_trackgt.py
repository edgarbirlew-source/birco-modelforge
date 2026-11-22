"""Modern track GT look-alike (Edgar's photo 3078c5a0): swan-neck wing, twin hood vents, fender louvres, carbon lower doors, gold wheels. Shared modern body: body_s650.py."""
from .ponybody import Body
from . import body_s650

B = Body(body_s650.keys(gt=True))
field, classify, K = B.field, B.classify, B.K
for _k, _v in K.items():
    if _k.isupper(): globals()[_k] = _v
SIDE_GLASS = K['glass']['side'][0]
