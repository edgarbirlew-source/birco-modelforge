# Release review: Claude, Gemini and OpenAI

2026-12-01T02:39:51.705Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Amphibious Racer | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Hover Racer | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Bubble Hover Car | fix first, 4/10 | fix first, 5/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Amphibious Terrain Rover | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | fix first (1 of 3 ready) (technical gate failed; visual review still ran) |
| Raiding Buggy | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Endurance Racing Coupe | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Triangle Antigravity Craft | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |

### Amphibious Racer (`job-20261201T015510Z-304b10`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall silhouette and component list match the amphibious racer brief well. However, the surfaces look like a soft scan or generated mesh: the glass is opaque, the paint on the bow is blotchy, and the prop guard and suspension are lumpy with no real chrome. Clean up the materials and sharpen the mechanical parts before this goes into the library.
- major: Windshield and side glass: Glass renders as flat opaque grey panels with soft, smeared black frames rather than see-through tinted glass; the interior is barely visible.
- major: Bow deck paint: The yellow on the bow deck is blotchy and camouflage-like with uneven patches bleeding into the white, not a clean gloss two-tone scheme.
- major: Stern propeller guard and undercarriage suspension arms: The prop, guard ring and suspension arms are lumpy, noisy and melted-looking, with no crisp chrome trim, and the parts blur together.
- minor: Windshield base and wiper area: Yellow and grey smeared blobs sit where wipers or trim should be, reading as texture bleed rather than defined parts.
- minor: Tires: Tread is soft and indistinct, with speckled white noise on the sidewalls in the three-quarter view, so they don't read as crisp rubber.
- minor: Rear cab hump below back window: A dark, ill-defined lump sits under the rear window with no clear form or purpose.
- minor: Roof and deck fittings: Roof bumps, vents and lights are soft, rounded blobs without crisp edges or a clear separation between materials.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model has the intended silhouette but suffers from photogrammetry-like mesh warping, opaque windows, and smeared textures rather than clean production-ready surfaces.
- major: windows: Opaque painted grey textures instead of transparent or tinted glass
- major: textures / paint: Asymmetrical, blurry paint patterns on hood and baked lighting artifacts
- major: wheels and suspension: Blobby, distorted geometry on rims and undercarriage struts
- minor: propeller / rear guard: Wobbly, low-definition cage and melted propeller blades
- major: materials: Lack of distinct PBR materials for chrome, rubber, and glass

**OpenAI** (gpt-4.1): fix first, 6/10. The concept is clear and fun, but the model needs significant improvements in paint finish, glass realism, and material separation to meet the quality bar for a racing game asset. Focus on achieving a glossy, clean paint job, real glass, and distinct chrome and rubber materials. Address the surface smoothness for a more professional look.
- major: paint on hull and cab: Paint is blotchy and uneven, especially on the bow and sides, with visible brush-like artifacts and color bleeding. Lacks the crisp, glossy finish expected for a racing vehicle.
- major: glass (windows and windshield): Glass is opaque and lacks any real transparency or reflectivity, making it look more like dark plastic than glass.
- minor: chrome trim and propeller guard: Chrome parts appear dull and gray, lacking the reflective quality of real chrome.
- minor: tires: Tires look flat-shaded and lack convincing rubber texture or specularity.
- major: material separation: Material boundaries are not crisp; paint, glass, chrome, and rubber blend into each other in places, especially around the windows and trim.
- minor: overall surface quality: Surfaces are lumpy and faceted in some areas, particularly on the hull and cab roof, detracting from the intended sleek look.

### Hover Racer (`job-20261201T015510Z-32be8e`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall silhouette, colour scheme and layout of skirt plus twin rear fans match the hover racer brief well. However, the canopy is not see-through, there is no visible two-seat cockpit, the underglow is barely present, and the fan blades are noisy and ragged. Fix the glass, add the interior and lights, and clean up the fans and paint before adding this to the library.
- major: canopy glass (front and side windows): The glass renders as a near-opaque dark grey surface. Only faint smudges of interior show in the front view, so it does not read as see-through tinted glass.
- major: cockpit interior: No two-seat cockpit is visible through the canopy in any view. There are no seats or controls.
- minor: canopy frame: The windows are dark patches cut into the white body shell with no distinct frame. There are two small dot artifacts on the sill below the windscreen.
- major: rear ducted fans (blades and hubs): The fan blades are ragged and noisy, with jagged dark and cyan flecks at the edges. Stray cyan speckles spill outside the duct beside the left fan pod in the three-quarter view, and the hubs are lumpy.
- major: underglow lights under skirt: Only faint, smeared cyan streaks show along the bottom of the skirt in the front and side views. Nothing reads as distinct light fixtures or emissive glow.
- minor: hull paint surface: The white paint looks blotchy and matte with brushy texture noise rather than gloss. The cyan stripes have soft, smeared edges, especially along the side and nose.
- minor: skirt underside: The lower skirt is a lumpy, wavy dark mass with no clear form, visible in the front and rear views.
- minor: rear fan pod intakes on hull sides: The pod scoops by the fans have warped, uneven openings with a small grey blob artifact on the left pod.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset captures the basic concept and color scheme, but has opaque glass missing the interior cockpit and noticeable mesh artifacts around the thrusters.
- major: canopy: Opaque black material with no interior visibility
- major: ducted fans: Mesh distortion and noisy artifacts along inner housings
- minor: underside skirt: Lumpy and irregular geometry along the base

**OpenAI** (gpt-4.1): fix first, 6/10. The model has a strong overall shape and matches the hover racer brief, but there are visible issues with the fan housing seams, unclear underglow lighting, and some material transitions. Fix the fan housing geometry, clarify the underglow lights, and improve the separation between paint, glass, and rubber for a more polished result.
- major: Rear left fan housing: Visible geometry seam or shading artifact where the fan housing meets the hull, especially on the left side. This breaks the smoothness and realism of the design.
- minor: Paint/glass boundary: The transition between the canopy glass and the painted hull is uneven and lacks a clear, crisp frame, making the separation look imprecise.
- major: Underglow lights: Underglow lights are barely visible or not clearly defined under the skirt, which is a key design requirement.
- minor: Rubber skirt (front and sides): Surface appears lumpy and inconsistent, especially at the front and lower sides, detracting from the intended smooth, inflated look of a hover skirt.
- minor: Material separation: Some materials (paint, rubber, glass) blend into each other without clear separation, especially at the skirt and canopy edges.

### Bubble Hover Car (`job-20261201T015511Z-d76195`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall retro hover-car silhouette and aqua and white paint are appealing, but the canopy isn't see-through, the waist belt isn't chrome and the hover pads don't glow. The nose canards are missing; fins appear only at the rear. Fix the materials, add the nose canards, and clean up the texture noise and the dark blob behind the canopy before this goes into the library.
- major: Bubble canopy: The glass reads as cloudy grey and mostly opaque. The interior is barely visible in the front view and hidden in the side and rear views, so it is not the large clear bubble the brief asks for.
- minor: Bubble canopy surface: Scattered white and teal speckle noise is baked across the dome in the front, rear and three-quarter views.
- major: Hover pads underneath: The pads are plain aqua paint with no emissive glow, so there is no visible lights material.
- major: Nose fins: There are no canard fins at the nose, only small slit-like vents. The two prominent fins sit at the rear sides instead.
- major: Waist belt: The belt is a smeared black-and-white stripe with blotchy, noisy edges rather than reflective chrome, most visibly in the front and rear views.
- minor: Area behind canopy (rear deck): A dark maroon-black lumpy mass sticks out behind the dome in the three-quarter and side views. It reads as an unshaped smudge rather than a defined part such as a headrest or engine.
- minor: Hull shape: From the front and rear the hull looks like a round saucer. The teardrop taper is weak, visible only slightly in the side view.
- minor: Canopy-to-hull seam: The dark band where the dome meets the hull has rough, smudgy texture edges.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model captures the general retro-futuristic silhouette, but the canopy material lacks proper transparency and the underside geometry requires cleanup.
- major: bubble canopy: Canopy is milky and opaque rather than clearly transparent, displaying surface noise.
- minor: hover pads: Underside pads have visible bridging artifacts and lack clear emissive glow.
- minor: cockpit interior: Interior features an unresolved black silhouette mass visible through the dome.

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the intended shape and style, but several material and surface issues need attention. The glass canopy is blotchy and not convincingly transparent, the chrome lacks reflectivity, and the hover pads do not appear to glow. Smoothing out the paint and hull surfaces and improving material definition will greatly improve the asset for game use.
- major: bubble canopy: Surface is visibly blotchy and uneven, with dark speckles and inconsistent transparency, which breaks the clean glass look.
- major: chrome belt: Chrome material appears flat and lacks reflective quality, reading more as a black stripe than chrome.
- minor: paint material: Paint is somewhat dull and lacks the glossy, smooth finish expected for a car body.
- major: hover pads: Glow effect is weak or absent, making the pads look solid rather than illuminated or hovering.
- minor: general surfaces: Some surfaces, especially around the fins and tail, appear lumpy or uneven rather than smooth and streamlined.

### Amphibious Terrain Rover (`job-20261201T015516Z-f180bb`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 6/10. The rover reads well as an original boxy all-terrain vehicle with all the requested parts and no branding. However, every window is opaque grey instead of see-through glass, which the brief requires. Fix the glass material, then clean up the speckle noise on the paint and give the rear lights a distinct tail-light colour.
- major: All windows (windshield, side windows, rear door window): The glass renders as flat opaque grey panels. No interior or background shows through, so the brief's see-through glass requirement is not met.
- minor: Olive paint, mainly the rear panel and bumper: Black speckle and dot noise is scattered across the paint and bumper. It reads as a texture artifact rather than deliberate dirt.
- minor: Rear lights: The rear lamps are white-grey round lights with a small grey block. There is no red tail-light colour, so the lights material reads the same as the front headlights.
- minor: Body edges and dark outlines: Slightly lumpy, painted-on dark edge lines around the windows and panels make the surfaces look soft and uneven in close views.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model fits the boxy cartoon brief, but lacks transparent window materials and has asymmetrical mirror placement.
- major: windows: Opaque gray material used instead of specified see-through glass.
- minor: side mirrors: Mirror is present only on the left side, missing on the right.

**OpenAI** (gpt-4.1): ready, 9/10. The model matches the brief well: it has a rectangular hull, oversized tires, a snorkel, roof rack with jerry cans, and a heavy bumper. Materials are visually distinct for paint, glass, rubber, metal, and lights. Proportions and alignment are consistent and stylized in a way that fits a game like Cross Country Chaos. No visible defects, floating parts, or missing elements. Good job!


### Raiding Buggy (`job-20261201T015518Z-ca701d`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall buggy silhouette, roll cage and fan layout are on brief, and the khaki/orange scheme works. However, the tires have no lugs, there is no cockpit glass or visible lighting, and the fans and rear prop are covered in noisy, scan-like texture artifacts. These need fixing before it goes into the library.
- major: Tires (all four): Tires are smooth, rounded rubber with no visible lug or tread pattern, so they do not match the requested large lugged off-road tires.
- major: Cockpit / roll cage: There is no see-through glass anywhere. The cockpit is fully open between the cage tubes, so the requested glass and its separate material are absent.
- major: Side lift fans (both pods): The fan faces are a speckled, smeared black-and-white texture with no clean blade geometry. The cross-shaped blades look painted on and noisy rather than modelled.
- major: Rear ducted prop: The rear duct face is a blotchy white and teal speckle pattern with an uneven yellow rim. The duct housing is a lumpy brown sphere rather than a clean ring shroud, and it does not match the khaki/orange paint scheme.
- minor: Wheel hubs: The hubs are dark teal discs with noisy, text-like speckle artifacts instead of clean rim detail.
- minor: Underside / rear suspension (rear view): The undercarriage tubes are lumpy, melted-looking shapes scattered with white and orange speckle noise.
- minor: Body paint / orange stripes: The hull surface is slightly lumpy, and the orange accent stripes have soft, smeared edges with stray orange flecks on the hood and sides.
- major: Lights: No clearly defined headlights or tail lights are visible, only faint pale smudges on the front nose, so the requested separate light material is not evident.
- minor: Sealed hull: The hull is open-topped with a deep, exposed cockpit, which weakens the 'sealed hull for floating' read.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset captures the overall vehicle concept and color scheme but suffers from noisy fan details, missing glass, and poorly defined hard-surface geometry.
- major: side fans and rear ducted prop: noisy, distorted textures and degraded geometry inside duct openings
- minor: cockpit: lacks transparent glass material as specified
- minor: tires: smooth, lumpy surfaces lacking distinct off-road tread lugs
- major: chassis and bodywork: soft, uneven surface modeling with photogrammetry-like deformation

**OpenAI** (gpt-4.1): fix first, 5/10. The overall shape and concept are recognizable, but there are several major issues: the fans and propeller lack detail and realism, the glass is missing, the tires do not have the required off-road tread, and there are no visible lights. The paint and material separation need improvement. Address these issues before resubmitting.
- major: side lift fans (all): Fan blades are extremely low detail, with visible texture stretching and artifacting, and do not read as functional fans. The fan housings also appear lumpy and uneven.
- major: rear propeller: Rear ducted prop is very basic and lacks detail, with a blocky, toy-like appearance. The orange end caps look untextured and flat.
- major: glass: No visible glass material; windows are completely open, not matching the requirement for see-through glass.
- minor: paint surfaces: Painted surfaces are blotchy and uneven, with visible texture artifacts and inconsistent color application.
- major: tires: Tire treads are not visible; sidewalls are smooth and lack the specified 'large lugged' off-road detail.
- major: lights: No visible lights or light materials present on the model.

### Endurance Racing Coupe (`job-20261201T015521Z-752f64`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The silhouette suits a 60s endurance coupe, and the five-spoke wheels read well. However, the see-through side window, noisy speckled textures, and missing engine slats need fixing first. The tail also lacks the full-width lamp bar and black mesh panel from the brief, so the asset is not ready for the library.
- major: side windows: In the left side view the side window shows the background straight through the car. Glass or interior appears to be missing, leaving a see-through hole.
- major: tail lamps / tail panel: The tail has two separate pink rectangular lamps instead of a slim full-width tail-lamp bar. The panel between them is plain grey, not black mesh.
- major: engine bay behind doors: There are no visible engine slats. The rear deck shows only a flat dark grey rectangle.
- major: surface textures (windshield, rear panel, side window, wheel arches): Black and white speckle noise is scattered across the glass and body panels. Jagged dark fringes run along the wheel arch edges and lower sides.
- minor: exhausts: The rear exhausts are lumpy dark blobs rather than clean round pipes.
- minor: windshield base / wipers: The wiper and cowl geometry at the base of the windshield is crumpled and messy.
- minor: headlights and mirrors: The headlight covers and A-pillar mirrors are soft, blobby shapes with smeared edges.
- minor: shut lines / overall finish: The door and panel shut lines are blurry, not crisp. The whole body is one flat grey with baked smudging.
- minor: front intake: There are two extra oval openings beside the single shallow oval intake, so the front reads as busier than briefed.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset exhibits prominent scan-like surface noise, fused details, and irregular panel definition requiring extensive cleanup.
- major: headlights: Blobby geometry lacking clear covers and distinct lamp assemblies
- major: windshield: Distorted surface with wipers fused into the glass
- major: body panels: Lumpy topology with soft, melted shut lines throughout
- major: rear fascia: Smudged taillight textures and poorly defined exhaust cutouts

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the general proportions and silhouette of a 1960s endurance coupe, but several key features are missing or underdeveloped. The headlights, tail-lamp bar, and shut lines need significant improvement for game use. Surfaces should be smoothed and details like windows, wheels, and exhausts refined for a more polished, believable asset.
- major: Headlights (front view): Headlights appear as rough, unfinished depressions with no visible clear lens or internal detail, not matching the covered headlight description.
- major: Shut lines and panel gaps: Shut lines are inconsistent and lack sharpness, especially around the doors and front trunk area, making the model look less realistic.
- major: Windows and glass: Window textures are noisy and unclear, especially on the side windows, which show visible speckling and lack transparency or reflectivity.
- major: Tail-lamp bar (rear view): The tail-lamp bar is not a continuous slim bar as described, but two separated rectangles with indistinct coloring and no clear lighting detail.
- major: Surface quality: Body surfaces are lumpy and uneven in several areas, particularly around the headlights, rear fenders, and tail, detracting from the intended smooth, aerodynamic look.
- minor: Wheels: Wheels are generally correct in style but lack detail and material definition to convincingly read as magnesium-look five-spokes.
- minor: Exhausts (rear view): Exhausts are present but lack definition and appear as dark, indistinct holes rather than modeled pipes.
- minor: Mesh tail panel (rear view): Black mesh tail panel is not clearly visible or defined; it reads as a flat, dark area.

### Triangle Antigravity Craft (`job-20261201T015620Z-b0a42d`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The matte black triangular body is there and has no markings, but the key features don't read correctly. The underside is a big grey pedestal instead of a glowing ring, the glass is opaque, and the corner lamps don't glow. The hull edges are thick tubes with visible banding rather than clean bevels. Rework the underside ring, glass transparency, emissive lamps and hull bevel before adding this to the library.
- major: underside centre: Instead of a glowing ring there is a large solid grey cylinder with a stepped disc and white stripes. It reads as a turntable or pedestal, shows no visible emissive glow, and makes the craft look grounded rather than hovering.
- major: cockpit glass: The canopy panels render as flat opaque grey tiles with nothing visible through them. They do not read as tinted see-through glass.
- major: corner lamps: The corners have plain grey recessed discs (both ends in the front view, right end in the side view) with no glow or distinct light material. Lamps are not visible as lights, and the third corner lamp is not clearly shown.
- major: hull edges: The hull edges are fat cylindrical tubes, not a bevelled triangular hull. Proportions are bulbous and the triangle reads more like a boomerang or rounded wedge.
- minor: hull edge tubes (side and rear views, three-quarter left edge): Visible banding and segment rings run along the rounded edge tubes. These read as faceting or shading seams on a surface that should be smooth matte.
- minor: cockpit: The canopy is a tall, bulky raised block with thick black frames, not a slightly raised cockpit strip.
- minor: cockpit base / hull top (front and rear views): There is a rough, jagged edge where the canopy base meets the hull, and some speckled shading on the canopy sides.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset exhibits stepped surface artifacts along the hull, non-transparent canopy glass, and an excessively bulky underside drive unit.
- major: hull sides: visible stepping artifacts across the rounded bevel geometry
- minor: cockpit windows: opaque flat grey shader instead of tinted see-through glass
- minor: corner lights: ragged geometric borders around circular recesses
- major: underside ring: protrudes heavily like a display pedestal rather than an integrated thruster

**OpenAI** (gpt-4.1): fix first, 6/10. The overall shape and cockpit placement are correct, but the model is missing the glowing ring and lamps, which are essential for the brief. The cockpit glass also needs to be more visibly transparent or tinted. Please add the missing light elements and improve material separation for a more convincing result.
- major: Hull corners (lamps): No visible lamps or light elements at the three corners; ends are just flat or capped, not reading as lamps.
- major: Underside (glowing ring): No glowing ring is visible in the center of the underside; the base is just a flat or beveled disc with no illumination or emissive effect.
- minor: Cockpit glass: Glass is not clearly see-through or tinted; it appears opaque and lacks any transparency or interior detail.
- minor: Materials: No clear separation of materials for hull, glass, and lights; all surfaces look similarly matte and undifferentiated except for slight shading.
