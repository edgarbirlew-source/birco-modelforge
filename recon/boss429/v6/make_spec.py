# Boss 429 v6 spec from v5's (recon/boss429/v5/spec_boss429_v5.json): the three shape faults left after v5.
# Research (recon/boss429/v6/README.md): the '69 face has the high beams at the grille ends and the low beams "nestled in the
# flanking sugar scoops" under "newly peaked front fender lines"; the SportsRoof "capped the sideline with a simulated scoop
# faired into the hop-up" over the rear wheel; overall width 71.3 in.
# usage: python3 make_spec.py v5spec.json out.json
import sys, json
S = json.load(open(sys.argv[1]))
S.update(
    brow=dict(D=0.080, zc=0.635, su=0.050, sd=0.100,           # face set back up to 8 cm under the hood / fender-tip brow
              xin=0.170, xout=0.010),                           # the fender sides stay put (pocket wall over the last 17 cm)
    grille_v5=[1.18, 0.215, 0.648, [0.47, 0.645]],             # outer lamps 5.5 cm inboard so they sit wholly in the pocket
    hopup=dict(y0=-0.70, y1=-1.20, dz=0.045, wtop=0.015),      # side line rises 4.5 cm over the rear quarter, fuller shoulder
    crease_c1=True,                                            # crease lean-in ends without a slope step (zebra line)
    gh_rear=dict(y0=-0.55, y1=-1.95, g=0.235),                 # fastback narrows: greenhouse 10.5 cm a side further in at the tail
)
json.dump(S, open(sys.argv[2], 'w'), indent=0)
