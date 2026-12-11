# Release review: Claude, Gemini and OpenAI

2026-12-11T14:18:28.383Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Saber-Toothed Cat | fix first, 4/10 | fix first, 3/10 | fix first, 5/10 | **needs correction** |

### Saber-Toothed Cat (`job-20261211T135318Z-a8a168`)

File sha256: d087879c695c9a2050feb4bacd6dd1840bb001a0b2dd7e9e25dc0355148d38b2

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: No source photos of the real subject were provided.)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The model is a clean, complete standing cat with long upper canines, but it does not match the brief. It has a long tail where a short one was asked for, and the whiskers and teeth form a messy cluster of tusk-like spikes around the mouth. Shorten the tail, rebuild the whiskers and teeth, bulk up the forequarters, and clean the speckle and smear artefacts in the texture.
- major: [3. RENDER 3: side left] tail: The tail is long, reaching almost to the ground and curling up at the tip. The brief asks for a short tail, which is the defining saber-tooth trait. (evidence: none)
- major: [3. RENDER 3: side left / 1. RENDER 1: three quarter] mouth, whiskers and teeth: Around the muzzle is a messy cluster of thick white spiky shapes. The whiskers are modelled as chunky tusk-like geometry that merges with the canines, so the mouth reads as broken. (evidence: none)
- minor: [2. RENDER 2: front] left upper canine: A black streak or texture seam runs down the canine, and its dark edge outlines one side. (evidence: none)
- minor: [2. RENDER 2: front / 4. RENDER 4: rear] fur texture over the whole body: Scattered white and dark speckle artefacts are visible across the chest, face, haunches and legs. (evidence: none)
- minor: [1. RENDER 1: three quarter] hind paws and inner legs: There are blotchy dark smears and broken texture patches on the paws and the inside of the hind legs. (evidence: none)
- minor: [4. RENDER 4: rear] tail tip: The dark tail tip has a hard-edged texture boundary with a light ring, where it should blend into the fur. (evidence: none)
- minor: [3. RENDER 3: side left] body build: The body is slender and puma-like, with long thin legs. It lacks the robust, muscular forequarters asked for in the brief. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model fails due to corrupted geometry around the mouth, creating an unnatural tangle of multiple tusks instead of paired saber canines. Additionally, the tail is long rather than the requested short tail characteristic of saber-toothed cats.
- major: [front] mouth / upper jaw: Severe geometry corruption producing a cluster of fragmented, multi-pronged fangs instead of distinct saber teeth. (evidence: Multiple jagged, spike-like protrusions hang chaotically from both sides of the muzzle in front, side, and three-quarter renders.)
- major: [side left] tail: Tail length contradicts the requested morphology for a saber-toothed cat. (evidence: The tail extends past the hocks in side and rear views, resembling a modern cougar or lion rather than having the requested short tail.)
- minor: [three quarter] inner rear leg: Texture mapping distortion and artifacting. (evidence: Blotchy white and distorted UV stretching is visible along the inner side of the far hind leg in Render 1.)
- minor: [front] facial textures: Muddy, noisy texture application across the muzzle and eyes. (evidence: The face exhibits noisy spotting, smeared eye textures, and lacks sharp structural definition in Render 2.)

**OpenAI** (gpt-4.1): fix first, 5/10. The model captures the general silhouette of a saber-toothed cat, but the saber teeth are misaligned and the facial anatomy is not convincing. The lack of anatomical detail in the legs and the unnatural tail shape further detract from realism. Improvements to the saber teeth, face, and overall anatomical accuracy are needed for library inclusion.
- major: [RENDER 2: front, as painted] Face and saber teeth: The saber teeth are unevenly spaced and unnaturally angled, with some appearing to float or not connect properly to the jaw. (evidence: none)
- major: [RENDER 2: front, as painted] Face: The facial proportions are off, with the eyes and nose appearing distorted and lacking definition, giving an unnatural look. (evidence: none)
- minor: [RENDER 1: three quarter, as painted] Legs and paws: The legs and paws are overly simplified and lack anatomical detail, appearing blocky and unrealistic. (evidence: none)
- minor: [RENDER 4: rear, as painted] Tail: The tail is very stiff and cylindrical, lacking the natural taper and slight curve expected in a saber-toothed cat. (evidence: none)
- minor: [RENDER 2: front, as painted] Texture: The fur texture is flat and repetitive, with visible speckling that does not resemble natural fur patterns. (evidence: none)
- missing reference: No source photos of the real subject were provided.
