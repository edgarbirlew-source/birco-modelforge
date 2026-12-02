# Release review: Claude, Gemini and OpenAI

2026-12-02T20:56:11.449Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Supercar (Huracán STO look) candidate c4 | fix first, 5/10 | fix first, 4/10 | ready, 9/10 | fix first (1 of 3 ready) |

### Supercar (Huracán STO look) candidate c4 (`exo_sto_c4`)

Pictures: extra 1_f34.jpg, extra 2_r34.jpg, extra 3_side.jpg, extra 4_front.jpg, extra 5_rlow.jpg, extra 6_top34.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The model is clean and carries most of the requested elements: tail band with arrow lamps, hex rear grille with twin exhausts, diffuser, hood vents, louvres and the wing on swan-neck posts. However, it does not yet read as a Huracán STO. The wing shows a wrong purple/white material from below, the roof snorkel is a crude box, the wheels are not the ten Y-spoke design, and the slab-sided low-glass body proportions look like a different car. Fix the wing material, rebuild the snorkel and fin as one sculpted piece, swap in proper Y-spoke wheels and reshape the side and cabin proportions before release.
- major: Rear wing (low rear view): The wing element shows a streaked purple-and-white material on its surface instead of the black carbon it has in every other view. It looks like a wrong or stretched material assignment.
- major: Roof scoop / fin: The snorkel is a flat rectangular purple box sitting on top of the roof (clear in the front view), not a moulded scoop. Behind it the fin is a low, broad slab rather than a tall thin fin flowing over the engine cover. This is a key STO identifier and it is wrong.
- major: Wheels: The rims read as a dense multi-spoke or mesh design with around 20 thin spokes, not ten Y-spokes. The yellow calipers are only faintly visible behind them.
- major: Overall body proportions / side: The flanks are flat and slab-like, and the glasshouse is long and low with a near-flat windscreen. This gives a Countach or kit-car look. It lacks the STO's sculpted shoulder line, the cab-forward rake and the one-piece cofango front bulk.
- minor: Side intake ahead of rear wheel: It reads mostly as a flat black triangular decal-like panel from the side and front 3/4 views. Little depth or the soft-edged deep scoop is visible. A seam or gap opens where the door meets the intake in the low rear view.
- minor: Head lamps: The lamps are large dark trapezoid patches at the nose corners rather than slim slanted units. The Y light lines look painted flat on, with no visible clear-lens depth.
- minor: Hood: The raised V/Y-shaped twin ribs down the centre of the hood are not STO-like and look odd. The hood surface also shows wavy reflections left of centre in the front 3/4 view.
- minor: Engine cover / rear deck: Reflections around the fin base and the haunches are lumpy and uneven, suggesting uneven surface flow.
- minor: Side skirt: The black sill strip looks like a separate thin rail stuck to the body bottom rather than a blended carbon skirt.
- minor: Rear corner fins: The black side panels at the rear corners flare outward like loose flaps and do not blend into the bumper.

**Gemini** (gemini-3.8-flash): fix first, 4/10. While the overall silhouette and recognizable STO features (roof scoop, fin, rear wing, hood ducts) are present, the execution suffers from unfinished planar headlights, harsh cutout side intakes, blocky roof aero elements, and widespread surface shading defects that need refinement before game integration.
- major: Headlights: Headlights appear as flat, angular polygon surfaces with basic 2D-textured Y graphic decals rather than fully modeled internal lamp housings with clear lenses.
- major: Roof scoop and shark fin: The roof scoop is blocky and geometric, and the integrated dorsal shark fin has uneven, faceted thickness and terminates abruptly over the engine cover.
- major: Side air intakes: The lower triangular side intakes forward of the rear wheels resemble raw boolean cutouts with razor-sharp, unfilleted edges and flat matte black backing.
- major: Front bumper and hood surfacing: Visible shading pinching, uneven bevels, and wavy topology around the nose crease, lower intake blades, and hood extraction vents.
- minor: Rear wing and diffuser: The rear wing endplates and diffuser vertical strakes are modeled as flat planar sheets lacking realistic cross-sectional thickness and aerodynamic contouring.
- minor: Tail lights and rear fascia: Rear light signatures are simple floating emissive line strips placed on a flat black recessed board rather than integrated 3D light assemblies.
- minor: Side mirrors and glazing: Glass is completely opaque black with no interior or modeled trim depth, and side mirror caps are overly bulbous and simplistic.

**OpenAI** (gpt-4.1): ready, 9/10. This is a strong, game-ready model that captures the Huracán STO's aggressive stance and signature details. The wedge nose, Y-signature headlamps, louvred vents, roof scoop and fin, side intakes, swan-neck wing, and rear diffuser are all present and well-shaped. Surfaces are smooth and clean, with no visible floating, intersecting, or missing parts. The wheels, calipers, and lighting details are faithful to the real car. Excellent work—this is ready for release.

