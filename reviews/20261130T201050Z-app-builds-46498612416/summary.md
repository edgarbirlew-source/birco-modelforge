# Release review: Claude, Gemini and OpenAI

2026-11-30T20:12:30.891Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Pressed Tin Tile | fix first, 2/10 | fix first, 2/10 | fix first, 3/10 | fix first (0 of 3 ready) |
| Hansom Cab | fix first, 3/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Medical Exam Table | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |

### Pressed Tin Tile (`job-20261130T194530Z-7d98e3`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. The embossed floral pattern and raised border are well drawn, but they have been applied to a solid cube rather than a thin 1 cm flat tile, which the brief specifically forbids. Rebuild the model as a single flat square sheet with one decorated face and thin edges. Also add stronger aged silver-paint wear.
- major: Overall shape: The model is a full cube of equal width, height and depth instead of a thin flat sheet. The three-quarter view shows three identical embossed faces at full depth.
- major: Side and rear faces: The front, side-left and rear views each show the same full floral panel with a raised border. On a 1 cm tile these faces should be thin plain edges, but here every side is decorated as a face.
- minor: Corner edges: Each face has its own raised border, so the borders double up at the cube's corners and form thick rounded bars. A real tile would have one border around its single face.
- minor: Surface texture: The finish is a flat, uniform grey with little aged silver-paint character. There is no visible wear, rust or paint loss in the recesses, so it reads more like cast stone than painted tin.
- minor: Lower-left of front and side faces: There is a small dark smudge or artefact mark near the lower-left border.

**Gemini** (gemini-3.8-flash): fix first, 2/10. The asset completely fails the primary geometric requirement: instead of a thin, flat ceiling tile sheet, it has been generated as a full cube with the pattern duplicated on every face.
- major: overall mesh: The model is a solid 3D cube rather than a thin flat sheet/tile (1 cm thick) as explicitly specified. All visible sides are identical square faces.
- minor: edges / corners: Cube edges show seams where the identical floral relief maps abruptly meet at 90-degree angles around the block.

**OpenAI** (gpt-4.1): fix first, 3/10. This asset does not match the intended use: it should be a thin, flat tile, not a cube. Please remodel it as a single, flat, thin square with the embossed pattern only on one face and a realistic tin texture. The current shape is not suitable for a ceiling tile asset.
- major: overall shape: The model is a thick cube, not a thin flat tile as required. It appears to be equally deep on all sides, resembling a box rather than a tile.
- major: side profile: The side views show the same embossed pattern and thickness as the front, confirming the model is not a thin sheet but a solid block.
- minor: material/texture: The material does resemble aged tin, but the uniformity and lack of visible wear or variation on the edges reduces realism.

### Hansom Cab (`job-20261130T194530Z-8e30de`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This is a reasonably convincing Victorian four-wheeled coach, but it is not a hansom cab. It has four wheels, side doors and a single pole, and it lacks the rear raised driver's seat and the shafts. The textures also carry heavy speckle noise, so the model needs to be rebuilt to the correct hansom design and cleanly retextured before it goes into the library.
- major: Overall configuration / wheels: The model has four wheels, two small at the front and two large at the rear. A hansom cab has one pair of large wheels under the cab body.
- major: Driver's seat: There is no raised driver's seat behind and above the roof at the rear. The roof carries only a luggage rail with two cushions.
- major: Front of cab: There are no folding front doors or open front. Entry is through a side door with a knob, and the front view shows a closed, glazed body with a seat bench.
- major: Shafts: A single central pole extends forward at the front of the undercarriage (side view, right) instead of a pair of shafts.
- major: Textures across body, roof and undercarriage (front and rear views): The surfaces are covered in black and white speckle noise that looks like scan artefacts, and the undercarriage and axle area have smeared, blotchy texturing.
- minor: Roof, front-left corner: A tall, thin speckled rod (whip or lamp post) sticks straight up well above the roofline and reads as a stray spike.
- minor: Undercarriage / perch and springs: The undercarriage is lumpy, with fused and indistinct geometry between the wheels. Fine members are blobby and broken up with white texture patches.
- minor: Materials: Brass reads as dull grey or beige, for example the hub caps and lamps. Leather and wood are hard to tell apart, and everything is a near-uniform dark brown-black.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset fails to match the specifications of a Hansom cab, featuring four wheels and incorrect driver placement, alongside noticeable scan artifacts and geometry defects.
- major: overall structure: Modeled as a four-wheeled carriage rather than a two-wheeled Hansom cab with a rear driver perch
- major: roof: Unintended vertical rod artifact protruding from the driver's side
- major: undercarriage and wheels: Melted, noisy geometry with heavy scanning artifacts
- minor: surfaces: Lacks clean hard-surface definition and distinct PBR materials

**OpenAI** (gpt-4.1): fix first, 4/10. This model does not represent a Victorian hansom cab: it has four wheels and a coach-like body, while a hansom cab should have two wheels and a distinctive sloped, open-fronted design. The textures also need improvement for realism. Please revise the model to accurately reflect the historical hansom cab form and materials.
- major: Wheels and axles: The model has four wheels, but a hansom cab should have only two large wheels at the rear.
- major: Driver's seat: The driver's seat is positioned at the rear, which is correct, but the structure and access do not match the raised, open design of a hansom cab.
- major: Cab body: The cab is boxy and enclosed on all sides, lacking the characteristic sloped front and folding doors of a hansom cab.
- major: Front section: There are shafts for a horse, but the front of the cab is not open or sloped as it should be for a hansom cab.
- minor: Materials/textures: Textures are muddy and lack the crispness and detail expected for realistic wood, brass, and leather; surface appears noisy and flat in places.

### Medical Exam Table (`job-20261130T194600Z-fa5940`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall form is right: an adjustable backrest, two padded seat sections, drawer fronts and a foot step all read correctly. However, the paper roll holder is missing or broken, the cabinet base is grey instead of white, and speckle noise covers every surface. These should be fixed before the model goes into the library.
- major: Head end, paper roll holder: No paper roll holder or roll is visible. The only head-end hardware is a lumpy, noisy white hook-like bracket on one side of the backrest (left in three-quarter and front views, right in rear view), and it does not read as a paper dispenser.
- major: Whole model surface (cushions, backrest, cabinet fronts): Scattered dark, white and brown specks cover the upholstery and cabinet faces, most visible in the front and rear views. This looks like texture noise, not clean vinyl or painted surfaces.
- major: Cabinet base: The base is the same mid grey as the upholstery instead of white, so the requested contrast between grey vinyl and a white cabinet is missing.
- minor: Back of backrest (rear view): A flat brown rectangular panel inside a thin white frame fills most of the backrest rear. It looks like an unfinished or mis-assigned material, not a clinic finish.
- minor: Head-end bracket and hinge struts: The white bracket and the thin support struts under the backrest have blobby, uneven geometry with dark smudges, as seen in the side and three-quarter views.
- minor: Pull-out step (foot end): The step is a small box at floor level with a rough top edge and dark speckled seam. It looks crude next to the rest of the cabinet.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model resembles a 3D scan with indistinct, melted detailing on hard-surface elements and lacks finished materials.
- major: side attachment: Distorted and melted geometry on the accessory bracket.
- major: cabinet base and drawers: Soft, fused edges with indistinct drawer seams and handles.
- minor: backrest rear: Unfinished rectangular brown inset and uneven frame.
- major: materials: Lacks photorealistic textures, appearing largely untextured and clay-like.

**OpenAI** (gpt-4.1): fix first, 6/10. The model has the correct overall shape and features for a medical exam table, but the surfaces are rough and speckled, which is not suitable for a clinical environment. Drawer and handle details are too soft, and the materials do not achieve the required photorealistic look. Please refine the geometry for sharper details and improve the material definition and cleanliness for a more realistic, clinic-appropriate appearance.
- major: all surfaces: Surface is uniformly rough and speckled, lacking the smooth, clean look of vinyl upholstery and painted metal typical in a clinic setting. The speckling appears as noise or dirt, which is inappropriate for a medical asset.
- major: drawers and handles: Drawer handles and outlines are overly soft and lack definition, making them look melted or imprecise rather than crisp and functional.
- minor: paper roll holder: Paper roll holder is present but appears lumpy and not well integrated, with unclear attachment and rough geometry.
- minor: step: Pull-out step is blocky and lacks detail, with no visible separation or mechanism for movement.
- major: materials: Materials do not read as photorealistic; both the upholstery and cabinet base are flat and lack appropriate gloss, reflectivity, or texture mapping.
