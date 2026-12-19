# Lifeucate ModelForge reference dimensions

Generated 2026-12-14 from the nine approved view sheets in /workspace/lifeucate-refs/views/ (PIL/numpy silhouette extents plus visual reading of each part). Machine-readable data: one JSON per object in this folder (schema modelforge-dims/1). Annotated sheets: <sheet>-views-dimensioned.png.

## Conventions

- Units: **metres**. Y-up. **+Z = front** of vehicle / facade of building / seat-front of bench / main port of hydrant. **+X = object left** (the right-hand side of the *front-view* image, glTF convention). Origin = ground-level centre of the object (X=0 centreline, Z=0 mid-length / mid-depth of the main walls or body). Y=0 = ground (bakery: bottom of the 0.3 m pavement slab; house: foundation grade).
- The side view in every sheet shows the object's left side (+X) with the FRONT (+Z) at the image LEFT. Front-view X = (px-cx)/s, back-view X = (cx-px)/s.
- Scale: one real-world anchor per object, everything else scaled from measured pixel proportions. Each view is normalised separately by matching ground-to-top height (the generated views are not perfectly orthographic: front/back views of vehicles are 2-7% larger than the side view). Measurement accuracy is about +/-2 px, i.e. roughly +/-3 cm for props and +/-3-5 cm for vehicles/buildings. Labels on the annotated sheets show 2 decimals; treat anything below 5 cm as noise.
- Part boxes in the JSON are measured in one or two views: bounds.x from front/back view, bounds.z from the side view, bounds.y from whichever view was listed first (null = not visible on the sheet). mirrored_x: true means a copy exists at -X.

## Overall dimensions

| Object | Category | Anchor | W (X) m | H (Y) m | L/D (Z) m | Notes |
|---|---|---|---|---|---|---|
| Bakery shopfront (bakery.json) | building | wall height to parapet-cap top = 5.00 m | 6.06 | 5.61 | 5.06 | parapet top 5.00 (cupcake to 5.61); walls 6.06 x 5.06; pavement slab 8.02 x 6.90 |
| Porch house (house.json) | building | eave height above foundation grade = 5.60 m | 8.64 | 8.52 | 9.55 | walls 7.33 x 5.96; eave 5.60, ridge 7.77, gable peak 8.15, chimney 8.52 |
| Compact pickup (pickup.json) | vehicle | length = 5.30 m | 2.27 | 2.20 | 5.30 | W body; 2.40 incl. mirrors; wheel dia 0.93, wheelbase 3.34, track 1.88 |
| Food truck (foodtruck.json) | vehicle | length = 6.00 m | 2.76 | 4.53 | 6.00 | W body; 3.20 incl. mirrors; wheel dia 1.00, wheelbase 3.65, track 2.30; body roof 3.87, exhaust hood top 4.53 |
| Street tree (tree.json) | vegetation | overall height = 7.00 m | 5.18 | 7.00 | 5.06 | canopy dia 5.18, canopy base 2.44, trunk dia 0.69, root flare dia 2.07 |
| Street lamp (street-lamp.json) | prop | overall height = 4.00 m | 0.62 | 4.00 | 0.62 |  |
| Bench (bench.json) | prop | overall width = 1.80 m | 1.80 | 1.01 | 0.84 |  |
| Trash bin (trash-bin.json) | prop | overall height = 1.00 m | 0.73 | 1.00 | 0.73 |  |
| Fire hydrant (fire-hydrant.json) | prop | overall height = 0.80 m | 0.48 | 0.80 | 0.37 |  |
| Hatchback (hatchback.json) | vehicle | length = 3.80 m | 2.13 | 2.22 | 3.80 | W body; 2.33 incl. mirrors; wheel dia 0.73, wheelbase 2.51, track 1.80 |
| Delivery van (van.json) | vehicle | length = 5.20 m | 2.47 | 2.80 | 5.20 | W body; 2.74 incl. mirrors; wheel dia 0.86, wheelbase 3.34, track 2.07 |
| Mini bus (bus.json) | vehicle | length = 6.50 m | 2.96 | 3.81 | 6.50 | W body; 3.39 incl. mirrors; wheel dia 1.09, wheelbase 3.61, track 2.40 |

Bounding box = body width excluding mirrors; includes exhaust hood for the food truck (vehicles) / whole building incl. porches/roof overhang, chimney and cupcake sign; excludes pavement slab and planters (buildings).

## Bakery shopfront (brick, striped awning, cupcake sign) (bakery.json)

Anchor: Small one-storey shopfront; 5.0 m to the top of the parapet caps (walls ~4.6 m). Scale then gives a 6.1 m wide facade and 5.1 m deep footprint. Y=0 is the bottom of the pavement slab; building base sits on the 0.3 m slab.

Key dimensions (m): door width 0.97; door height 2.19; shop window width 3.05; shop window height 1.92; shop window sill height 1.06; front awning width 4.31; front awning top y 4.09; front awning bottom y 2.93; door canopy width 1.46; cupcake sign width 1.28; cupcake sign height 1.61; cornice band height 0.22; chalkboard height 1.32

| Part | Kind | Size X x Y x Z (m) | Centre X, Y, Z (m) | Mirrored |
|---|---|---|---|---|
| building body | wall | 6.06 x 5.00 x 5.33 | 0.00, 2.80, -0.00 |  |
| parapet cap block | trim | 0.57 x 0.30 x - | -2.73, 5.07, - | yes |
| cornice band | trim | 6.16 x 0.22 x 5.57 | 0.00, 4.19, 0.07 |  |
| front awning | awning | 4.31 x 1.16 x - | -0.93, 3.51, - |  |
| shop window | window | 3.05 x 1.92 x - | -0.73, 2.02, - |  |
| window riser wall | wall | 3.05 x 0.74 x - | -0.73, 0.67, - |  |
| door frame | door | 1.00 x 2.90 x - | 2.03, 1.75, - |  |
| door leaf | door | 0.97 x 2.19 x - | 2.02, 1.42, - |  |
| door canopy | awning | 1.46 x 0.67 x - | 2.16, 3.53, - |  |
| cupcake sign | sign | 1.28 x 1.61 x - | 2.07, 5.11, - |  |
| A-frame chalkboard | prop | 1.19 x 1.32 x - | 0.92, 0.72, - |  |
| planter (left) | prop | 1.08 x 1.59 x - | -3.10, 0.98, - |  |
| planter (right) | prop | 0.91 x 1.30 x - | 3.39, 0.93, - |  |
| flower box | prop | 1.12 x 1.02 x - | -0.09, 0.70, - |  |
| side awning flap | awning | 0.61 x 1.22 x - | 3.31, 3.37, - |  |
| pavement slab | slab | 8.02 x 0.52 x 6.90 | 0.14, 0.04, -0.15 |  |
| side awning | awning | - x 1.15 x 5.09 | -, 3.58, -0.12 |  |
| side window | window | - x 1.69 x 4.15 | -, 1.99, -0.10 |  |
| back wall | wall | 4.80 x 5.05 x - | 0.00, 2.83, - |  |
| back awning flap L | awning | 0.66 x 1.20 x - | 2.73, 3.45, - |  |
| back awning flap R | awning | 0.67 x 1.20 x - | -2.72, 3.45, - |  |

Notes: Flat roof with brick parapet; stepped parapet caps at both corners (about 0.5 m square, 0.3 m high). Cream/sand brick upper band above cornice; red brick piers either side of door; storefront window left of door, door right of centre (X about +1.6 m). Striped awning projects ~0.65 m (from awning flap width on back/side views) and wraps the +X corner. Pavement slab 8.0 x 6.9 m, ~0.3 m thick, extends ~1.0 m beyond the walls on the sides.

Sheet disagreements / choices: Facade width: front view 247 px (6.06 m) vs back wall 195 px (4.79 m) vs side wall 217 px (5.33 m). The front is the reference for width; depth set to the 5.06 m mean of the side/back widths. View 3 (labelled side) shows a shop window + awning face, view 4 (back) is a plain brick wall with awning ends sticking out on BOTH sides. Interpreted: front = door+window facade (+Z), +X side face = window+awning, back/-X faces = plain brick; the -X awning end seen in the back view is optional. Cupcake sign appears only on the front/3-4 view.

## Two-storey porch house (cream siding, dark roof) (house.json)

Anchor: Typical two-storey house: eave fascia bottom at 5.6 m. Gives ridge 7.8 m, gable peak 8.2 m, chimney 8.5 m, wall footprint 7.3 x 5.9 m, 8.7 m wide porch. Y=0 is foundation grade; porch deck at 0.7 m (4 steps).

Key dimensions (m): door width 0.99; door height 2.09; porch deck height 0.70; chimney width 0.81; chimney depth 0.80; chimney top y 8.52; porch depth front 1.85; porch depth rear 1.67; upper window width 0.90; upper window height 1.24; step run total width 2.39

| Part | Kind | Size X x Y x Z (m) | Centre X, Y, Z (m) | Mirrored |
|---|---|---|---|---|
| main walls | wall | 7.33 x 5.60 x 5.96 | 0.09, 2.80, 0.00 |  |
| main roof (gable, ridge along X) | roof | 7.97 x 2.17 x 6.98 | 0.09, 6.68, -0.10 |  |
| front cross gable | roof | 4.23 x 2.55 x - | 0.02, 6.88, - |  |
| chimney | chimney | 0.81 x 1.72 x 0.80 | 2.79, 7.67, 2.10 |  |
| gable vent | window | 0.40 x 0.61 x - | -0.02, 6.80, - |  |
| upper centre window | window | 0.90 x 1.24 x - | 0.00, 5.22, - |  |
| upper centre shutters | trim | 1.91 x 1.24 x - | -0.02, 5.22, - |  |
| upper side window | window | 0.56 x 0.90 x 1.46 | -2.44, 4.97, 1.15 | yes |
| upper side window B | window | - x 1.12 x 1.43 | -, 4.82, -1.79 |  |
| lower side window | window | - x 1.27 x 1.46 | -, 2.14, 1.15 |  |
| lower side window B | window | - x 1.27 x 1.43 | -, 2.14, -1.79 |  |
| front porch roof | roof | 8.64 x 0.86 x 1.85 | 0.02, 3.99, 3.91 |  |
| porch fascia/beam | trim | 8.64 x 0.43 x - | 0.02, 3.34, - |  |
| porch column (outer) | column | 0.37 x 2.37 x - | -3.73, 1.95, - | yes |
| porch column (inner) | column | 0.38 x 2.37 x - | -1.39, 1.95, - | yes |
| porch railing section | rail | 1.87 x 0.84 x - | -2.51, 1.12, - | yes |
| front door | door | 0.99 x 2.09 x - | -0.02, 1.74, - |  |
| door surround | trim | 1.36 x 2.33 x - | -0.03, 1.86, - |  |
| porch window | window | 0.69 x 1.18 x - | -2.30, 2.19, - | yes |
| porch lamp | light | 0.28 x 0.63 x - | -0.97, 2.47, - | yes |
| porch steps | stairs | 2.39 x 1.04 x - | -0.07, 0.17, - |  |
| front porch deck | floor | 8.64 x 0.17 x 1.85 | 0.02, 0.71, 3.91 |  |
| mailbox | prop | 0.59 x 0.75 x - | -3.57, 1.01, - |  |
| rear porch roof | roof | 8.35 x 0.66 x 1.67 | -0.12, 3.69, -3.88 |  |
| rear porch deck | floor | - x 0.17 x 1.67 | -, 0.77, -3.88 |  |
| rear door | door | 0.89 x 1.97 x - | -0.40, 1.70, - |  |
| chimney (back view) | chimney | 0.72 x 1.68 x - | 2.49, 7.70, - |  |

Notes: Roof: main gable roof, ridge along X (gable ends at +/-X), pitch ~34 deg, ~0.3 m eave overhang; front cross-gable ~50 deg pitch, 4.2 m wide, peak 0.4 m above the main ridge; chimney on the +X side, 2.4-3.2 m from centre, rises ~0.7 m above the main ridge. Porch: front porch at +Z, 1.85 m deep, 8.7 m wide roof (hip/shed porch roof ~15 deg), 4 columns (+/-1.9 m inner, +/-3.8 m outer), railing 0.8 m, 5 steps ~2.4 m wide to a 0.7 m deck. Rear porch at -Z (1.7 m deep) mirrors it, with a rear door. Walls: horizontal lap siding, shutters on every window, two windows per floor on the side walls.

Sheet disagreements / choices: The sheet "back" view is a second porch facade (door, steps, mailbox on the opposite side). With the side view showing porches at BOTH ends, the house is modelled with matching front and rear porches. Side view shows the main roof as a flat-topped slab with a tiny rake at the right end; the 3/4 view and front view show gable ends at +/-X. Used gable ends (ridge along X); roof height is the same in all views (2.17 m rise). Front view wall extent (211 px) vs back view (212 px): agree. Side body depth 171 px (5.95 m).

## Compact pickup (blue extended-cab) (pickup.json)

Anchor: Compact extended-cab pickup ~5.3 m long as briefed. The sheet is chunky (H/L=0.41) so height is 2.2 m (real ~1.8 m); the sheet proportions are kept.

Wheels: dia 0.93 m, tyre width 0.41 m, track 1.88 m, wheelbase 3.34 m, axle height 0.46 m, axles at Z=+1.74 (front) / -1.60 (rear), overhangs 0.91 front / 1.05 rear, body ground clearance 0.42 m.

| Part | Kind | Size X x Y x Z (m) | Centre X, Y, Z (m) | Mirrored |
|---|---|---|---|---|
| hood | body | - x 1.07 x 1.54 | -, 0.95, 1.88 |  |
| cab | body | - x 1.77 x 1.84 | -, 1.30, 0.19 |  |
| cargo bed | body | - x 1.15 x 1.92 | -, 0.99, -1.69 |  |
| front door | door | - x 1.53 x 1.13 | -, 1.29, 0.63 |  |
| rear half-door | door | - x 1.53 x 0.80 | -, 1.29, -0.33 |  |
| front door window | window | - x 0.53 x 0.71 | -, 1.79, 0.55 |  |
| rear door window | window | - x 0.53 x 0.45 | -, 1.79, -0.24 |  |
| windshield | window | 1.60 x 0.53 x - | 0.00, 1.83, - |  |
| rear window | window | 1.45 x 0.47 x - | -0.03, 1.83, - |  |
| grille | grille | 1.11 x 0.39 x - | -0.02, 1.10, - |  |
| headlight | light | 0.39 x 0.25 x 0.24 | -0.79, 1.15, 2.42 | yes |
| front bumper | bumper | 2.15 x 0.53 x 0.48 | 0.00, 0.64, 2.41 |  |
| rear bumper | bumper | 2.31 x 0.34 x 0.47 | 0.00, 0.69, -2.43 |  |
| tail light | light | 0.20 x 0.40 x 0.17 | 0.99, 1.20, -2.50 | yes |
| tailgate | body | 1.80 x 0.72 x - | 0.00, 1.21, - |  |
| side mirror | mirror | 0.31 x 0.24 x 0.31 | -1.05, 1.60, 0.94 | yes |

Notes: Extended cab: two forward doors plus small rear-hinged half doors. Cargo-bed floor depth is not visible on the sheet; assume floor ~0.35 m below the bed-rail top. Tyres are large and chunky (dia ~0.93 m) - stylized.

Sheet disagreements / choices: Front/back view body widths differ by ~4% (2.23 vs 2.31 m); mean 2.27 m used. Front and back views are drawn ~5-7% larger than the side view at equal height (slight perspective); each view was normalized by matching ground-to-roof height.

## Food truck (teal/cream) (foodtruck.json)

Anchor: Food truck ~6.0 m (brief 6-7 m). Body is tall (H/L=0.64): 3.9 m body, 4.5 m to top of exhaust hood. A longer anchor would make it taller still.

Wheels: dia 1.00 m, tyre width 0.45 m, track 2.30 m, wheelbase 3.65 m, axle height 0.51 m, axles at Z=+1.99 (front) / -1.66 (rear), overhangs 1.01 front / 1.34 rear, body ground clearance 0.48 m.

| Part | Kind | Size X x Y x Z (m) | Centre X, Y, Z (m) | Mirrored |
|---|---|---|---|---|
| serving window opening | opening | - x 1.06 x 2.59 | -, 2.37, -1.04 |  |
| striped awning | awning | - x 0.65 x 2.92 | -, 3.16, -1.10 |  |
| counter shelf | shelf | - x 0.13 x 2.91 | -, 1.57, -1.06 |  |
| exhaust hood | equipment | 1.03 x 0.66 x 1.01 | 0.00, 4.20, 0.73 |  |
| cab door | door | - x 2.58 x 0.99 | -, 1.90, 1.24 |  |
| cab door window | window | - x 1.03 x 0.79 | -, 2.60, 1.26 |  |
| quarter window | window | - x 1.06 x 0.39 | -, 2.59, 2.00 |  |
| fryer/griddle unit | equipment | - x 0.71 x 0.54 | -, 1.99, -2.01 |  |
| windshield pane | window | 1.18 x 1.10 x - | -0.63, 2.65, - | yes |
| grille | grille | 1.27 x 0.63 x - | 0.01, 1.14, - |  |
| headlight | light | 0.43 x 0.44 x - | -0.94, 1.21, - | yes |
| front bumper | bumper | 2.89 x 0.34 x 0.29 | -0.00, 0.61, 2.86 |  |
| rear bumper | bumper | 2.90 x 0.32 x 0.33 | 0.00, 0.62, -2.84 |  |
| rear double doors | door | 1.94 x 2.68 x - | 0.00, 2.14, - |  |
| rear door window | window | 0.67 x 0.94 x - | 0.47, 2.72, - | yes |
| tail light stack | light | 0.18 x 0.72 x - | 1.16, 1.48, - | yes |
| side mirror | mirror | 0.26 x 0.47 x 0.18 | -1.53, 2.35, 1.84 | yes |

Notes: Exhaust hood sits on the roof just behind the cab (Z about +0.4 to -0.8 m), cylinder + cap, ~0.65 m tall. Teal lower / cream upper two-tone, split ~1.6 m above ground. Serving side is the vehicle left (+X); right side not shown on sheet - assume plain panel.

Sheet disagreements / choices: Serving counter/awning only on the +X side view; no sheet view shows the -X side, assumed plain.

## Street tree (round broadleaf) (tree.json)

Anchor: Street tree 6-8 m; 7.0 m used. Canopy 5.2 m wide, trunk ~0.7 m wide at mid height, 2.07 m root flare at the ground.

Key dimensions (m): trunk diameter mid 0.69; root flare diameter 2.07; root flare height 0.88; trunk clear height to canopy 2.44

| Part | Kind | Size X x Y x Z (m) | Centre X, Y, Z (m) | Mirrored |
|---|---|---|---|---|
| canopy | canopy | 5.19 x 4.56 x 5.06 | 0.00, 4.72, 0.02 |  |
| trunk (mid height) | trunk | 0.69 x 2.33 x - | 0.04, 1.27, - |  |
| root flare | trunk | 2.07 x 0.88 x - | 0.04, 0.44, - |  |
| top lobe | canopy | 2.64 x 1.45 x - | 0.02, 6.27, - |  |
| left-mid lobe | canopy | 1.94 x 1.38 x - | -1.19, 5.29, - |  |
| right-mid lobe | canopy | 2.46 x 1.51 x - | 0.97, 5.18, - |  |
| front-left lobe | canopy | 2.25 x 1.86 x - | -0.69, 4.01, - |  |
| front-right lobe | canopy | 1.60 x 1.51 x - | 1.10, 3.71, - |  |
| left outer lobe | canopy | 1.12 x 2.02 x - | -2.03, 3.50, - |  |
| right outer lobe | canopy | 1.21 x 2.07 x - | 1.99, 3.47, - |  |

Notes: Crown is built from ~7 overlapping rounded lobes (see parts) on a short trunk with 3-4 branches forking at ~2.6 m; roughly rotationally symmetric - the four views differ only in leaf clumping. Root flare: 3-4 buttress roots spreading to 2.07 m diameter over the bottom 0.9 m of the trunk. Canopy bottom is ragged at 2.45 m (lowest leaves); fork of the main branches ~2.6 m.

Sheet disagreements / choices: Four views differ slightly in leaf clumping; canopy width varies 294-301 px (5.08-5.20 m) between views; 5.2 m used (front).

## Street lamp (cast-iron post, glowing globe) (street-lamp.json)

Anchor: Pedestrian street lamp ~4 m; globe 0.6 m, post 0.16 m dia, base 0.62 m.

Key dimensions (m): globe centre height y 3.50; globe height 0.59

| Part | Kind | Size X x Y x Z (m) | Centre X, Y, Z (m) | Mirrored |
|---|---|---|---|---|
| finial + cap | head | 0.29 x 0.22 x - | -0.01, 3.89, - |  |
| globe | light | 0.61 x 0.59 x - | -0.01, 3.50, - |  |
| globe collar | trim | 0.34 x 0.11 x - | -0.01, 3.16, - |  |
| neck collar | trim | 0.23 x 0.16 x - | -0.01, 2.94, - |  |
| pole | post | 0.16 x 1.66 x - | 0.00, 2.03, - |  |
| lower collar | trim | 0.27 x 0.11 x - | 0.00, 1.14, - |  |
| base flare | base | 0.42 x 0.72 x - | -0.01, 0.64, - |  |
| plinth ring | base | 0.52 x 0.11 x - | 0.00, 0.22, - |  |
| base disc | base | 0.61 x 0.16 x - | -0.01, 0.08, - |  |

Notes: Rotationally symmetric about the Y axis: all four views identical; side/back confirm round section. Globe centre at 3.5 m; globe emissive (warm white).

## Park bench (wood slats, cast-iron ends) (bench.json)

Anchor: Standard 1.8 m park bench; gives H 1.0 m, depth 0.83 m, seat 0.52 m (a little tall/chunky vs real 0.45 m).

Key dimensions (m): seat front height 0.53; backrest slat span x 1.48; armrest height 0.73

| Part | Kind | Size X x Y x Z (m) | Centre X, Y, Z (m) | Mirrored |
|---|---|---|---|---|
| backrest slats (3) | slats | 1.48 x 0.42 x 0.24 | 0.01, 0.78, -0.22 |  |
| seat slats | slats | 1.64 x 0.13 x - | -0.00, 0.47, - |  |
| armrest scroll | iron | 0.14 x 0.23 x 0.52 | -0.81, 0.62, 0.11 | yes |
| end frame | iron | 0.18 x 1.01 x 0.84 | -0.81, 0.50, 0.00 | yes |
| foot | iron | 0.12 x 0.07 x - | -0.84, 0.03, - | yes |
| seat | slats | - x 0.12 x 0.57 | -, 0.52, 0.12 |  |

Notes: Backrest leans back ~22 deg; seat slopes slightly down towards the back (front edge ~0.05 m higher). Three backrest slats ~0.12 m tall with 0.02 m gaps; seat slats similar; cast-iron scroll armrests at both ends at ~0.76 m. Two iron end frames, each with front and back legs and a foot.

Sheet disagreements / choices: Seat height 0.52 m from the front view vs 0.58 m (side view, front edge of slats); 0.52 m used (front slat top).

## Trash bin (slatted can with lid and handle) (trash-bin.json)

Anchor: Street litter bin ~1 m tall incl. handle; lid 0.73 m, body 0.66 m. Fairly squat/wide vs real bins (0.55-0.6 m).

Key dimensions (m): lid thickness 0.10; handle width 0.26; handle height above lid 0.09; body height 0.71

| Part | Kind | Size X x Y x Z (m) | Centre X, Y, Z (m) | Mirrored |
|---|---|---|---|---|
| lid | lid | 0.73 x 0.10 x - | 0.00, 0.86, - |  |
| handle | handle | 0.26 x 0.09 x - | 0.01, 0.95, - |  |
| body | body | 0.66 x 0.71 x - | 0.00, 0.46, - |  |
| reinforcing band | trim | 0.64 x 0.09 x - | -0.00, 0.68, - |  |
| base ring | base | 0.63 x 0.14 x - | 0.00, 0.07, - |  |

Notes: Round, rotationally symmetric; body slightly tapered (0.66 m at top to 0.63 m at base), vertical slat ribs, one reinforcing band, lid with rolled rim and a top loop handle.

## Fire hydrant (red) (fire-hydrant.json)

Anchor: Typical hydrant ~0.8 m tall; barrel 0.27 m dia, nozzle span 0.48 m, base 0.37 m.

Key dimensions (m): barrel height 0.44; dome height 0.14; nozzle cap height 0.16; port diameter 0.19; port centre height y 0.39; side nozzle centre height y 0.40

| Part | Kind | Size X x Y x Z (m) | Centre X, Y, Z (m) | Mirrored |
|---|---|---|---|---|
| top cap | cap | 0.06 x 0.03 x - | 0.00, 0.78, - |  |
| bonnet | cap | 0.11 x 0.03 x - | 0.00, 0.75, - |  |
| dome | dome | 0.26 x 0.14 x - | 0.00, 0.66, - |  |
| flange | trim | 0.34 x 0.06 x - | 0.00, 0.57, - |  |
| barrel | body | 0.27 x 0.44 x - | 0.00, 0.32, - |  |
| side nozzle cap | nozzle | 0.12 x 0.16 x - | -0.18, 0.40, - | yes |
| front port | nozzle | 0.19 x 0.20 x - | 0.00, 0.39, - |  |
| base | base | 0.37 x 0.10 x - | 0.00, 0.05, - |  |

Notes: Main pumper port faces +Z (front); two side nozzles at +/-X (centres ~0.4 m above ground); round barrel; domed bonnet with a short top nut.

Sheet disagreements / choices: Side view is narrower than front (70 px vs 83 px: nozzles at +/-X are not visible edge-on) - consistent.

## Hatchback (orange/cream) (hatchback.json)

Anchor: Small 5-door hatch. Brief suggested ~4.0 m; 3.8 m used because the sheet is very tall and boxy (H/L=0.58), giving H 2.2 m. 3.8 m keeps tyres (0.73 m) and width plausible.

Wheels: dia 0.73 m, tyre width 0.31 m, track 1.80 m, wheelbase 2.51 m, axle height 0.38 m, axles at Z=+1.19 (front) / -1.32 (rear), overhangs 0.71 front / 0.58 rear, body ground clearance 0.27 m.

| Part | Kind | Size X x Y x Z (m) | Centre X, Y, Z (m) | Mirrored |
|---|---|---|---|---|
| windshield | window | 1.63 x 0.65 x - | 0.01, 1.78, - |  |
| front door window | window | - x 0.63 x 0.92 | -, 1.73, 0.04 |  |
| rear door window | window | - x 0.56 x 0.63 | -, 1.75, -0.90 |  |
| front door | door | - x 1.75 x 1.21 | -, 1.17, 0.13 |  |
| rear door | door | - x 1.73 x 0.85 | -, 1.16, -0.92 |  |
| headlight | light | 0.34 x 0.34 x 0.21 | -0.74, 1.01, 1.72 | yes |
| front bumper | bumper | 2.09 x 0.56 x 0.40 | -0.01, 0.52, 1.70 |  |
| lower grille | grille | 1.01 x 0.19 x - | 0.00, 0.45, - |  |
| upper grille slot | grille | 0.89 x 0.08 x - | -0.00, 0.89, - |  |
| rear glass | window | 1.54 x 0.60 x - | 0.01, 1.78, - |  |
| hatch | body | 1.41 x 0.65 x - | 0.00, 1.16, - |  |
| tail light | light | 0.24 x 0.35 x 0.15 | 0.84, 1.18, -1.74 | yes |
| rear bumper | bumper | 2.10 x 0.47 x 0.32 | 0.01, 0.59, -1.74 |  |
| side mirror | mirror | 0.27 x 0.24 x 0.32 | -1.04, 1.51, 0.50 | yes |

Notes: Two-tone: orange upper body, cream lower body/bumpers (split ~0.55 m above ground). Tall, rounded, kei-style proportions: keep H/L=0.58.

Sheet disagreements / choices: Front and back views are ~5% larger than the side view at equal height; each view normalized by matching ground-to-roof height.

## Delivery van (yellow/teal) (van.json)

Anchor: Delivery/mini van ~5.2 m (brief 5.0-5.5 m). Height 2.8 m, a bit tall for a real van but consistent with the sheet.

Wheels: dia 0.86 m, tyre width 0.38 m, track 2.07 m, wheelbase 3.34 m, axle height 0.44 m, axles at Z=+1.75 (front) / -1.59 (rear), overhangs 0.85 front / 1.01 rear, body ground clearance 0.36 m.

| Part | Kind | Size X x Y x Z (m) | Centre X, Y, Z (m) | Mirrored |
|---|---|---|---|---|
| cab door | door | - x 2.09 x 1.30 | -, 1.41, 1.06 |  |
| sliding door | door | - x 2.09 x 1.42 | -, 1.41, -0.30 |  |
| rear body panel | body | - x 2.09 x 1.35 | -, 1.41, -1.68 |  |
| cab window | window | - x 0.80 x 1.01 | -, 2.07, 1.05 |  |
| cargo window 1 | window | - x 0.76 x 1.20 | -, 2.09, -0.32 |  |
| cargo window 2 | window | - x 0.76 x 1.09 | -, 2.09, -1.58 |  |
| windshield | window | 2.04 x 0.84 x - | 0.01, 2.13, - |  |
| grille | grille | 1.07 x 0.39 x - | 0.01, 0.92, - |  |
| headlight | light | 0.33 x 0.34 x - | -0.82, 0.96, - | yes |
| front bumper | bumper | 2.43 x 0.29 x 0.41 | -0.00, 0.52, 2.40 |  |
| rear bumper | bumper | 2.49 x 0.31 x 0.54 | 0.00, 0.54, -2.33 |  |
| tail light | light | 0.20 x 0.54 x 0.17 | 1.13, 1.25, -2.44 | yes |
| rear window | window | 1.79 x 0.84 x - | 0.01, 2.12, - |  |
| rear doors (split) | door | 2.02 x 2.06 x - | 0.02, 1.72, - |  |
| side mirror | mirror | 0.25 x 0.40 x 0.20 | -1.27, 1.83, 1.55 | yes |

Notes: Yellow upper / teal lower body, split ~1.2 m above ground. Rear doors split down the centre (X=0). Sliding door on the side between cab door and rear panel; no windows on the rear body panel except the two cargo windows.

Sheet disagreements / choices: Front/back views ~2-4% larger than the side view at equal height; normalized per view.

## Mini city/school bus (yellow) (bus.json)

Anchor: Brief suggested 10-12 m, but the sheet is a stubby mini-bus (H/L=0.59): at 10 m it would be 5.9 m tall with 1.7 m wheels. 6.5 m long gives H 3.8 m, wheel dia 1.08 m, width 2.9 m - plausible for a shuttle bus. Change anchor_L if a longer bus is wanted (everything scales linearly).

Wheels: dia 1.09 m, tyre width 0.44 m, track 2.40 m, wheelbase 3.61 m, axle height 0.56 m, axles at Z=+1.89 (front) / -1.73 (rear), overhangs 1.36 front / 1.52 rear, body ground clearance 0.51 m.

| Part | Kind | Size X x Y x Z (m) | Centre X, Y, Z (m) | Mirrored |
|---|---|---|---|---|
| entry door | door | - x 2.22 x 1.24 | -, 2.11, 2.10 |  |
| cab window | window | - x 1.02 x 0.95 | -, 2.61, 2.01 |  |
| passenger window 1 | window | - x 1.08 x 0.91 | -, 2.62, 0.78 |  |
| passenger window 2 | window | - x 1.08 x 0.91 | -, 2.62, -0.28 |  |
| passenger window 3 | window | - x 1.08 x 0.92 | -, 2.62, -1.34 |  |
| passenger window 4 | window | - x 1.08 x 0.89 | -, 2.62, -2.40 |  |
| cream stripe | trim | - x 0.36 x 6.50 | -, 1.79, 0.00 |  |
| destination board | sign | 1.92 x 0.37 x - | -0.02, 3.48, - |  |
| windshield | window | 2.66 x 1.18 x - | -0.02, 2.56, - |  |
| grille | grille | 1.41 x 0.53 x - | -0.03, 1.18, - |  |
| headlight | light | 0.46 x 0.48 x - | -1.08, 1.21, - | yes |
| front bumper | bumper | 3.01 x 0.39 x 0.38 | -0.03, 0.62, 3.06 |  |
| rear bumper | bumper | 3.00 x 0.38 x 0.35 | 0.01, 0.62, -3.08 |  |
| rear window | window | 2.24 x 1.09 x - | 0.01, 2.64, - |  |
| tail light | light | 0.25 x 0.38 x - | 1.17, 1.33, - | yes |
| plate recess | trim | 1.14 x 0.43 x - | 0.00, 1.14, - |  |
| side mirror | mirror | 0.31 x 0.49 x - | -1.64, 2.25, - | yes |

Notes: Single entry door just behind the nose, ahead of the front wheel (about Z +2.6 to +1.4 m), with the cab window set into it. Cream stripe/trim runs the full length at ~1.9-2.0 m height; cream wheel-arch trim. Flat roof, slightly rounded corners; destination board above the windshield.

Sheet disagreements / choices: Sheet shows a mini-bus rather than a 10-12 m city bus; anchor changed (see anchor.rationale).
