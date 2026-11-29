"""Shrub species and forms (Georgia / Southeast first). Sizes in metres; sources in SPECS.md.
leaves = LOD0 leaf count (or twig count x twig); leaf_L / leaf_W = blade length/width."""

SHRUBS = {
    'boxwood_globe': dict(
        title='Boxwood, clipped globe (Buxus sempervirens x microphylla, e.g. Green Velvet)',
        env=dict(kind='globe', r=(.46, .42, .46), c=(0, .40, 0)), shell=.07, leaves=16000, leaf_L=.022, leaf_W=.012,
        leaf_kind='elliptic', tile='leaf_small', fold=.25, arch=.05, curl=.15, out=.9, upward=.1, seg=2,
        leaf_cols=[0x4a6e2a, 0x56792f, 0x405f24, 0x638a36, 0x7a9a42], core=0x111a0c, stems=5, stem_r=.012, min_y=.03, bias_k=.55),
    'boxwood_natural': dict(
        title='American boxwood, natural unclipped (Buxus sempervirens)',
        env=dict(kind='mound', r=(.62, .80, .58), c=(0, .08, 0), rough=.13), shell=.20, leaves=13000, twig=4, twig_len=2.2, inner=.15,
        leaf_L=.022, leaf_W=.013, leaf_kind='elliptic', tile='leaf_small', fold=.3, arch=.08, curl=.12, opposite=True, seg=2,
        leaf_cols=[0x2f4c1c, 0x3d5d22, 0x4a6c2a, 0x5c7d33], core=0x0e150a, stems=8, stem_r=.016, twig_r=.0018, twig_col=0x6b7a40),
    'privet_hedge': dict(
        title='Formal clipped hedge, 2 m section (Ligustrum / Chinese privet, sheared)',
        env=dict(kind='box', lo=(-1.0, 0.0, -.40), hi=(1.0, 1.25, .40), round=.07), shell=.07, leaves=19000, leaf_L=.038, leaf_W=.017,
        leaf_kind='elliptic', tile='leaf_gloss', fold=.2, arch=.08, curl=.1, out=.9, upward=.15, seg=2,
        leaf_cols=[0x416628, 0x4e7630, 0x395a22, 0x628a3a], core=0x0f170a, stems=9, stem_r=.016),
    'dwarf_yaupon': dict(
        title='Dwarf yaupon holly, rounded mound (Ilex vomitoria Nana)',
        env=dict(kind='mound', r=(.62, .62, .62), c=(0, .02, 0)), shell=.07, leaves=17000, leaf_L=.026, leaf_W=.012,
        leaf_kind='elliptic', tile='leaf_gloss', fold=.25, arch=.06, curl=.1, out=.85, upward=.15, seg=2,
        leaf_cols=[0x46683a, 0x547848, 0x3c5c32, 0x668a50], core=0x0f170a, stems=6, stem_r=.012, bias_k=.5),
    'azalea_pink': dict(
        title='Southern Indica azalea in bloom (Rhododendron x, Formosa-type magenta pink)',
        env=dict(kind='mound', r=(.80, .85, .75), c=(0, .05, 0), rough=.08), shell=.14, leaves=9000, twig=5, twig_len=1.4,
        leaf_L=.055, leaf_W=.022, leaf_kind='elliptic', tile='leaf', fold=.2, arch=.15, seg=3,
        leaf_cols=[0x3b5226, 0x46602e, 0x354a22], core=0x10170b, stems=8, stem_r=.016, twig_r=.0025,
        flowers=dict(kind='funnel', n=210, R=.034, cluster=2, cols=[0xc8307a, 0xd23a86, 0xbf2a70], throat=0xf0b0d0, spots=0x8a1050)),
    'hydrangea_blue': dict(
        title='Bigleaf hydrangea, blue mophead (Hydrangea macrophylla)',
        env=dict(kind='mound', r=(.80, .90, .78), c=(0, .02, 0), rough=.10), shell=.22, leaves=1500, twig=3, twig_len=1.2,
        leaf_L=.14, leaf_W=.085, leaf_kind='ovate', cut='serrate', tile='leaf_gloss', fold=.15, arch=.22, opposite=True, seg=4,
        leaf_cols=[0x4a6e2c, 0x56793a, 0x3e5e26], core=0x111a0c, stems=10, stem_r=.012, twig_r=.004, twig_col=0x6d8a4a,
        flowers=dict(kind='mophead', n=30, R=.095, florets=70, cols=[0x6f8fd8, 0x7a9ae0, 0x8a8ed8], col2=0xa9b8ee)),
    'knockout_rose': dict(
        title='Knock Out rose, cherry red (Rosa Radrazz)',
        env=dict(kind='mound', r=(.62, .85, .60), c=(0, .05, 0), rough=.12), shell=.30, leaves=4300, twig=3, twig_len=1.5, inner=.25, core_f=.55,
        leaf_L=.050, leaf_W=.032, leaf_kind='ovate', cut='serrate', tile='leaf', fold=.2, arch=.12, compound=5, seg=3,
        leaf_cols=[0x3c5a26, 0x4a6a2e, 0x42622a, 0x3e5a2c, 0x5a3a2a], core=0x0f160a, stems=7, stem_r=.010, twig_r=.0022, twig_col=0x5b6a30, bark=0x5c6a36,
        flowers=dict(kind='rose', n=70, R=.042, petals=12, cols=[0xc8102e, 0xd01838, 0xb80c28], inner=0x9a0820)),
    'gardenia': dict(
        title='Gardenia in bloom (Gardenia jasminoides, cape jasmine)',
        env=dict(kind='mound', r=(.75, .85, .72), c=(0, .03, 0), rough=.08), shell=.16, leaves=4800, twig=4, twig_len=1.1,
        leaf_L=.085, leaf_W=.035, leaf_kind='elliptic', tile='leaf_gloss', fold=.22, arch=.12, opposite=True, seg=3,
        leaf_cols=[0x24431a, 0x2d4f20, 0x1f3a16], core=0x0b130a, stems=8, stem_r=.014, twig_r=.0028,
        flowers=dict(kind='rose', n=80, R=.050, petals=14, cols=[0xf6f2e2, 0xfbf8ee, 0xf0ead2], inner=0xf2e6b8)),
    'loropetalum': dict(
        title='Loropetalum, purple foliage in bloom (Loropetalum chinense var. rubrum)',
        env=dict(kind='mound', r=(.85, .90, .80), c=(0, .04, 0), rough=.12), shell=.18, leaves=9000, twig=4, twig_len=1.6,
        leaf_L=.040, leaf_W=.022, leaf_kind='ovate', tile='leaf', fold=.18, arch=.12, seg=3,
        leaf_cols=[0x4a2a35, 0x5a2e3e, 0x3f2430, 0x5e3a3a], core=0x1e1216, stems=8, stem_r=.014, twig_r=.002, bark=0x4b3a30,
        flowers=dict(kind='fringe', n=260, R=.022, cols=[0xe0559a, 0xd84a90, 0xea70aa])),
    'indian_hawthorn': dict(
        title='Indian hawthorn in bloom (Rhaphiolepis indica)',
        env=dict(kind='mound', r=(.70, .62, .68), c=(0, .03, 0), rough=.07), shell=.15, leaves=4500, twig=5, twig_len=.9,
        leaf_L=.065, leaf_W=.032, leaf_kind='obovate', tile='leaf_gloss', fold=.2, arch=.08, seg=3,
        leaf_cols=[0x2e4a24, 0x3a5a2a, 0x34522a, 0x4a4a2a], core=0x141e0e, stems=7, stem_r=.014, twig_r=.003,
        flowers=dict(kind='rose', n=90, R=.013, petals=5, cluster=6, cols=[0xf8e8ee, 0xf4d4de, 0xfbf0f2], inner=0xd85a7a)),
    'nandina': dict(
        title='Nandina, heavenly bamboo with berries (Nandina domestica)',
        env=dict(kind='vase', r=(.55, .95, .55), c=(0, .15, 0), rough=.10), shell=.32, leaves=1900, twig=2, twig_len=2.5,
        leaf_L=.045, leaf_W=.016, leaf_kind='lanceolate', tile='leaf', fold=.15, arch=.15, compound=5, seg=3,
        leaf_cols=[0x4a6a2a, 0x7a3a22, 0x9a4a22, 0x5a6a2a], core=0x1e2612, core_on=False, stems=9, stem_r=.010, twig_r=.0025, bark=0x6a5a40,
        flowers=dict(kind='berries', n=14, R=.0045, per=22, spread=.035, cols=[0xc0141c, 0xb01018])),
    'lavender': dict(
        title='English lavender in bloom (Lavandula angustifolia)',
        env=dict(kind='mound', r=(.40, .32, .40), c=(0, .0, 0), rough=.06), shell=.25, leaves=7000, leaf_L=.040, leaf_W=.005,
        leaf_kind='linear', cut='lanceolate', tile='leaf', fold=.3, arch=.1, out=.5, upward=.9, seg=2,
        leaf_cols=[0x8a9a78, 0x7d8e6d, 0x95a585], core=0x40483a, stems=10, stem_r=.006, bark=0x7a7a5a,
        flowers=dict(kind='spike', n=170, R=.26, cols=[0x7a5aa8, 0x6e4e9e, 0x8a6ab8])),
}

KITS = {
    'scn_shrubs_clipped': (['boxwood_globe', 'boxwood_natural', 'privet_hedge', 'dwarf_yaupon'], 'Shrubs 1: boxwood, hedge and yaupon'),
    'scn_shrubs_flowering': (['azalea_pink', 'hydrangea_blue', 'knockout_rose', 'gardenia'], 'Shrubs 2: azalea, hydrangea, Knock Out rose, gardenia'),
    'scn_shrubs_more': (['loropetalum', 'indian_hawthorn', 'nandina', 'lavender'], 'Shrubs 3: loropetalum, Indian hawthorn, nandina, lavender'),
}
