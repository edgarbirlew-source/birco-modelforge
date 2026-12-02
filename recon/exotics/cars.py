# Car specs for recon/exotics/exotic_g1.py. Metres, x right, y nose, z up; y = 0 sits inside the greenhouse.
# SIZE: published figures (sources in recon/exotics/SPECS.md); length, width, height, wheelbase, track and tyre sizes are the
# real car's. SHAPE: profile curves drawn to each car's design (no photo pixels, no badges, no makers' marks); where a number
# below is not a published figure it is a design estimate and SPECS.md says so.
IN = 0.0254
GULF_BLUE = (118, 186, 226)
GULF_ORANGE = (244, 123, 32)
# Each car's own default colour (Edgar 2026-11-29: Gulf blue/orange is the GT40's scheme, an option only here).
TORCH_RED = (196, 18, 28)          # C8 Stingray launch colour
RIVERSIDE_RED = (150, 18, 24)      # 1963 Sting Ray
ROSSO_CORSA = (200, 14, 14)        # F40
GIALLO_MODENA = (246, 196, 18)     # 458 Italia
LIQUID_SILVER = (178, 182, 188)    # C-X75 show car silver
SHOW_WHITE = (238, 238, 236)       # GT90 show car
BRONZE = (168, 104, 58)            # Stratos Zero metallic bronze (option)
ERMINE_WHITE = (236, 234, 226)     # 1963 Sting Ray white
# Edgar 2026-11-29: 'just give me red sports cars or white sports cars and let us pick the colour' -> red or white defaults


def tyre(w_mm, aspect, rim_in):
    """tyre radius and width (m) from a size code such as 245/35 R19"""
    return ((rim_in * 25.4 + 2 * w_mm * aspect / 100) / 2000.0, w_mm / 1000.0)


def axle(L, front_overhang, wb, track_f, track_r, tf, tr):
    nose = L / 2; yf = nose - front_overhang; yr = yf - wb
    return dict(nose=nose, tail=-L / 2, wheel_front=(track_f / 2, yf, tf[0]), wheel_rear=(track_r / 2, yr, tr[0]),
                tyre_front=tf, tyre_rear=tr)


# ------------------------------------------------------------------ Corvette look-alike 1: mid-engine C8-style coupe
def c8():
    tf, tr = tyre(245, 35, 19), tyre(305, 30, 20)
    S = axle(4.630, 1.000, 2.722, 1.648, 1.586, tf, tr)        # nose +2.315 / tail -2.315; axles +1.315 / -1.407
    S.update(
        name='mid_engine_american_gt', label='American Mid-Engine GT (C8-style)',
        rim_d=19.5 * IN, arch_front=0.40, arch_rear=0.42, arch_sides=96, arch_sy=1.0,
        # centre top of the lower body: sharp low nose, front lid rising to the cowl, cabin belt, long high engine deck, Kamm tail
        ZT=[(2.34, 0.36), (2.31, 0.44), (2.26, 0.51), (2.16, 0.570), (2.00, 0.625), (1.75, 0.695), (1.45, 0.765), (1.15, 0.815),
            (0.90, 0.845), (0.60, 0.870), (0.20, 0.890), (-0.30, 0.905), (-0.80, 0.930), (-1.30, 0.965), (-1.80, 0.990),
            (-2.15, 1.000), (-2.28, 0.990), (-2.32, 0.95), (-2.34, 0.88)],
        ZB=[(2.34, 0.26), (2.30, 0.17), (2.22, 0.14), (1.90, 0.115), (0.0, 0.110), (-1.80, 0.118), (-2.05, 0.170), (-2.22, 0.26),
            (-2.34, 0.34)],
        HW=[(2.34, 0.30), (2.30, 0.52), (2.22, 0.72), (2.12, 0.84), (1.95, 0.920), (1.70, 0.952), (1.30, 0.955), (0.95, 0.935),
            (0.50, 0.915), (0.0, 0.915), (-0.50, 0.940), (-1.00, 0.962), (-1.50, 0.967), (-1.95, 0.960), (-2.20, 0.945), (-2.34, 0.915)],
        FB=[(2.34, 0.0), (2.15, 0.030), (1.85, 0.050), (1.45, 0.058), (1.10, 0.040), (0.85, 0.0), (-0.40, 0.0), (-0.75, 0.025),
            (-1.15, 0.050), (-1.60, 0.055), (-2.10, 0.040), (-2.34, 0.025)],
        UC=[(2.4, 0.80), (-2.4, 0.84)],
        HC=[(1.10, 0.0), (0.78, 0.0), (0.74, 0.006), (0.66, 0.040), (0.52, 0.105), (0.34, 0.185), (0.16, 0.250), (-0.02, 0.300),
            (-0.20, 0.325), (-0.38, 0.330), (-0.56, 0.318), (-0.74, 0.285), (-0.92, 0.225), (-1.10, 0.150), (-1.30, 0.080),
            (-1.50, 0.030), (-1.66, 0.006), (-1.72, 0.0), (-2.4, 0.0)],
        gh_inset=0.21, tumble=0.40, roof_full=0.330,
        NT=6.5, NB=3.8, ZC=0.42,                        # crisp, flat-sided C8 section (Edgar: v1 read like a C6/C7)
        door=(0.86, -0.50), zsill=0.24,
        rear_glass=(-0.92, -1.10, 0.30),
        paint=TORCH_RED, orange=GULF_ORANGE, metal=0.25,
        interior=dict(y_seat=-0.35, y_dash=0.55, z_dash=0.82, hw=0.78, y_front=0.75, y_rear=-0.80, x_seat=0.36),
        front=dict(
            lamps=[dict(q=[(0.46, 0.640), (0.90, 0.675), (0.93, 0.725), (0.52, 0.700)], depth=0.045, nu=18, nv=6,
                        strips=[[(0.05, 0.25), (0.55, 0.30), (0.95, 0.45)]], projectors=[(0.62, 0.55, 0.030), (0.80, 0.58, 0.026)])],
            intakes=[dict(q=[(0.50, 0.22), (0.93, 0.25), (0.92, 0.50), (0.56, 0.43)], depth=0.10, hbars=3, name='grille_side')],
            centre=[dict(q=[(-0.42, 0.18), (0.42, 0.18), (0.36, 0.36), (-0.36, 0.36)], depth=0.09, hbars=2)],
            hood_vents=[dict(q=[(0.18, 2.08), (0.44, 2.04), (0.46, 1.90), (0.22, 1.93)], depth=0.03)],
            splitter=dict(w=1.70, z=0.15, zb=0.115)),
        side=dict(scoops=[dict(q=[(-0.36, 0.44), (-1.06, 0.52), (-1.02, 0.86), (-0.62, 0.80)], depth=0.14, fins=0)], skirt=True),   # big C8 door-to-quarter intake
        rear=dict(
            lamps=[dict(q=[(0.50, 0.860), (0.92, 0.845), (0.92, 0.905), (0.48, 0.915)], depth=0.032, nu=16, nv=5),
                   dict(q=[(0.62, 0.740), (0.92, 0.735), (0.92, 0.795), (0.60, 0.800)], depth=0.030, nu=12, nv=5)],
            grille=dict(q=[(0.86, 0.34), (-0.86, 0.34), (-0.80, 0.66), (0.80, 0.66)], depth=0.10, bars=7),
            exhausts=[dict(x=0.50, z=0.40, r=0.045, dy=0.12), dict(x=0.63, z=0.40, r=0.045, dy=0.12)],
            diffuser=dict(w=1.60, fins=6, gap=0.25)),
        engine_glass=dict(y0=-1.18, y1=-1.96, xin=0.36),
        ducktail=dict(y0=-2.10, y1=-2.30, hx=0.82, h=0.035),
        front_lid=dict(yn=2.18, hx=0.58),
        mirror=dict(back=0.02, reach=0.07, drop=0.06, size=(0.17, 0.07, 0.075)),
        wheel=dict(spokes=5, style='twin', mat='wheel_gunmetal', centre_lock=False, twist=0.010),
        caliper=(200, 30, 30),
        livery_gulf=dict(hw=0.13, segs=[(2.27, 0.84), (-0.04, -0.88), (-2.00, -2.31)]),
        sources='SPECS.md#c8',
    )
    return S


# ------------------------------------------------------------------ Ferrari look-alike 1: F40-style (1987) twin-turbo berlinetta
def f40():
    tf, tr = tyre(245, 40, 17), tyre(335, 35, 17)
    S = axle(4.358, 0.930, 2.450, 1.595, 1.610, tf, tr)        # nose +2.179 / tail -2.179; axles +1.249 / -1.201
    S.update(
        name='twin_turbo_berlinetta', label='Twin-Turbo Berlinetta (F40-style)',
        rim_d=17 * IN, arch_front=0.385, arch_rear=0.405, arch_sides=96, arch_sy=1.0,
        ZT=[(2.20, 0.34), (2.17, 0.41), (2.10, 0.465), (1.95, 0.515), (1.70, 0.575), (1.40, 0.635), (1.10, 0.690), (0.80, 0.735),
            (0.55, 0.760), (0.20, 0.780), (-0.30, 0.800), (-0.80, 0.845), (-1.30, 0.885), (-1.80, 0.915), (-2.08, 0.925),
            (-2.18, 0.915), (-2.22, 0.88)],
        ZB=[(2.20, 0.22), (2.16, 0.16), (2.08, 0.13), (1.95, 0.12), (0.0, 0.110), (-1.90, 0.12), (-2.10, 0.20), (-2.20, 0.30)],
        HW=[(2.20, 0.38), (2.16, 0.60), (2.06, 0.80), (1.90, 0.905), (1.60, 0.950), (1.25, 0.960), (0.90, 0.930), (0.40, 0.900),
            (0.0, 0.900), (-0.50, 0.940), (-1.00, 0.975), (-1.40, 0.985), (-1.90, 0.975), (-2.20, 0.950)],
        FB=[(2.20, 0.0), (2.00, 0.030), (1.60, 0.050), (1.20, 0.050), (0.80, 0.020), (0.50, 0.0), (-0.40, 0.0), (-0.80, 0.030),
            (-1.20, 0.050), (-1.70, 0.050), (-2.20, 0.030)],
        UC=[(2.4, 0.80), (-2.4, 0.84)],
        HC=[(0.95, 0.0), (0.60, 0.0), (0.56, 0.006), (0.48, 0.045), (0.34, 0.120), (0.18, 0.200), (0.02, 0.262), (-0.15, 0.305),
            (-0.32, 0.324), (-0.50, 0.318), (-0.68, 0.290), (-0.86, 0.240), (-1.05, 0.180), (-1.25, 0.120), (-1.45, 0.068),
            (-1.65, 0.028), (-1.80, 0.007), (-1.86, 0.0), (-2.4, 0.0)],
        gh_inset=0.20, tumble=0.40, roof_full=0.324,
        NT=5.0, NB=3.4, ZC=0.40,
        door=(0.64, -0.46), zsill=0.24,
        rear_glass=(-0.55, -0.68, 0.30),
        paint=ROSSO_CORSA, orange=GULF_ORANGE, metal=0.15,
        interior=dict(y_seat=-0.35, y_dash=0.40, z_dash=0.74, hw=0.78, y_front=0.60, y_rear=-0.75, x_seat=0.36),
        front=dict(
            lamps=[dict(q=[(0.52, 0.470), (0.88, 0.495), (0.88, 0.540), (0.55, 0.525)], depth=0.04, nu=14, nv=6,
                        strips=[], projectors=[(0.25, 0.5, 0.032), (0.55, 0.5, 0.032), (0.82, 0.5, 0.026)])],
            intakes=[dict(q=[(0.55, 0.20), (0.82, 0.21), (0.81, 0.32), (0.57, 0.31)], depth=0.08, hbars=2, name='grille_side')],
            centre=[dict(q=[(-0.42, 0.20), (0.42, 0.20), (0.38, 0.34), (-0.38, 0.34)], depth=0.09, hbars=2)],
            hood_vents=[dict(q=[(0.10, 1.62), (0.26, 1.62), (0.22, 1.25), (0.14, 1.25)], depth=0.035),          # NACA ducts
                        dict(q=[(0.18, 2.02), (0.50, 1.98), (0.50, 1.90), (0.20, 1.93)], depth=0.03, slats=3)],
            splitter=dict(w=1.72, z=0.14, zb=0.11)),
        side_glass_rear=-0.52,
        side=dict(scoops=[dict(q=[(0.30, 0.52), (-0.10, 0.52), (-0.10, 0.60), (0.30, 0.56)], depth=0.05),           # door NACA duct
                          dict(q=[(-0.62, 0.80), (-1.02, 0.82), (-1.00, 0.89), (-0.66, 0.88)], depth=0.10, min_dot=0.05),
                          dict(q=[(-0.55, 0.36), (-0.82, 0.36), (-0.82, 0.54), (-0.60, 0.52)], depth=0.10)], skirt=True),
        rear=dict(
            round_lamps=[(0.73, 0.74, 0.060), (0.53, 0.74, 0.060)],
            grille=dict(q=[(0.90, 0.36), (-0.90, 0.36), (-0.88, 0.64), (0.88, 0.64)], depth=0.10, bars=6),
            exhausts=[dict(x=0.0, z=0.47, r=0.042, mirror=False, dy=0.10), dict(x=0.10, z=0.47, r=0.042, dy=0.10)],
            diffuser=dict(w=1.50, fins=5, gap=0.20),
            louvres=dict(y0=-0.78, y1=-1.78, xin=0.30, hx=0.42, n=10, w=0.030)),
        wing=dict(kind='plates', y=-2.02, z=1.08, chord=0.30, span=1.84, aoa=0.10, mat='paint_body'),
        front_lid=dict(yn=2.10, hx=0.66),
        engine_lid=dict(y0=-0.70, y1=-1.86, hx=0.55),
        mirror=dict(back=0.02, reach=0.06, drop=0.04, size=(0.13, 0.06, 0.065)),
        wheel=dict(spokes=5, style='single', mat='wheel_silver', centre_lock=True, thick=1.9, twist=0.0),
        caliper=(40, 40, 44),
        livery_gulf=dict(hw=0.13, segs=[(2.15, 0.64), (-0.08, -0.50), (-1.90, -2.15)]),
        game_lod=(0.55, 0.64),                                       # --q, --qbody for the game copy (LOD0 under 100k, smooth gate)
        sources='SPECS.md#f40',
    )
    return S


# ------------------------------------------------------------------ Ferrari look-alike 2: 458-style (2009) mid-engine V8
def f458():
    tf, tr = tyre(235, 35, 20), tyre(295, 35, 20)
    S = axle(4.527, 0.970, 2.650, 1.67, 1.61, tf, tr)          # track not published in our sources: estimate 1.67 / 1.61
    S.update(
        name='italian_v8_berlinetta', label='Italian V8 Berlinetta (458-style)',
        rim_d=20 * IN, arch_front=0.40, arch_rear=0.42, arch_sides=96, arch_sy=1.0,
        ZT=[(2.29, 0.36), (2.26, 0.44), (2.20, 0.50), (2.08, 0.56), (1.90, 0.62), (1.65, 0.690), (1.40, 0.750), (1.15, 0.795),
            (0.90, 0.828), (0.60, 0.852), (0.20, 0.868), (-0.30, 0.880), (-0.80, 0.905), (-1.30, 0.940), (-1.80, 0.960),
            (-2.10, 0.962), (-2.22, 0.945), (-2.27, 0.90), (-2.29, 0.82)],
        ZB=[(2.29, 0.26), (2.25, 0.17), (2.18, 0.13), (1.90, 0.115), (0.0, 0.110), (-1.80, 0.118), (-2.05, 0.170), (-2.20, 0.25),
            (-2.29, 0.33)],
        HW=[(2.29, 0.28), (2.25, 0.54), (2.18, 0.73), (2.05, 0.865), (1.85, 0.930), (1.55, 0.955), (1.25, 0.955), (0.90, 0.925),
            (0.45, 0.900), (0.0, 0.905), (-0.50, 0.930), (-1.00, 0.962), (-1.50, 0.968), (-1.95, 0.955), (-2.20, 0.930), (-2.29, 0.900)],
        FB=[(2.29, 0.000), (2.10, 0.022), (1.75, 0.037), (1.35, 0.040), (1.00, 0.022), (0.75, 0.000), (-0.40, 0.000), (-0.75, 0.030),
            (-1.15, 0.060), (-1.60, 0.065), (-2.10, 0.040), (-2.29, 0.020)],
        UC=[(2.4, 0.78), (-2.4, 0.84)],
        HC=[(1.10, 0.0), (0.80, 0.0), (0.76, 0.006), (0.68, 0.040), (0.54, 0.105), (0.36, 0.185), (0.18, 0.250), (0.0, 0.298),
            (-0.18, 0.325), (-0.36, 0.333), (-0.54, 0.322), (-0.72, 0.290), (-0.92, 0.230), (-1.12, 0.160), (-1.34, 0.090),
            (-1.56, 0.035), (-1.72, 0.008), (-1.78, 0.0), (-2.4, 0.0)],
        gh_inset=0.22, tumble=0.42, roof_full=0.333,
        NT=4.0, NB=3.4, ZC=0.40,
        door=(0.84, -0.46), zsill=0.24,
        rear_glass=(-0.88, -1.06, 0.30),
        paint=ROSSO_CORSA, orange=GULF_ORANGE, metal=0.25,
        interior=dict(y_seat=-0.35, y_dash=0.58, z_dash=0.80, hw=0.78, y_front=0.78, y_rear=-0.80, x_seat=0.36),
        front=dict(
            lamps=[dict(q=[(0.46, 0.630), (0.80, 0.680), (0.84, 0.745), (0.52, 0.695)], depth=0.05, nu=18, nv=6,
                        strips=[[(0.05, 0.2), (0.6, 0.25), (0.95, 0.4)]], projectors=[(0.55, 0.6, 0.030), (0.78, 0.65, 0.028)]),
                   dict(q=[(0.76, 0.500), (0.83, 0.515), (0.84, 0.665), (0.78, 0.655)], depth=0.04, nu=6, nv=10,
                        strips=[[(0.5, 0.06), (0.5, 0.94)]])],
            intakes=[dict(q=[(0.60, 0.22), (0.84, 0.25), (0.83, 0.42), (0.63, 0.41)], depth=0.08, slats=4, name='grille_side')],
            centre=[dict(q=[(-0.54, 0.20), (0.54, 0.20), (0.50, 0.44), (-0.50, 0.44)], depth=0.10, hbars=1, vbars=0)],
            splitter=dict(w=1.60, z=0.15, zb=0.115)),
        side=dict(scoops=[dict(q=[(-0.47, 0.48), (-0.80, 0.50), (-0.78, 0.62), (-0.50, 0.61)], depth=0.08)], skirt=False),
        rear=dict(
            round_lamps=[(0.70, 0.82, 0.080)],
            grille=dict(q=[(0.86, 0.34), (-0.86, 0.34), (-0.80, 0.64), (0.80, 0.64)], depth=0.10, bars=7),
            exhausts=[dict(x=0.0, z=0.54, r=0.050, mirror=False, dy=0.10), dict(x=0.10, z=0.42, r=0.050, dy=0.10)],
            diffuser=dict(w=1.55, fins=6, gap=0.25),
            deck_vents=[dict(q=[(0.40, -1.20), (0.62, -1.20), (0.60, -1.75), (0.42, -1.75)], depth=0.03, slats=6)]),
        engine_glass=dict(y0=-1.12, y1=-1.82, xin=0.40),
        ducktail=dict(y0=-2.06, y1=-2.26, hx=0.80, h=0.030),
        front_lid=dict(yn=2.16, hx=0.55),
        mirror=dict(back=0.02, reach=0.07, drop=0.06, size=(0.16, 0.07, 0.075)),
        wheel=dict(spokes=5, style='twin', mat='wheel_silver', centre_lock=False, twist=0.012),
        caliper=(232, 190, 20),
        livery_gulf=dict(hw=0.13, segs=[(2.22, 0.84), (-0.08, -0.85), (-1.90, -2.27)]),
        sources='SPECS.md#f458',
    )
    return S


# ------------------------------------------------------------------ Concept 1: Jaguar C-X75 (2010 Paris show car)
def cx75():
    tf, tr = tyre(265, 30, 21), tyre(365, 25, 22)
    S = axle(4.647, 0.980, 2.725, 1.70, 1.66, tf, tr)          # track not published: estimate
    S.update(
        name='jaguar_cx75_concept', label='Jaguar C-X75 concept (2010)',
        rim_d=21.5 * IN, arch_front=0.415, arch_rear=0.44, arch_sides=96, arch_sy=1.0,
        ZT=[(2.35, 0.31), (2.31, 0.39), (2.25, 0.44), (2.10, 0.49), (1.90, 0.535), (1.60, 0.590), (1.30, 0.640), (1.00, 0.690),
            (0.70, 0.730), (0.30, 0.765), (-0.20, 0.785), (-0.70, 0.800), (-1.20, 0.805), (-1.70, 0.795), (-2.05, 0.770),
            (-2.25, 0.73), (-2.32, 0.67), (-2.35, 0.60)],
        ZB=[(2.35, 0.24), (2.30, 0.15), (2.20, 0.12), (0.0, 0.105), (-1.90, 0.12), (-2.15, 0.20), (-2.35, 0.32)],
        HW=[(2.35, 0.32), (2.30, 0.56), (2.20, 0.77), (2.05, 0.905), (1.80, 0.980), (1.40, 1.000), (1.05, 0.960), (0.70, 0.900),
            (0.20, 0.880), (-0.30, 0.900), (-0.80, 0.960), (-1.20, 1.005), (-1.60, 1.010), (-2.00, 0.970), (-2.25, 0.880), (-2.35, 0.800)],
        FB=[(2.35, 0.000), (2.10, 0.030), (1.75, 0.055), (1.35, 0.060), (1.00, 0.035), (0.70, 0.000), (-0.50, 0.000), (-0.85, 0.050),
            (-1.20, 0.110), (-1.55, 0.120), (-1.95, 0.090), (-2.35, 0.040)],
        UC=[(2.4, 0.84), (-2.4, 0.86)],
        HC=[(1.20, 0.0), (0.95, 0.0), (0.90, 0.010), (0.80, 0.060), (0.62, 0.160), (0.42, 0.250), (0.20, 0.320), (0.0, 0.365),
            (-0.25, 0.390), (-0.50, 0.385), (-0.75, 0.345), (-1.00, 0.275), (-1.25, 0.190), (-1.50, 0.108), (-1.75, 0.042),
            (-1.92, 0.008), (-1.98, 0.0), (-2.5, 0.0)],
        gh_inset=0.27, tumble=0.40, roof_full=0.390,
        NT=3.1, NB=3.2, ZC=0.42,
        door=(0.90, -0.42), zsill=0.24,
        rear_glass=(-1.00, -1.40, 0.28),
        paint=SHOW_WHITE, orange=GULF_ORANGE, metal=0.65,
        interior=dict(y_seat=-0.30, y_dash=0.62, z_dash=0.76, hw=0.70, y_front=0.85, y_rear=-0.75, x_seat=0.34),
        front=dict(
            lamps=[dict(q=[(0.46, 0.475), (0.88, 0.525), (0.90, 0.560), (0.50, 0.515)], depth=0.04, nu=18, nv=5,
                        strips=[[(0.04, 0.5), (0.96, 0.55)]])],
            intakes=[dict(q=[(0.50, 0.17), (0.86, 0.20), (0.86, 0.32), (0.54, 0.29)], depth=0.08, slats=5, diag=0.1, name='grille_side')],
            centre=[dict(q=[(-0.36, 0.15), (0.36, 0.15), (0.31, 0.40), (-0.31, 0.40)], depth=0.11, hbars=0, vbars=11)],
            splitter=dict(w=1.80, z=0.14, zb=0.10)),
        side=dict(scoops=[dict(q=[(-0.40, 0.40), (-0.88, 0.45), (-0.86, 0.62), (-0.46, 0.57)], depth=0.12, fins=3, lean=0.05)], skirt=True),
        rear=dict(
            lamps=[dict(q=[(0.38, 0.680), (0.86, 0.650), (0.86, 0.690), (0.38, 0.715)], depth=0.03, nu=18, nv=4)],
            grille=dict(q=[(0.50, 0.30), (-0.50, 0.30), (-0.42, 0.56), (0.42, 0.56)], depth=0.12, bars=6),
            exhausts=[dict(x=0.62, z=0.34, r=0.045, dy=0.12)],
            diffuser=dict(w=1.80, fins=8, gap=0.20),
            deck_vents=[dict(q=[(0.25, -1.55), (0.55, -1.55), (0.55, -2.00), (0.25, -2.00)], depth=0.035, slats=7)]),
        front_lid=dict(yn=2.20, hx=0.50),
        mirror=dict(back=0.0, reach=0.10, drop=0.05, size=(0.14, 0.06, 0.06)),
        wheel=dict(spokes=10, style='y', mat='wheel_silver', centre_lock=True, twist=0.05),
        caliper=(230, 230, 230),
        livery_gulf=dict(hw=0.12, segs=[(2.22, 0.98), (0.10, -0.95), (-2.05, -2.33)]),
        game_lod=(0.62, 0.73),                                       # --q, --qbody for the game copy (LOD0 under 100k, smooth gate)
        sources='SPECS.md#cx75',
    )
    return S


# ------------------------------------------------------------------ Concept 2: Ford GT90 (1995 Detroit show car), New Edge
def gt90():
    tf, tr = tyre(255, 40, 18), tyre(335, 35, 19)              # tyre sizes not published in our sources: estimate
    S = axle(4.470, 0.750, 2.946, 1.66, 1.64, tf, tr)          # track not published: estimate
    S.update(
        name='ford_gt90_concept', label='Ford GT90 concept (1995)',
        rim_d=18.5 * IN, arch_front=0.40, arch_rear=0.425, arch_sides=6, arch_sy=1.0,
        ZT=[(2.26, 0.33), (2.22, 0.41), (2.15, 0.465), (2.00, 0.515), (1.80, 0.565), (1.50, 0.625), (1.20, 0.680), (0.90, 0.725),
            (0.60, 0.765), (0.20, 0.795), (-0.30, 0.815), (-0.80, 0.845), (-1.30, 0.875), (-1.80, 0.895), (-2.10, 0.900),
            (-2.20, 0.88), (-2.24, 0.80)],
        ZB=[(2.26, 0.24), (2.20, 0.15), (2.10, 0.12), (0.0, 0.110), (-1.90, 0.12), (-2.10, 0.19), (-2.24, 0.30)],
        HW=[(2.26, 0.40), (2.22, 0.60), (2.12, 0.79), (1.95, 0.905), (1.70, 0.960), (1.40, 0.975), (1.00, 0.950), (0.50, 0.920),
            (0.0, 0.925), (-0.50, 0.950), (-1.00, 0.975), (-1.50, 0.980), (-1.95, 0.970), (-2.24, 0.940)],
        FB=[(2.26, 0.000), (2.00, 0.018), (1.60, 0.025), (1.20, 0.022), (0.80, 0.000), (-0.40, 0.000), (-0.80, 0.030), (-1.30, 0.050),
            (-1.80, 0.045), (-2.24, 0.030)],
        UC=[(2.4, 0.80), (-2.4, 0.84)],
        HC=[(1.00, 0.0), (0.70, 0.0), (0.66, 0.006), (0.58, 0.040), (0.44, 0.110), (0.28, 0.190), (0.10, 0.258), (-0.10, 0.300),
            (-0.30, 0.322), (-0.50, 0.318), (-0.70, 0.288), (-0.90, 0.232), (-1.10, 0.168), (-1.30, 0.102), (-1.50, 0.046),
            (-1.66, 0.010), (-1.72, 0.0), (-2.4, 0.0)],
        gh_inset=0.18, tumble=0.36, roof_full=0.322,
        NT=5.6, NB=3.6, ZC=0.40,
        door=(0.70, -0.52), zsill=0.24,
        rear_glass=(-0.80, -1.05, 0.28),
        paint=SHOW_WHITE, orange=GULF_ORANGE, metal=0.15,
        interior=dict(y_seat=-0.38, y_dash=0.48, z_dash=0.78, hw=0.78, y_front=0.68, y_rear=-0.82, x_seat=0.36),
        front=dict(
            lamps=[dict(q=[(0.40, 0.520), (0.80, 0.545), (0.79, 0.610), (0.70, 0.615)], depth=0.045, nu=14, nv=6,
                        strips=[[(0.06, 0.3), (0.94, 0.35)]], projectors=[(0.45, 0.5, 0.028), (0.70, 0.5, 0.028)])],
            intakes=[dict(q=[(0.52, 0.18), (0.86, 0.20), (0.85, 0.36), (0.60, 0.34)], depth=0.08, hbars=2, name='grille_side')],
            centre=[dict(q=[(-0.46, 0.17), (0.46, 0.17), (0.28, 0.42), (-0.28, 0.42)], depth=0.11, hbars=3)],
            hood_vents=[dict(q=[(0.08, 1.92), (0.52, 1.80), (0.44, 1.58), (0.10, 1.66)], depth=0.04, slats=4)],
            splitter=dict(w=1.70, z=0.14, zb=0.11)),
        side=dict(scoops=[dict(q=[(-0.56, 0.36), (-1.04, 0.42), (-1.02, 0.80), (-0.58, 0.60)], depth=0.12, fins=3, lean=0.10)], skirt=True),
        rear=dict(
            lamps=[dict(q=[(0.30, 0.800), (0.92, 0.775), (0.92, 0.835), (0.28, 0.852)], depth=0.032, nu=18, nv=5)],
            grille=dict(q=[(0.82, 0.32), (-0.82, 0.32), (-0.76, 0.64), (0.76, 0.64)], depth=0.10, bars=7),
            exhausts=[dict(x=0.06, z=0.50, r=0.040, dy=0.10), dict(x=0.06, z=0.40, r=0.040, dy=0.10)],
            diffuser=dict(w=1.60, fins=6, gap=0.25),
            louvres=dict(y0=-1.12, y1=-1.85, xin=0.32, hx=0.42, n=7)),
        ducktail=dict(y0=-1.98, y1=-2.20, hx=0.85, h=0.045),
        front_lid=dict(yn=2.12, hx=0.62),
        engine_lid=dict(y0=-1.05, y1=-1.92, hx=0.50),
        mirror=dict(back=0.02, reach=0.08, drop=0.05, size=(0.15, 0.06, 0.07)),
        wheel=dict(spokes=6, style='single', mat='wheel_polished', centre_lock=False, thick=1.5, twist=0.02),
        caliper=(40, 40, 44),
        livery_gulf=dict(hw=0.13, segs=[(2.20, 0.74), (-0.05, -0.75), (-1.92, -2.20)]),
        sources='SPECS.md#gt90',
    )
    return S


# ------------------------------------------------------------------ Corvette look-alike 2: '63 split-window Sting Ray style, front-engine
def c2():
    tf = tr = (0.343, 0.175)                                    # 6.70-15 bias-ply: about 27 in diameter, 6.9 in section
    S = axle(4.453, 0.840, 2.489, 1.435, 1.454, tf, tr)        # nose +2.227 / tail -2.227; axles +1.387 / -1.102
    S.update(
        name='split_window_sting_coupe', label="Split-Window Sting Coupe ('63 Corvette-style)",
        rim_d=15 * IN, arch_front=0.40, arch_rear=0.40, arch_sides=96, arch_sy=1.0,
        ZT=[(2.25, 0.52), (2.22, 0.59), (2.16, 0.645), (2.05, 0.690), (1.85, 0.730), (1.60, 0.760), (1.30, 0.775), (1.00, 0.785),
            (0.70, 0.785), (0.40, 0.805), (0.10, 0.820), (-0.30, 0.835), (-0.80, 0.845), (-1.30, 0.850), (-1.70, 0.840),
            (-2.00, 0.815), (-2.16, 0.78), (-2.22, 0.72), (-2.25, 0.62)],
        ZB=[(2.25, 0.36), (2.20, 0.25), (2.10, 0.19), (1.80, 0.16), (0.0, 0.150), (-1.70, 0.16), (-2.00, 0.20), (-2.18, 0.28),
            (-2.25, 0.38)],
        HW=[(2.25, 0.30), (2.20, 0.50), (2.10, 0.68), (1.95, 0.790), (1.70, 0.850), (1.35, 0.870), (0.95, 0.860), (0.50, 0.850),
            (0.0, 0.855), (-0.50, 0.870), (-1.00, 0.884), (-1.40, 0.884), (-1.80, 0.860), (-2.10, 0.800), (-2.25, 0.720)],
        FB=[(2.25, 0.03), (2.18, 0.07), (2.05, 0.10), (1.80, 0.125), (1.40, 0.130), (1.00, 0.120), (0.70, 0.085), (0.45, 0.045),
            (0.20, 0.015), (-0.50, 0.015), (-0.80, 0.035), (-1.10, 0.060), (-1.50, 0.060), (-1.90, 0.040), (-2.25, 0.015)],   # long level fender peaks
        UC=[(2.4, 0.78), (-2.4, 0.80)],
        HC=[(0.70, 0.0), (0.28, 0.0), (0.24, 0.008), (0.14, 0.070), (0.00, 0.170), (-0.14, 0.270), (-0.28, 0.350), (-0.42, 0.400),
            (-0.58, 0.420), (-0.76, 0.412), (-0.96, 0.375), (-1.16, 0.310), (-1.36, 0.225), (-1.54, 0.140), (-1.70, 0.068),
            (-1.82, 0.020), (-1.88, 0.0), (-2.5, 0.0)],
        gh_inset=0.19, tumble=0.30, roof_full=0.420,
        NT=3.4, NB=3.0, ZC=0.46,
        door=(0.24, -0.70), zsill=0.28,
        rear_glass=(-0.98, -1.58, 0.22),
        split_rear=dict(y0=-0.96, y1=-1.60, w=0.055),
        paint=ERMINE_WHITE, orange=GULF_ORANGE, metal=0.2,
        drive=-1,
        interior=dict(y_seat=-0.40, y_dash=0.08, z_dash=0.76, hw=0.70, y_front=0.22, y_rear=-0.72, x_seat=0.28, lift=0.04),
        front=dict(
            centre=[dict(q=[(-0.52, 0.30), (0.52, 0.30), (0.46, 0.42), (-0.46, 0.42)], depth=0.08, hbars=3)],
            round_lamps=[(0.58, 0.30, 0.030)],
            hood_vents=[dict(q=[(0.18, 1.45), (0.36, 1.45), (0.36, 1.10), (0.20, 1.10)], depth=0.015, slats=3)]),
        side=dict(scoops=[dict(q=[(0.92, 0.50), (0.68, 0.50), (0.68, 0.66), (0.92, 0.66)], depth=0.03, fins=3, lean=0.0, fin_r=0.006)],
                  skirt=False),
        rear=dict(
            round_lamps=[(0.40, 0.64, 0.050), (0.62, 0.64, 0.050)],
            exhausts=[dict(x=0.42, z=0.24, r=0.032, dy=0.06)]),
        blades=[dict(face='front', pts=[(0.24, 0.43), (0.45, 0.445), (0.66, 0.46), (0.80, 0.47)], r=0.016),
                dict(face='rear', pts=[(0.18, 0.49), (0.42, 0.50), (0.66, 0.51), (0.80, 0.51)], r=0.016)],
        front_lid=dict(yc=0.34, yn=2.05, hx=0.42),
        lamp_doors=[[(0.50, 2.02), (0.80, 1.98), (0.80, 1.80), (0.50, 1.83)]],     # hidden headlamp pods in the fender tops
        mirror=dict(back=-0.10, reach=0.06, drop=0.05, size=(0.10, 0.05, 0.065)),
        wheel=dict(spokes=8, style='single', mat='wheel_polished', centre_lock=True, nut_sides=3, thick=0.8, twist=0.0),
        caliper=(60, 60, 62),
        livery_gulf=dict(hw=0.13, segs=[(2.18, 0.32), (-0.30, -0.92), (-1.64, -2.20)]),
        game_lod=(0.62, 0.68),                                       # --q, --qbody for the game copy (LOD0 under 100k)
        sources='SPECS.md#c2',
    )
    return S


# ------------------------------------------------------------------ Concept 3: Lancia Stratos Zero (Bertone, 1970), extreme wedge
def stratos0():
    tf, tr = tyre(185, 60, 13), tyre(225, 55, 14)              # tyre sizes not published in our sources: estimate
    S = axle(3.580, 0.660, 2.220, 1.36, 1.36, tf, tr)          # nose +1.79 / tail -1.79; track not published: estimate (width 1.727)
    S.update(
        name='lancia_stratos_zero_concept', label='Lancia Stratos Zero concept (1970)',
        rim_d=14 * IN, arch_front=0.30, arch_rear=0.325, arch_sides=96, arch_sy=1.0,
        ZT=[(1.81, 0.26), (1.76, 0.31), (1.66, 0.38), (1.50, 0.46), (1.30, 0.545), (1.10, 0.600), (0.95, 0.620), (0.60, 0.630),
            (0.20, 0.635), (-0.20, 0.640), (-0.60, 0.648), (-1.00, 0.660), (-1.40, 0.668), (-1.62, 0.664), (-1.72, 0.645), (-1.77, 0.61),
            (-1.81, 0.54)],      # one straight wedge from a nose 26 cm off the ground (Edgar: short nose, real 84 cm wedge)
        ZB=[(1.81, 0.18), (1.75, 0.12), (1.60, 0.10), (0.0, 0.095), (-1.55, 0.10), (-1.72, 0.16), (-1.81, 0.26)],
        HW=[(1.81, 0.61), (1.77, 0.739), (1.65, 0.822), (1.4, 0.854), (1.0, 0.859), (0.5, 0.845), (0.0, 0.845), (-0.5, 0.854), (-1.0, 0.863), (-1.4, 0.860), (-1.65, 0.840), (-1.81, 0.790)],
        FB=[(1.81, 0.0), (1.40, 0.010), (1.10, 0.015), (0.80, 0.0), (-0.70, 0.0), (-1.10, 0.010), (-1.81, 0.0)],     # flat sides, no fender humps
        UC=[(2.0, 0.86), (-2.0, 0.86)],
        HC=[(1.30, 0.0), (0.98, 0.0), (0.94, 0.004), (0.80, 0.028), (0.50, 0.075), (0.20, 0.125), (-0.05, 0.168), (-0.22, 0.196),
            (-0.34, 0.205), (-0.46, 0.196), (-0.60, 0.160), (-0.74, 0.100), (-0.86, 0.040), (-0.94, 0.008), (-0.98, 0.0), (-2.0, 0.0)],
        gh_inset=0.24, tumble=0.55, roof_full=0.205,     # windshield starts right over the front wheels, almost flat
        NT=6.0, NB=4.0, ZC=0.36,
        door=(0.45, -0.45), zsill=0.22,
        rear_glass=(-0.72, -0.86, 0.30),
        paint=ROSSO_CORSA, orange=GULF_ORANGE, metal=0.6,
        interior=dict(y_seat=-0.30, y_dash=0.55, z_dash=0.56, hw=0.72, y_front=0.75, y_rear=-0.70, x_seat=0.33, zs=0.55),
        front=dict(
            lamps=[dict(q=[(0.06, 0.320), (0.80, 0.332), (0.80, 0.355), (0.06, 0.345)], depth=0.025, nu=24, nv=4,
                        projectors=[(u, 0.5, 0.016) for u in (0.1, 0.3, 0.5, 0.7, 0.9)])],
            centre=[dict(q=[(-0.62, 0.14), (0.62, 0.14), (0.60, 0.22), (-0.60, 0.22)], depth=0.06, hbars=1)]),
        side=dict(scoops=[dict(q=[(-0.50, 0.40), (-0.70, 0.42), (-0.70, 0.52), (-0.52, 0.50)], depth=0.06)], skirt=False),
        rear=dict(
            lamps=[dict(q=[(0.08, 0.585), (0.90, 0.575), (0.90, 0.605), (0.08, 0.615)], depth=0.025, nu=24, nv=4)],
            grille=dict(q=[(0.86, 0.26), (-0.86, 0.26), (-0.86, 0.50), (0.86, 0.50)], depth=0.10, bars=5),
            exhausts=[dict(x=0.20, z=0.30, r=0.035, dy=0.10)],
            louvres=dict(y0=-0.92, y1=-1.62, xin=0.28, hx=0.46, n=11, w=0.028)),
        front_lid=dict(yc=1.03, yn=1.62, hx=0.48),
        engine_lid=dict(y0=-0.86, y1=-1.70, hx=0.55),
        mirror=False,
        doors=False,                                      # no side doors: you climb in through the front-hinged windshield
        wheel=dict(spokes=7, style='single', mat='wheel_polished', centre_lock=False, thick=1.2, twist=0.0),
        caliper=(60, 60, 62),
        livery_gulf=dict(hw=0.12, segs=[(1.66, 0.66), (-1.66, -1.72)]),
        sources='SPECS.md#stratos0',
    )
    return S


# ------------------------------------------------------------------ Real car: Porsche 911 GT3 RS (992, 2023), rear-engine coupe
# Shape from Edgar's two photo sheets (white car and black Manthey car, recon/gt3rs/); size from Porsche's data sheet
# (recon/gt3rs/SPECS.md). No badges, no GT3 RS lettering, no crest.
GUARDS_RED = (196, 16, 22)
WHITE_911 = (236, 236, 234)


def gt3rs():
    tf, tr = tyre(275, 35, 20), tyre(335, 30, 21)
    S = axle(4.572, 1.014, 2.457, 1.630, 1.582, tf, tr)        # nose +2.286 / tail -2.286; axles +1.272 / -1.185
    S.update(
        name='rear_engine_gt_rs', label='911 GT3 RS (992)',
        rim_d=21 * IN, arch_front=0.395, arch_rear=0.410, arch_sides=96, arch_sy=1.0,
        # centre top: low nose, front lid between raised fenders, cowl, cabin belt, fastback deck, short tail lip (side photo trace)
        ZT=[(2.30, 0.48), (2.28, 0.525), (2.20, 0.560), (2.10, 0.605), (2.00, 0.655), (1.90, 0.700), (1.80, 0.745), (1.70, 0.778),
            (1.60, 0.800), (1.45, 0.822), (1.30, 0.840), (1.10, 0.852), (0.95, 0.860), (0.30, 0.890), (-0.30, 0.910), (-0.90, 0.950), (-1.42, 1.030),
            (-1.60, 1.000), (-1.80, 0.955), (-2.00, 0.930), (-2.12, 0.925), (-2.18, 0.905), (-2.225, 0.860), (-2.258, 0.790), (-2.280, 0.700), (-2.292, 0.580),
            (-2.30, 0.45)],
        ZB=[(2.30, 0.21), (2.28, 0.165), (2.24, 0.140), (2.144, 0.131), (1.654, 0.140), (0.226, 0.129), (-0.684, 0.134), (-1.678, 0.148),
            (-2.116, 0.179), (-2.253, 0.274), (-2.30, 0.38)],
        HW=[(2.30, 0.57), (2.25, 0.63), (2.15, 0.734), (2.00, 0.845), (1.70, 0.937), (1.30, 0.945), (0.90, 0.935), (0.30, 0.900),
            (-0.30, 0.905), (-0.80, 0.944), (-1.20, 0.950), (-1.60, 0.946), (-2.00, 0.880), (-2.20, 0.770), (-2.30, 0.700)],
        # the 911's front fenders stand above the front lid, headlamps on their noses; small haunch over the rear wheels
        FB=[(2.30, 0.0), (2.24, 0.015), (2.17, 0.030), (2.00, 0.050), (1.84, 0.090), (1.65, 0.125), (1.49, 0.140), (1.30, 0.130), (1.00, 0.070), (0.80, 0.020), (0.72, 0.0),
            (-0.70, 0.0), (-0.95, 0.020), (-1.20, 0.045), (-1.45, 0.060), (-1.70, 0.055), (-1.95, 0.035), (-2.15, 0.015), (-2.30, 0.0)],      # wide rear hips
        UC=[(2.4, 0.72), (1.9, 0.80), (1.5, 0.86), (0.9, 0.86), (-2.4, 0.86)],
        # greenhouse: raked windshield, roof peak over the B-pillar, long fastback over the engine
        HC=[(1.20, 0.0), (0.95, 0.0), (0.90, 0.034), (0.85, 0.068), (0.80, 0.100), (0.70, 0.152), (0.60, 0.196), (0.50, 0.239), (0.40, 0.287), (0.30, 0.325),
            (0.20, 0.350), (0.10, 0.361), (0.00, 0.368), (-0.15, 0.364), (-0.30, 0.352), (-0.45, 0.332), (-0.60, 0.305), (-0.75, 0.272),
            (-0.90, 0.235), (-1.05, 0.180), (-1.20, 0.118), (-1.30, 0.075), (-1.36, 0.040), (-1.42, 0.0), (-2.4, 0.0)],
        gh_inset=[(1.20, 0.215), (0.80, 0.21), (0.30, 0.175), (-0.20, 0.19), (-0.60, 0.27), (-1.00, 0.37), (-1.45, 0.46)],   # teardrop cabin
        tumble=0.26, roof_full=0.368,
        NT=4.2, NB=3.4, ZC=0.40, fb_sig=0.26, gh_blend=0.07, foot_run=0.6,
        door=(0.70, -0.55), zsill=0.22,
        rear_glass=(-0.62, -1.38, 0.06), side_glass_rear=-1.26, dlo_kick=(0.50, 0.60),     # quarter window tapers up to the rear
        paint=GUARDS_RED, orange=GULF_ORANGE, metal=0.2,
        interior=dict(y_seat=-0.10, y_dash=0.48, z_dash=0.84, hw=0.70, y_front=0.62, y_rear=-0.62, x_seat=0.36),
        front=dict(
            head_ovals=[dict(x=0.665, z=0.700, rx=0.150, rz=0.128, style='led992')],      # upright oval LED lamps: clear cover, LED ring, projector (Edgar's photos)
            intakes=[dict(q=[(0.46, 0.19), (0.72, 0.20), (0.71, 0.42), (0.48, 0.41)], depth=0.07, straight=True, name='grille_side')],   # kept on the forward-facing nose so the cut never grazes the corner
            centre=[dict(q=[(-0.38, 0.15), (0.38, 0.15), (0.36, 0.41), (-0.36, 0.41)], depth=0.11, hbars=1)],
            # two big radiator exits in the front lid, and the slatted vents on top of each front fender
            hood_vents=[dict(q=[(0.07, 2.05), (0.38, 2.02), (0.40, 1.74), (0.09, 1.70)], depth=0.07, slats=4),
                        dict(q=[(0.58, 1.42), (0.80, 1.42), (0.80, 0.98), (0.60, 1.00)], depth=0.05, slats=8)],
            splitter=dict(w=1.72, z=0.15, zb=0.12, lip=-0.04)),
        side=dict(scoops=[dict(q=[(-0.67, 0.57), (-0.73, 0.56), (-0.92, 0.81), (-0.86, 0.83)], depth=0.08, min_dot=0.10),   # rear quarter intake
                          dict(q=[(0.90, 0.20), (0.74, 0.20), (0.74, 0.48), (0.86, 0.52)], depth=0.10, min_dot=0.10),        # front arch exit
                          dict(q=[(-1.60, 0.25), (-1.75, 0.26), (-1.78, 0.55), (-1.62, 0.55)], depth=0.10, min_dot=0.10)],   # rear arch exit
                  skirt=True),
        rear=dict(
            lamps=[dict(q=[(-0.86, 0.722), (0.86, 0.722), (0.86, 0.784), (-0.86, 0.784)], depth=0.025, bezel='lamp_tail_pocket', nu=48, nv=5, mirror=False,
                        strips=[[(u / 40, 0.5) for u in range(1, 40)]], strip_off=-0.0015, strip_w=0.009)],      # full-width smoked light bar with a red line laid on it
            grille=dict(q=[(0.88, 0.22), (-0.88, 0.22), (-0.84, 0.52), (0.84, 0.52)], depth=0.10, bars=5),
            exhausts=[dict(x=0.075, z=0.40, r=0.050, dy=0.10)],          # twin centre pipes in the black lower panel
            diffuser=dict(w=1.60, fins=6, gap=0.20, z=0.162, fins_down=True, fin_h=0.05),   # flush under the tail, fins hang below
            louvres=dict(y0=-1.62, y1=-1.96, xin=0.56, hx=0.20, n=11, w=0.022, depth=0.018)),
        wing=dict(kind='swan', y=-2.05, z=1.226, chord=0.42, span=1.62, aoa=0.10, post_x=0.26, post_r=0.034, mat='mech_carbon'),
        ducktail=dict(y0=-2.02, y1=-2.20, hx=0.66, h=0.025),      # inside the narrower v6 tail (no corner spikes)
        front_lid=dict(yn=2.12, hx=0.52),
        engine_lid=dict(y0=-1.42, y1=-2.10, hx=0.58),
        mirror=dict(back=0.12, reach=0.06, drop=0.04, size=(0.17, 0.07, 0.085)),
        wheel=dict(spokes=10, style='single', mat='wheel_gunmetal', centre_lock=True, twist=0.0),
        caliper=(230, 190, 30),                                       # yellow ceramic brake calipers
        livery_gulf=dict(hw=0.13, segs=[(2.20, 0.75), (-0.30, -1.30), (-1.70, -2.20)]),
        game_lod=(0.62, 0.70),
        kit_mat={'lamp_head_bezel': 'satin_black', 'lamp_tail': 'lamp_bucket_black', 'lamp_tail_bulb': 'light_tail'},   # dark lamp rings; smoked light bar with a red line
        sources='recon/gt3rs/SPECS.md',
    )
    return S


# ------------------------------------------------------------------ Lamborghini Huracan STO (2021), the CCC Supercar (Edgar 2026-11-29)
VERDE_SCANDAL = (96, 186, 40)
BLU_LE_MANS = (24, 74, 190)        # the CCC Supercar's own blue (the original game car)

# ------------------------------------------------------------------ Huracan STO profile from Edgar's photo sheet (2026-11-29 03:56Z)
# Straight side photo of a stock 2022 STO in Viola Pasifae (/mnt/project-files/style_refs/sto/sto_viola_sheet.jpg, side panel
# cropped at sheet x 270..1420, y 250..600). x is mapped piecewise so the tail, both wheel centres and the nose land on the
# published positions (the photo's wide-angle lens shrinks the overhangs); height from the published 1.22 m (roof row 38,
# ground row 318). Points are (crop x, crop row) read off the photo.
VIOLA_PASIFAE = (104, 38, 190)
_STO_PX = ([48, 215, 865, 1097], [-2.2745, -1.3755, 1.2445, 2.2745])


def _sto_y(x):
    X, Y = _STO_PX
    for i in range(3):
        if x <= X[i + 1] or i == 2:
            return round(Y[i] + (x - X[i]) * (Y[i + 1] - Y[i]) / (X[i + 1] - X[i]), 3)


def _sto_z(r):
    return round((318 - r) * 1.22 / 280, 3)


def _lerp(pts, y):
    pts = sorted(pts)
    if y <= pts[0][0]: return pts[0][1]
    if y >= pts[-1][0]: return pts[-1][1]
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        if y0 <= y <= y1: return z0 + (y - y0) * (z1 - z0) / (y1 - y0)


def _sto_side():
    nose = [(1097, 262), (1092, 238), (1080, 212), (1050, 192), (1000, 165), (950, 146), (900, 132), (850, 123), (830, 117)]
    roof = [(800, 102), (750, 85), (700, 70), (650, 56), (600, 47), (550, 42), (500, 39), (450, 40), (400, 44), (370, 50)]
    deck = [(330, 55), (300, 58), (250, 66), (200, 75), (150, 84), (100, 92), (62, 96), (52, 120)]
    belt = [(830, 117), (700, 125), (550, 117), (440, 107), (370, 92)]
    f = lambda pts: [(_sto_y(x), _sto_z(r)) for x, r in pts]
    return f(nose), f(roof), f(deck), f(belt)


def sto():
    tf, tr = tyre(245, 30, 20), tyre(305, 30, 20)
    S = axle(4.549, 1.030, 2.620, 1.668, 1.620, tf, tr)        # nose +2.2745 / tail -2.2745; axles +1.2445 / -1.3755
    nose, roof, deck, belt = _sto_side()
    bz = lambda y: _lerp(belt, y)
    # the engine cover continues the roof as a fastback over the rear deck (glass under the louvres): greenhouse to the ducktail
    belt += [(-1.10, 0.935), (-1.70, 0.950), (-2.10, 0.962)]
    Y_WS = belt[0][0]
    ZT = nose + [(y, round(bz(y), 3)) for y in (0.6, 0.0, -0.4, -0.9, -1.4, -1.9)] + [(-2.13, 0.968), deck[-2], deck[-1]]
    HC = [(Y_WS + 0.25, 0.0), (Y_WS, 0.0)] + [(y, round(max(0.0, z - bz(y)), 3)) for y, z in roof + deck[:-2]] + [(-2.13, 0.0), (-2.4, 0.0)]
    S.update(
        name='lamborghini_huracan_sto', label='Lamborghini Huracan STO',
        rim_d=20.5 * IN, arch_front=0.395, arch_rear=0.41, arch_sides=6, arch_sy=1.10, arch_spin=0.0,   # Lamborghini hexagonal arches
        ZT=ZT, HC=HC, roof_full=round(max(h for _, h in HC), 3),
        ZB=[(2.27, 0.24), (2.22, 0.15), (2.14, 0.125), (1.90, 0.116), (0.0, 0.116), (-1.85, 0.12), (-2.05, 0.17), (-2.20, 0.25),
            (-2.27, 0.32)],
        HW=[(2.275, 0.30), (2.26, 0.39), (2.16, 0.59), (2.06, 0.75), (1.96, 0.866), (1.86, 0.917), (1.76, 0.941), (1.66, 0.965),
            (1.40, 0.970), (1.00, 0.968), (0.80, 0.950), (0.40, 0.930), (0.0, 0.936), (-0.40, 0.938), (-0.74, 0.945), (-1.04, 0.968),
            (-1.40, 0.972), (-1.80, 0.970), (-1.94, 0.941), (-2.04, 0.892), (-2.14, 0.861), (-2.275, 0.80)],
        FB=[(2.275, 0.000), (2.10, 0.015), (1.80, 0.030), (1.40, 0.028), (1.10, 0.010), (0.90, 0.000), (-0.60, 0.000), (-0.95, 0.015),
            (-1.30, 0.020), (-1.70, 0.015), (-2.10, 0.010), (-2.275, 0.0)],
        UC=[(2.4, 0.78), (-2.4, 0.84)],
        gh_inset=0.31, tumble=0.64,
        NT=5.5, NB=3.6, ZC=0.40,                         # crisp, faceted Lamborghini section (Y and hexagon design language)
        door=(0.80, -0.48), zsill=0.24,
        side_glass_rear=-0.62,
        rear_glass=(-0.86, -1.00, 0.30),
        paint=VIOLA_PASIFAE, orange=GULF_ORANGE, metal=0.55,
        interior=dict(y_seat=-0.35, y_dash=0.56, z_dash=0.78, hw=0.78, y_front=0.76, y_rear=-0.80, x_seat=0.36),
        front=dict(
            # Y headlamp: slim lamp swept up and back along the cofango edge, with the Y daytime-running strip
            lamps=[dict(q=[(0.44, 0.585), (0.86, 0.625), (0.90, 0.700), (0.50, 0.660)], depth=0.05, nu=20, nv=6,
                        strips=[[(0.05, 0.30), (0.50, 0.40), (0.95, 0.70)], [(0.50, 0.40), (0.62, 0.85)]],
                        projectors=[(0.70, 0.50, 0.026), (0.84, 0.55, 0.022)])],
            # big corner intakes (brake cooling) and the wide centre radiator mouth of the cofango
            intakes=[dict(q=[(0.46, 0.14), (0.90, 0.16), (0.90, 0.50), (0.50, 0.40)], depth=0.12, slats=2, diag=0.22, name='grille_side')],   # photo: Y blades from the lamp corners
            centre=[dict(q=[(-0.48, 0.13), (0.48, 0.13), (0.44, 0.40), (-0.44, 0.40)], depth=0.12, hbars=1, vbars=0)],
            # cofango: two big radiator outlets in the bonnet, ahead of the centre ridge, and louvres over the front wheel arches
            hood_vents=[dict(q=[(0.10, 1.36), (0.56, 1.30), (0.54, 1.16), (0.12, 1.18)], depth=0.05, slats=3),   # photo: two wide outlets ahead of the cowl
                        dict(q=[(0.62, 1.52), (0.86, 1.50), (0.84, 1.14), (0.64, 1.14)], depth=0.035, slats=6)],
            splitter=dict(w=1.80, z=0.14, zb=0.11)),
        side=dict(scoops=[dict(q=[(-0.33, 0.25), (-0.71, 0.25), (-0.50, 0.42), (-0.40, 0.41)], depth=0.12, fins=0),   # photo: low black wedge behind the door       # Huracan side intake behind the door
                          dict(q=[(-0.98, 0.90), (-1.36, 0.915), (-1.34, 0.95), (-1.02, 0.935)], depth=0.04, min_dot=0.05)],  # rear-fender NACA duct
                  skirt=True),
        rear=dict(
            # thin hexagonal Y tail lamps right under the deck lip
            lamps=[dict(q=[(0.38, 0.800), (0.86, 0.792), (0.88, 0.858), (0.42, 0.874)], depth=0.032, nu=18, nv=5,
                        strips=[[(0.04, 0.5), (0.55, 0.5), (0.96, 0.85)], [(0.55, 0.5), (0.96, 0.15)]])],
            # race-car tail: one big black mesh across the back, wheel-house exits at the corners, high centre exhausts
            grille=dict(q=[(0.80, 0.34), (-0.80, 0.34), (-0.70, 0.76), (0.70, 0.76)], depth=0.11, bars=7, vbars=14),
            corner_vents=[dict(q=[(0.92, 0.24), (0.82, 0.24), (0.81, 0.52), (0.92, 0.56)], depth=0.09, bars=4, mirror=True)],
            exhausts=[dict(x=0.33, z=0.56, r=0.066, dy=0.10)],   # photo rear: two big pipes wide apart
            diffuser=dict(w=1.70, fins=8, gap=0.15, big=True, fin_h=0.16, fin_l=0.40),
            deck_vents=[dict(q=[(0.18, -1.30), (0.62, -1.30), (0.60, -1.92), (0.20, -1.92)], depth=0.035, slats=8)]),
        ducktail=dict(y0=-2.12, y1=-2.27, hx=0.86, h=0.03),
        side_recess=dict(front=[(0.30, 0.14), (0.98, 0.70)],
                         top=[(-2.20, 0.80), (-1.40, 0.84), (-0.95, 0.84), (-0.55, 0.80), (0.0, 0.78), (0.6, 0.76), (1.0, 0.74)],
                         d=0.045, w=0.010, y_end=-1.60),
        roof_scoop=dict(y0=-0.10, y1=-0.72, w=0.30, h=0.070),                 # snorkel ducting air down onto the engine
        fin=dict(y0=-0.72, y1=-2.00, h=0.075, t=0.010),                       # shark fin along the engine cover to the wing
        wing=dict(kind='posts', y=-1.98, z=1.16, chord=0.46, span=1.80, aoa=0.22, post_x=0.30, mat='mech_carbon', th=0.045),   # photo: carbon wing, top 1.23 m
        front_lid=dict(yn=2.12, hx=0.62),
        engine_lid=dict(y0=-0.78, y1=-1.98, hx=0.66),
        mirror=dict(back=0.02, reach=0.07, drop=0.05, size=(0.15, 0.065, 0.07)),
        wheel=dict(spokes=10, style='y', mat='wheel_black_satin', centre_lock=True, twist=0.02),   # photo: black centre-lock wheels
        caliper=(230, 190, 20),
        livery_gulf=dict(hw=0.12, segs=[(2.20, 0.80), (-0.05, -0.92), (-1.95, -2.24)]),
        sources='SPECS.md#sto',
    )
    return S


# ------------------------------------------------------------------ CCC Supercar to the GDF 02_supercar sheet (Edgar 2026-11-29 03:35Z)
# Shape traced from the game design file's six-view sheet (Drive: Cross Country Chaos > Realistic Vehicle References > 02_supercar,
# 03_left / 05_top / 01_front / 02_rear PNGs, copies in /mnt/project-files/supercar_sto/gdf/). Side view 9.38 mm/px (length 4.549 m,
# Huracan-class size), height scaled to 1.22 m; plan view scaled to 1.945 m wide. No badges (the sheet's bonnet emblem is left off).
GDF_BLUE = (22, 52, 200)
def _gdf_side():
    k, kz = 4.549 / 485.0, 1.22 / 132.0
    px = [(8, 125), (16, 119), (24, 114), (32, 109), (40, 105), (48, 102), (56, 99), (64, 95), (72, 92), (80, 89), (88, 86), (96, 85),
          (104, 84), (112, 83), (120, 82), (128, 79), (136, 75), (144, 71), (152, 68), (160, 65), (168, 62), (176, 59), (184, 57),
          (192, 54), (200, 51), (208, 48), (216, 46), (224, 46), (232, 45), (240, 44), (256, 44), (272, 44), (280, 45), (288, 46),
          (304, 47), (320, 47), (328, 48), (336, 50), (344, 51), (352, 53), (360, 55), (368, 57), (376, 58), (384, 60), (392, 63),
          (400, 65), (408, 67), (416, 68), (424, 69)]
    return [(round(2.2745 - (x - 5) * k, 3), round((176 - r) * kz, 3)) for x, r in px]


def gdf_supercar():
    S = sto()
    tf, tr = tyre(255, 35, 22), tyre(325, 30, 22)              # the sheet's big wheels (sheet tyres ~0.8 m tall): design estimate
    S.update(axle(4.549, 0.938, 2.777, 1.668, 1.620, tf, tr))  # wheel centres where the sheet has them (x 105 and 401 px)
    side = _gdf_side()
    Y_WS, Y_BL = 1.13, -1.655
    belt = lambda y: 0.875 + (Y_WS - y) * (0.975 - 0.875) / (Y_WS - Y_BL)
    hood = lambda y, z: z - 0.065 * min(1.0, max(0.0, (y - Y_WS) / 0.25)) * min(1.0, max(0.0, (2.20 - y) / 0.25))   # hood centre sits between the fender crowns
    ZT = [(2.2745, 0.30)] + [(y, round(hood(y, z), 3)) for y, z in side if y >= Y_WS] + [(Y_WS, belt(Y_WS))]
    ZT += [(y, round(belt(y), 3)) for y in (0.6, 0.0, -0.6, -1.2)] + [(Y_BL, 0.975), (-1.90, 0.975), (-2.12, 0.962), (-2.22, 0.93),
                                                                          (-2.255, 0.88), (-2.2745, 0.80)]
    HC = [(Y_WS + 0.30, 0.0), (Y_WS, 0.0)] + [(y, round(max(0.0, z - belt(y)), 3)) for y, z in side if Y_BL < y < Y_WS]
    HC += [(Y_BL, 0.0), (-2.4, 0.0)]
    S.update(
        name='ccc_supercar_gdf', label='CCC Supercar (GDF sheet design)',
        rim_d=22.5 * 0.0254, arch_front=0.40, arch_rear=0.42, arch_sides=6, arch_sy=1.10, arch_spin=0.0,
        ZT=ZT, HC=HC, roof_full=round(max(h for _, h in HC), 3),
        ZB=[(2.2745, 0.26), (2.22, 0.16), (2.12, 0.125), (1.90, 0.116), (0.0, 0.116), (-1.85, 0.12), (-2.05, 0.17), (-2.20, 0.26),
            (-2.2745, 0.34)],
        HW=[(2.2745, 0.20), (2.253, 0.338), (2.168, 0.515), (2.083, 0.671), (1.998, 0.764), (1.913, 0.827), (1.828, 0.879),
            (1.743, 0.910), (1.658, 0.952), (1.573, 0.962), (1.403, 0.9725), (1.063, 0.952), (0.893, 0.925), (0.467, 0.920),
            (-0.043, 0.920), (-0.553, 0.910), (-0.723, 0.905), (-0.893, 0.925), (-1.063, 0.952), (-1.233, 0.9725), (-1.573, 0.9725),
            (-1.743, 0.952), (-1.913, 0.915), (-2.083, 0.905), (-2.2745, 0.86)],
        FB=[(2.2745, 0.0), (2.15, 0.050), (1.95, 0.080), (1.60, 0.085), (1.30, 0.070), (1.10, 0.030), (0.95, 0.0), (-0.70, 0.0), (-1.00, 0.020),
            (-1.40, 0.030), (-1.80, 0.020), (-2.10, 0.010), (-2.2745, 0.0)],
        gh_inset=0.27, tumble=0.62, UC=[(2.4, 0.52), (1.2, 0.60), (0.6, 0.80), (-2.4, 0.84)],
        door=(0.92, -0.36), side_glass_rear=-0.66, rear_glass=(-0.80, -0.95, 0.30),
        paint=GDF_BLUE, metal=0.45,
        interior=dict(y_seat=-0.25, y_dash=0.70, z_dash=0.80, hw=0.78, y_front=0.88, y_rear=-0.70, x_seat=0.36),
        front=dict(
            # boomerang headlamp: thin white DRL from the outer top corner sweeping down and in (sheet 01_front)
            lamps=[dict(q=[(0.56, 0.45), (0.86, 0.58), (0.89, 0.67), (0.60, 0.53)], depth=0.05, nu=20, nv=6,
                        strips=[[(0.03, 0.25), (0.97, 0.35)], [(0.97, 0.35), (0.92, 0.95)]],
                        projectors=[(0.55, 0.62, 0.024), (0.75, 0.66, 0.022)])],
            # big black mesh side intakes under the lamps and the centre mouth with the splitter blades
            intakes=[dict(q=[(0.30, 0.14), (0.92, 0.14), (0.92, 0.46), (0.40, 0.34)], depth=0.12, slats=4, diag=0.10, name='grille_side')],
            centre=[dict(q=[(-0.28, 0.11), (0.28, 0.11), (0.26, 0.26), (-0.26, 0.26)], depth=0.11, hbars=0, vbars=5)],
            # two bonnet outlets near the nose (sheet 01_front / 05_top) and fender-top vents over the front wheels
            hood_vents=[dict(q=[(0.30, 1.98), (0.52, 1.94), (0.50, 1.78), (0.32, 1.82)], depth=0.05, slats=3),
                        dict(q=[(0.64, 1.62), (0.84, 1.60), (0.82, 1.30), (0.66, 1.30)], depth=0.035, slats=5)],
            splitter=dict(w=1.84, z=0.13, zb=0.10)),
        side=dict(scoops=[dict(q=[(-0.38, 0.44), (-0.56, 0.44), (-0.80, 0.82), (-0.64, 0.84)], depth=0.14, fins=0)], skirt=True),
        rear=dict(
            # thin red boomerang tail lamps, black mesh band under them, two big round pipes, finned race diffuser (sheet 02_rear)
            lamps=[dict(q=[(0.36, 0.765), (0.86, 0.745), (0.89, 0.835), (0.42, 0.825)], depth=0.035, nu=18, nv=6,
                        strips=[[(0.04, 0.4), (0.60, 0.5), (0.96, 0.85)]])],
            grille=dict(q=[(0.84, 0.38), (-0.84, 0.38), (-0.84, 0.72), (0.84, 0.72)], depth=0.10, bars=5, vbars=18),
            exhausts=[dict(x=0.36, z=0.50, r=0.062, dy=0.10)],
            diffuser=dict(w=1.70, fins=8, gap=0.12, big=True, fin_h=0.18, fin_l=0.42),
            louvres=dict(y0=-0.80, y1=-1.85, xin=0.30, hx=0.40, n=9, w=0.03)),
        ducktail=dict(y0=-2.10, y1=-2.2745, hx=0.86, h=0.035),
        side_recess=dict(front=[(0.38, 0.14), (1.06, 0.72)],
                         top=[(-2.20, 0.82), (-1.40, 0.86), (-0.95, 0.86), (-0.56, 0.82), (0.0, 0.80), (0.6, 0.78), (1.1, 0.76)],
                         d=0.045, w=0.010, y_end=-1.60),
        wing=dict(kind='posts', y=-2.05, z=1.27, chord=0.40, span=1.66, aoa=0.10, post_x=0.30, mat='mech_carbon', th=0.045),
        engine_lid=dict(y0=-0.78, y1=-1.98, hx=0.60),
        wheel=dict(spokes=10, style='y', mat='wheel_black_satin', centre_lock=True, twist=0.02),
        caliper=(30, 80, 230),
        sources='SPECS.md#gdf_supercar',
    )
    for k_ in ('roof_scoop', 'fin', 'livery_gulf'): S.pop(k_, None)
    S['rear'].pop('corner_vents', None)
    S['rear'].pop('deck_vents', None)
    return S


# published length, width, height (m) used to size reference meshes (fitprof.py); sources in SPECS.md
PUBLISHED = dict(c8=(4.630, 1.934, 1.234), f40=(4.358, 1.970, 1.124), f458=(4.527, 1.937, 1.213), cx75=(4.647, 2.020, 1.204),
                 gt90=(4.470, 1.963, 1.140), c2=(4.453, 1.768, 1.260), stratos0=(3.581, 1.727, 0.846),
                 sto=(4.549, 1.945, 1.220), gdf_supercar=(4.549, 1.945, 1.220),
                 gt3rs=(4.572, 1.900, 1.322))


CARS = dict(c8=c8, f40=f40, f458=f458, cx75=cx75, gt90=gt90, c2=c2, stratos0=stratos0, sto=sto, gdf_supercar=gdf_supercar, gt3rs=gt3rs)


def get(name):
    return CARS[name]()
