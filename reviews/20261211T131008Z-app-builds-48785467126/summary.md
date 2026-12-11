# Release review: Claude, Gemini and OpenAI

2026-12-11T13:10:40.973Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Chrome Diner Booth | fix first, 5/10 | fix first, 4/10 | ready, 8/10 | **needs correction** |

### Chrome Diner Booth (`job-20261211T124742Z-a6cd52`)

File sha256: 0032cd55d5de6efca75f2f56353d18cb58d591455bfa491109511a98c18e70ed

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The booth's shape and layout match a classic diner booth, and the red vinyl benches read well. However, the chrome table pedestal and trim are rendered as speckled matte white with red colour bleed, so they do not meet the chrome material brief. Clean the texture contamination on the chrome, plinths and bench backs, and give the metal parts a proper reflective chrome material before release.
- major: [1. RENDER 1: three quarter, and 3. RENDER 3: side left] Table pedestal posts and foot base: The parts meant to be chrome are flat off-white with scattered red speckles bleeding in from the vinyl texture. They show no reflective chrome look and appear dirty or blotchy. (evidence: none)
- minor: [1. RENDER 1: three quarter, and 3. RENDER 3: side left] Table top edge and front-left bench seat front: Red and white speckle noise appears on the table edge trim, and white flecks appear on the red seat cushion front. These look like texture projection errors. (evidence: none)
- minor: [2. RENDER 2: front, and 4. RENDER 4: rear] Bench back panel, upper right channel: A bright white vertical streak or smear sits on the red vinyl. It looks like a baked highlight or texture artifact, not a real material feature. (evidence: none)
- minor: [2. RENDER 2: front, and 3. RENDER 3: side left] Dark plinths under both benches: The black base texture is covered in white and red speckle noise. (evidence: none)
- minor: [1. RENDER 1: three quarter] Jukebox selector: The selector is a plain grey box with blurry, low-detail grille and dial texture. It has no chrome trim and reads only roughly as a jukebox selector. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model captures the general diner booth layout, but a major texture artifact on the bench backrest and noisy metal maps require correction.
- major: [rear] bench backrest: texture artifact (evidence: stark vertical white streak across the vinyl paneling)
- minor: [three quarter] table base and legs: noisy texturing (evidence: speckled white noise across metal surfaces)
- minor: [all] tabletop jukebox: low detail and blurred textures (evidence: distorted form and lack of sharp definition)

**OpenAI** (gpt-4.1): ready, 8/10. The model is immediately recognizable as a twentieth-century diner booth and is well proportioned and detailed. Some minor material and texture improvements could enhance realism, but there are no major visible defects. This asset is ready for release.
- minor: [RENDER 1: three quarter, as painted] tabletop and jukebox selector: The chrome and laminate materials appear slightly flat and lack the expected reflective quality for photorealism, making them look less like real chrome and laminate. (evidence: RENDER 1: three quarter, as painted)
- minor: [RENDER 2: front, as painted] vinyl bench surfaces: There are some visible texture artifacts and seams on the vinyl, particularly on the left bench, which slightly detract from the realism. (evidence: RENDER 2: front, as painted)
