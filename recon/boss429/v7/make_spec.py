# Boss 429 v7 spec from v6's (recon/boss429/v6/spec_boss429_v6.json): identity pass against published 1969 Boss 429 facts
# (sources and the feature-by-feature table in recon/boss429/v7/README.md).
# usage: python3 make_spec.py v6spec.json out.json
import sys, json
S = json.load(open(sys.argv[1]))
S.update(
    fender_peak=dict(h=0.016, xp=0.775, sx=0.045, vee=0.010, vx=0.20, y0=0.05, ramp=0.40),   # '69 "peaked front fender lines",
                                                                                         # "vee'd" hood
    decal_boss=dict(text='BOSS\n429', y=0.86, z=0.585, size=0.072),  # "Boss 429 decals on the front fenders", behind the wheel
    crease_front=dict(y0=-0.70, dz=0.050),                           # body line high at the fender tip, sloping down to the door
    cl_angw=0.06,                                                    # more ring points on the flat side under the raised line
    spoke_w=[0.100, 0.074],                                          # Magnum 500 15x7: broad flat five spokes
    mirror_driver_only=False,                                        # "color keyed dual racing mirrors" (and photo 1 shows both)
)
# track stays at the photo fit (1.49 m); one source gives 59.5 in (1.511 m), others none: listed as unconfirmed in the README
json.dump(S, open(sys.argv[2], 'w'), indent=0)
