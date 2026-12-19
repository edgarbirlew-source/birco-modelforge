"""Flower species (common garden flowers, Southeast first). H = flower stem height, R = flower radius (half the
flower's width) in metres; sources in SPECS.md."""

FLOWERS = {
    'tulip_red': dict(title='Tulip clump, red (Tulipa gesneriana, Darwin hybrid)', kind='tulip', stems=7, spread=.09, H=.45, R=.065,
                      cols=[0xc81a1e, 0xd42428, 0xb81418], nleaves=16, leaf_L=.24, leaf_W=.065, leaf_kind='sword', leaf_col=0x5f8458, stem_col=0x6a8a5a,
                      stem_r=.0045, lean=(.15, .65), arch=.25, bend=.04, mulch=True),
    'daffodil': dict(title='Daffodil clump (Narcissus, large-cup yellow)', kind='daffodil', stems=9, spread=.09, H=.40, R=.045, corona=0xf0a818,
                     cols=[0xf6d22a, 0xf8da3a], nleaves=22, leaf_L=.34, leaf_W=.014, leaf_kind='strap', leaf_col=0x4e7a4a, stem_col=0x5a8450,
                     stem_r=.0035, lean=(.05, .55), arch=.3, bend=.05, mulch=True),
    'sunflower': dict(title='Sunflower, giant single (Helianthus annuus)', kind='sunflower', stems=1, spread=0, H=2.1, R=.14, cols=[0xf2b81a],
                      disc=0x4a2e14, stem_r=.016, nleaves=14, leaf_L=.26, leaf_W=.20, leaf_col=0x4f7a2c, stem_col=0x5e7c34),
    'shasta_daisy': dict(title='Shasta daisy clump (Leucanthemum x superbum)', kind='daisy', stems=13, spread=.14, H=.65, R=.042, rays=24,
                         cols=[0xf8f8f2, 0xfcfcf6], disc=0xe8b818, disc_f=.27, ray_w=.26, droop=.05, nleaves=26, leaf_L=.14, leaf_W=.035,
                         cut='serrate', leaf_col=0x3c6228, stem_col=0x5a7a3a, stem_r=.0028, mulch=True),
    'black_eyed_susan': dict(title="Black-eyed Susan clump (Rudbeckia fulgida 'Goldsturm')", kind='rudbeckia', stems=15, spread=.16, H=.60, R=.034, rays=13,
                             cols=[0xf4b414, 0xf0a810, 0xf8c020], disc=0x2a1608, disc_f=.32, disc_h=.55, ray_w=.34, droop=.25, nleaves=20, leaf_L=.12,
                             leaf_W=.045, cut='ovate', leaf_col=0x3a5a24, stem_col=0x4e6a30, stem_r=.0028, mulch=True),
    'purple_coneflower': dict(title='Purple coneflower clump (Echinacea purpurea)', kind='coneflower', stems=9, spread=.15, H=.85, R=.050, rays=15,
                              cols=[0xc8649a, 0xd070a4, 0xb85890], disc=0xb0581c, disc_f=.30, disc_h=.5, ray_w=.22, droop=.75, nleaves=16,
                              leaf_L=.15, leaf_W=.06, cut='lanceolate', leaf_col=0x3a5a28, stem_col=0x4a6230, stem_r=.0035, mulch=True),
    'daylily_orange': dict(title="Daylily clump, orange (Hemerocallis fulva)", kind='daylily', stems=6, spread=.08, H=.85, R=.065, cols=[0xe86a14, 0xf07a1c],
                           throat=0xf0c030, nleaves=30, leaf_L=.60, leaf_W=.022, leaf_kind='strap', leaf_col=0x4a7230, stem_col=0x5a7a3a, stem_r=.004,
                           lean=(.15, .9), arch=.5, mulch=True),
    'marigold': dict(title='French marigold (Tagetes patula)', kind='marigold', stems=11, spread=.10, H=.24, R=.026, cols=[0xf8a010, 0xf28a0c, 0xf8c018],
                     leaf_L=.045, leaf_W=.02, leaf_col=0x2e5422, stem_col=0x4a6a30, stem_r=.0025, bend=.3, stem_lean=.6, mulch=True),
    'petunia_purple': dict(title='Petunia, purple (Petunia x atkinsiana)', kind='petunia', stems=16, spread=.12, H=.20, R=.032, cols=[0x6a2088, 0x7a2a98, 0x5e1a7e],
                           throat=0xf0e0a0, leaf_L=.05, leaf_W=.028, leaf_col=0x4a6e2e, stem_col=0x5a7a3a, stem_r=.0028, bend=.6, stem_lean=.9, mulch=True),
    'pansy': dict(title='Pansy, mixed (Viola x wittrockiana)', kind='pansy', stems=9, spread=.07, H=.14, R=.030, cols=[0xf0d020, 0x5a3aa8, 0xf4f0f0],
                  face=0x2a1838, nleaves=14, leaf_L=.05, leaf_W=.03, cut='ovate', leaf_col=0x3e6a2a, stem_col=0x5a7a3a, stem_r=.002, stem_lean=.4, mulch=True),
    'hosta': dict(title="Hosta, variegated (Hosta 'Francee' type)", kind='hosta', stems=0, nbig=26, pet_L=.22, leaf_L=.20, leaf_W=.15, leaf_col=0x3a5e2a,
                  variegated=True, stem_col=0x6a8a4a, spread=.1),
}

KITS = {
    'scn_flowers_bulbs': (['tulip_red', 'daffodil', 'daylily_orange', 'sunflower'], 'Flowers 1: tulip, daffodil, daylily, sunflower'),
    'scn_flowers_perennials': (['shasta_daisy', 'black_eyed_susan', 'purple_coneflower', 'hosta'], 'Flowers 2: Shasta daisy, black-eyed Susan, coneflower, hosta'),
    'scn_flowers_bedding': (['marigold', 'petunia_purple', 'pansy'], 'Flowers 3: marigold, petunia, pansy'),
}
