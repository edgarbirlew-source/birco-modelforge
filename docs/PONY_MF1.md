# MF-PONY1: four pony-car look-alikes, sculpted-volume body engine (2026-11-21)

Owner order (Edgar, 2026-11-21, via the Cross Country Chaos project): "Have ModelForge make them" for the four Mustang
look-alikes after he rejected the game-side loft builds ("These renderings look like mopar and not mustangs", 4/10).
References are Edgar's own phone screenshots (project uploads 26353939 '70 fastback, e5f59156 '69 restomod,
c263cdb5 modern widebody, 3078c5a0 modern track car). They are look references only (MF-R003): sizes come from the
real cars' published dimensions, recorded in each `recon/pony/body_<car>.py` header as proportions, not measurements.

## Why a new engine
The game-side builders lofted one cross-section along the car, which gives slab sides, a level belt and a flat nose.
`recon/pony/` builds each body as one signed field (smooth unions and subtractions of shaped primitives, `field.py`,
`ponybody.py`) and extracts the surface with marching cubes. That gives what the lofts could not:
- a deep grille opening under a jutting hood brow, lamp pods, slanted lamp slots, vents and scoops as real recesses
- a crisp character crease that leans in above and tucks under below, kicking up over the rear wheel (hip)
- fender peaks standing proud of the hood, a fastback cabin with wide sail panels into a ducktail deck
- blended flares that grow out of the side, fillets where shapes meet

`mesh.py` then smooths the marching-cubes ripple (Taubin), straightens every material border (glass, stripes, grille)
and decimates each material region with its border locked, so neighbours share every border vertex (no cracks).
Parts (`blib.py`, `common.py`, `parts_<car>.py`) are placed by probing the body field, so bumpers, trim, lamps and
mirrors sit on the real surface. No logos, emblems, badge text or maker names anywhere.

## Build
    pip install bpy scikit-image pyfqmr
    bash recon/pony/run.sh fastback70 /tmp/pony      # also restomod69, widebody, trackgt
    python3 -m recon.pony.board /tmp/pony evidence/pony_mf1/board_vs_photos.jpg

`render.py` has a camera matched by eye to each photo (`photo_<car>`), so every board puts the model beside the photo
from the same angle.

## Release to CCC (INTEGRATION_CONTRACT)
GLB, metres, Y up, nose -Z, wheels `wheel_FL/FR/RL/RR`, paint on `paint_gloss` (paint shop), no Draco/KTX2.

| car | body tris | wheel tris (4) | size L x W x H (m) | file |
|---|---|---|---|---|
| fastback70 | 57,354 | 12,704 | 4.885 x 1.852 x 1.285 | 1.7 MB |
| restomod69 | 58,584 | 12,704 | 4.922 x 2.021 x 1.245 | 1.7 MB |
| widebody | 55,226 | 12,944 | 4.839 x 2.087 x 1.385 | 1.6 MB |
| trackgt | 55,554 | 12,704 | 4.909 x 2.037 x 1.475 | 1.7 MB |

Hashes: `evidence/pony_mf1/SHA256SUMS`. Board: `evidence/pony_mf1/board_vs_photos.jpg`.

## Honest status
Prototype, not approved. The structure now follows each photo (front opening and lamps, crease and hip, fastback
roof, tail lamps), but surfaces are untextured paint with no baked normal map, the modern fronts are simpler than the
photos (no grille texture, no lamp internals), and the wheels are simplified. Next pass candidates: bake normal and AO
maps in Blender (GT40 step 8), real grille mesh texture, finer lamp internals, raised-letter tyres for the '70.
