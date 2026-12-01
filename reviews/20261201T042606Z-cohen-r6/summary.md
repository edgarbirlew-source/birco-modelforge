# Release review: Claude, Gemini and OpenAI

2026-12-01T04:26:25.747Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen (fixed: hands, eyes, chin) · layers, all moves, voice | fix first, 5/10 | fix first, 3/10 | fix first, 6/10 | fix first (0 of 3 ready) |

### Cohen (fixed: hands, eyes, chin) · layers, all moves, voice (`cohen_talk_v1`)

Pictures: cohen_talk_v1.jpg, extra 1_hair_front.jpg, extra 2_hair_back.jpg, extra 3_glasses.jpg, extra 4_hoodie.jpg, extra 5_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The face, glasses, cap and overall proportions look good, and the glasses fit his face and ears convincingly. However, the back of the hoodie collar still looks torn, the hoodie lining shows black instead of the paint colour, and the bald and buzz-cut scalp has a visible seam where the photo face meets the scalp. Fix those three before release, then clean up the shorts hem and the hoodie blotches.
- major: Hoodie back of collar / hood base: In every back view the area behind the neck and across the upper shoulders is jagged and torn-looking, with dark grey and orange-brown shredded patches. The collar does not read as closed or clean.
- major: Hoodie inner lining at hem (Cheer, from below): With the hoodie painted red, the underside of the hem shows as a solid black band rather than the hoodie's red. That contradicts the stated lining fix.
- major: Bald and buzz-cut scalp: The photo face texture ends in a visible lighter patch across the forehead and temples, with a hard seam against the flat brown scalp colour. The buzz-cut hairline is blotchy, so the bald base does not look clean.
- minor: Shorts hem: The shorts hem is ragged and torn-edged, with white speckles, in the Cheer-from-below and legs views.
- minor: Hoodie fabric (grey and red): The surface is blotchy, with darker smudges on the back and shoulders and white specks near the hem and cuffs. It reads as patchy scan texture rather than even fabric.
- minor: Beanie: A thick black rim shows along the lower edge in the front view. It looks like a dark inner surface showing at the forehead line rather than knit cuff.
- minor: Own hair layer (side view): The back of the hair shell has a hard, notched silhouette edge. The ear area also shows a slight hair-to-skin seam.
- minor: Sneakers: The shoes are plain flat grey with little detail and slightly faceted soles. They look unfinished next to the photo-real body.

**Gemini** (gemini-3.8-flash): fix first, 3/10. This asset still displays severe photogrammetry artifacts, including torn polygon boundaries at the collar, hollow clipping voids when animated, unnatural smudged textures on the customizable scalp, and blobby footwear. It requires substantial retopology and mesh cleanup before it is game-ready.
- major: Neck and collar base: Jagged, torn mesh edges and floating geometry are visible around the base of the neck where it connects into the hoodie collar, especially prominent from the rear view.
- major: Waistline and shorts in Cheer pose: Severe mesh clipping and gaping voids open up under the rear hem of the hoodie, revealing hollow internal space and torn polygon edges.
- major: Bald and buzz cut head variations: The cranium uses a flat, airbrushed brown texture with a harsh, smudged seam across the forehead that clashes heavily with the photographic face scan.
- minor: Hoodie mesh and textures: Heavily distorted scan artifacts create lumpy, melted surfaces across the hood and shoulders, with blotchy artifacts when recoloured red.
- minor: Footwear and socks: The shoes and socks are shapeless, lumpy blobs lacking distinct geometry for soles, tongues, eyelets, or fabric turnover.
- minor: Glasses and sunglasses: The temple arms clip directly into the hair volume and fail to seat properly over the ears.

**OpenAI** (gpt-4.1): fix first, 6/10. The model is close to release quality, with good realism and well-designed swappable parts. However, the hoodie still has visible holes and rough geometry at the neck and collar, and the shorts hem is jagged and unfinished. These major issues must be fixed before release. Minor tweaks to the fit of hats and glasses would further improve realism.
- major: hoodie (neck and back): Visible jagged, torn, or unfinished geometry at the back of the neck and collar, especially apparent in the rear views. The hoodie lining and collar area show rough, irregular edges and some holes or gaps remain.
- major: shorts (hem): The hem of the shorts appears uneven and jagged, with some geometry poking through or not fully closed, especially visible from below in the Cheer pose.
- minor: legs (skin texture): Leg skin still shows some patchy or muddy areas, lacking uniform smoothness and realism, especially on the lower legs.
- minor: hair/hats (fit): The hats and hair generally fit well, but the beanie and cap show slight floating above the scalp at the back, not fully conforming to the head shape.
- minor: glasses (fit): Glasses arms float slightly above the ears/hair, not perfectly following the head contour.
