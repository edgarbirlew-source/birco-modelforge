# Release review: Claude, Gemini and OpenAI

2026-12-11T20:47:45.911Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Cerberus | fix first, 5/10 | fix first, 4/10 | ready, 8/10 | **needs correction** |

### Cerberus (`job-20261211T202112Z-8a6007`)

File sha256: 039f2070c6c41d5771a03b7eca77e6f5787cb21dda0e5bd27077137155402d0e

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The heads, mastiff body and overall concept come across well and match the brief. One hind leg has a badly smeared white-and-grey texture, and the serpent tail grows from the underside between the legs instead of the spine, leaving a stray dog-tail stub on the rump. Fix the leg texture and re-attach the tail properly before this goes into the library.
- major: [1. RENDER 1: three quarter] far-side hind leg and paw: The texture is smeared and patchy, with streaks of white and light grey breaking up the black coat on the lower leg and paw. This reads as stretched or mis-mapped UVs, not fur. (evidence: none)
- minor: [1. RENDER 1: three quarter] near-side hind paw: Light grey blotches show on the toes, a texture bleed unlike the other paws. (evidence: none)
- major: [4. RENDER 4: rear] serpent tail root: The serpent tail comes out from under the belly between the hind legs, not from the base of the spine. A separate short dog-tail stub sits on the rump. The tail looks pushed through the underside rather than grown from the body, with no visible blend. (evidence: none)
- minor: [3. RENDER 3: side left] serpent head under belly: The snake head and fangs hang just below the belly and nearly touch the underside, so they read as dangling bits rather than a clearly placed head. (evidence: none)
- minor: [1. RENDER 1: three quarter] shoulder/chest and back coat: Faint rectangular changes in shade show on the shoulder and along the upper back (also visible in 3. RENDER 3: side left). These are visible texture seams. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model features solid anatomical sculpting on the heads and body, but the serpent tail emerges from the groin rather than the spine, leaving an orphaned stub tail and underside mesh artifacts.
- major: [rear] tail: Incorrect tail placement and redundant anatomy (evidence: A docked canine tail sits at the sacrum while the serpent tail emerges unnaturally from beneath the groin.)
- minor: [side left] underbelly: Uncleaned mesh artifacts (evidence: Small disconnected white pegs or support remnants hang beneath the snake body under the abdomen.)
- minor: [three quarter] coat material: Flat surface texture (evidence: The black coat material lacks realistic specular definition and hair detail.)

**OpenAI** (gpt-4.1): ready, 8/10. The model successfully captures the intended Cerberus concept with three mastiff heads and a serpent tail. The overall proportions and anatomy are strong, but the eyes could use more detail and the tail transition could be smoother. No major issues are visible; this is ready for release.
- minor: [RENDER 2: front, as painted] eyes: The eyes on all three heads are very dark and lack visible detail, which reduces realism and expressiveness. (evidence: none)
- minor: [RENDER 3: side left, as painted] serpent tail: The transition between the dog's body and the serpent tail is slightly abrupt and could be blended more naturally for realism. (evidence: none)
