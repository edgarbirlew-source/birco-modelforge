"""Modern widebody look-alike (Edgar's photo c263cdb5): blended flares, vented power-dome hood, tall ducktail, quad exits, deep-lip forged wheels. Shared modern body: body_s650.py."""
from .ponybody import Body
from . import body_s650

B = Body(body_s650.keys(gt=False))
field, classify, K = B.field, B.classify, B.K
for _k, _v in K.items():
    if _k.isupper(): globals()[_k] = _v
SIDE_GLASS = K['glass']['side'][0]
