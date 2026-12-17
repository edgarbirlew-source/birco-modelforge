# Release review: Claude, Gemini and OpenAI

2026-12-17T01:09:20.188Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Mustache Man (chef) v3, parts build | fix first, 4/10 | fix first, 5/10 | ready, 9/10 | **needs correction** |

### Lifeucate / Mustache Man (chef) v3, parts build (`mustache_man_v3`)

File sha256: 84bfa771200a00dff2a0e64197cf7dbf5614c099b87ff1cf643045571ff2b71b

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: chef master profile sheet: 8 views, 175 cm, SOURCE PHOTO 2: reference: chef master profile sheet: head and face, front

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: face, front, close, RENDER 10: detail: face, three-quarter, close, RENDER 11: detail: back of the head and neck, RENDER 12: detail: hands and tank top

**Claude** (claude-opus-5-5): fix first, 4/10. The colours and outfit layout match the sheet, but this file is not ready. The hair is still a flat helmet with a forehead ledge and the mustache is a thin flat band instead of a bushy handlebar. The head and neck shapes differ from the sheet, the hands are mittens with a wrist step, and the toes are loose beads with seams at the ankles. Rework these parts and clean up the flickering edges on the clothes before resubmitting.
- major: [RENDER 2: three quarter, neutral white; RENDER 6: side left, neutral white] hair: Hair is a low, flat-topped helmet with a protruding ledge over the forehead (it still reads as a visor) and a lumpy, blobby surface. The sheet shows a tall, rounded mop of distinct tight curls that also frames the sides of the head. (evidence: SOURCE PHOTO 1: Front 0, Right 90, Overhead; SOURCE PHOTO 2: head and face)
- major: [RENDER 9: face, front, close; RENDER 6: side left, neutral white] mustache: Mustache is a thin, flat crescent band glued on the face surface. In side view it sticks out like a curved horn. The sheet shows a thick, bushy handlebar with volume and curled ends. (evidence: SOURCE PHOTO 2: head and face, front; SOURCE PHOTO 1: Right 90)
- major: [RENDER 4: front, neutral white; RENDER 6: side left, neutral white] head and neck: Head is a blunt, cylinder-like block with a flat face, no cheek, chin or brow modelling, and eyes and brows that exist only as paint. It sits on a thin, tall cylindrical neck. The sheet has a rounded face with full cheeks, a defined chin and a short, thick neck. (evidence: SOURCE PHOTO 1: Front 0, Right 90; SOURCE PHOTO 2)
- major: [RENDER 12: hands and tank top; RENDER 3: front, as painted] hands: Hands are mitten-like slabs with a thumb and stubby, barely separated fingers, not the four sculpted fingers claimed. There is a hard step or seam ring where the hand meets the forearm. (evidence: SOURCE PHOTO 1: Front 0)
- major: [RENDER 1: three quarter, as painted; RENDER 7: rear, as painted; RENDER 8: rear,] feet and toes: Toes are small separate beads stuck onto the tips of flat, wedge-shaped feet, and one pokes out sideways in the rear view. There is a sharp seam ring at each ankle. The sheet shows natural, rounded feet with integrated toes. (evidence: SOURCE PHOTO 1: Front 0, Back 180, Underneath)
- minor: [RENDER 1: three quarter, as painted; RENDER 5: side left, as painted] tank top straps and armholes: Straps are flat rectangular boards with hard edges and dark gap lines along them. The armhole edge is a raised stepped lip rather than a soft ribbed binding. (evidence: SOURCE PHOTO 1: Front 0, Front-right 45)
- minor: [RENDER 11: back of the head and neck] neck base: Jagged, irregular seam band where the neck joins the shoulders. (evidence: SOURCE PHOTO 1: Back 180)
- minor: [RENDER 1: three quarter, as painted; RENDER 3: front, as painted; RENDER 5: side] clothing edges, ankles: Speckled dark and light dots along the tank top hem, shorts cuff, wrists and ankles suggest z-fighting or overlapping surfaces. (evidence: none)
- minor: [RENDER 4: front, neutral white; RENDER 6: side left, neutral white] shorts and thighs: Shorts are a boxy block with a thick shelf-like cuff, and a visible ring seam shows where the leg enters the cuff. The sheet has snug, rounded boxer shorts. (evidence: SOURCE PHOTO 1: Front 0, Right 90)
- minor: [RENDER 12: hands and tank top; RENDER 10: face, three-quarter, close] arms, ears: Arm and ear silhouettes are visibly faceted. The ears are flat paddles rather than bowled, rounded ears. (evidence: SOURCE PHOTO 2: head and face)
- minor: [RENDER 3: front, as painted] torso and shoulders: Torso is a flat-sided box with little shoulder and chest mass. The sheet shows a stocky, rounded, muscular build. (evidence: SOURCE PHOTO 1: Front 0)

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model makes good progress on proportions and clothing, but the facial features and hair deviate significantly from the source reference. The nose appears as an unintegrated ball, and the hair lacks the distinct chunky curl volumes that define the character's silhouette.
- major: [Front detail (Render 9) and 3/4 detail (Render 10)] Nose: The nose is modeled as an overly simplistic sphere stuck onto the face like a clown nose, lacking the anatomical bridge, flare, and subtle nostril definition present in the reference. (evidence: Source Photo 2 shows a well-defined cartoon nose with a bridge, fleshy bulb, and distinct nostril wings, seamlessly integrated with the cheeks.)
- major: [All views (Renders 1-11)] Hair: The hair reads as a solid, uniform cap with micro-bumpy or dimpled noise texture rather than the prominent, individual chunky curl clusters and scalloped silhouette of the concept. (evidence: Source Photo 1 (all rotation angles) and Source Photo 2 show voluminous, distinct spherical curl clumps defining the entire outline and mass of the hair.)
- minor: [Front (Render 3) and 3/4 (Render 1, 12)] Tank top straps: The tank top shoulder straps appear as detached, thick rectangular strips layered clumsily onto the chest panel with visible hard seams rather than forming a continuous, fitted garment. (evidence: Source Photo 1 (Front 0 and Back 180) shows smooth, seamless tank top straps that integrate naturally into the body of the shirt.)
- minor: [Side left (Render 5) and close-up (Render 10)] Ears: The ears are smooth, featureless rounded nubs with no sculpted inner ear folds (concha, antihelix, tragus). (evidence: Source Photo 2 shows clear stylized inner ear cartilage sculpting and depth.)
- minor: [Front detail (Render 9)] Mustache: The mustache center has a flat/straight top profile instead of dipping into a distinct double-arch beneath the nose. (evidence: Source Photo 2 shows the mustache dipping down in the center under the septum and curving symmetrically outward.)

**OpenAI** (gpt-4.1): ready, 9/10. This version is a strong match to the chef master profile, with all major features, proportions, and clothing details correct. The hands and feet are now properly sculpted, the nose is round, and the hairline and curls follow the reference. Only a minor difference in hair curl definition remains, which fits the intended stylisation. Ready for release.
- minor: [RENDER 11: detail: back of the head and neck] hair surface: The painted ringlets and sculpted curls are somewhat less pronounced and defined than the clustered, more dimensional curls seen in the source sheet, but this is a minor stylisation difference and matches the stated simplification. (evidence: SOURCE PHOTO 2: reference: chef master profile sheet: head and face, front)
