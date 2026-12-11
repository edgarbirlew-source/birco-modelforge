# Release review: Claude, Gemini and OpenAI

2026-12-11T06:14:14.885Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Theater Seat Row | fix first, 5/10 | fix first, 5/10 | fix first, 6/10 | **needs correction** |

### Theater Seat Row (`job-20261211T054838Z-511006`)

File sha256: a9a5c0e222535f2e3aec3b24b9d43409044819a561a00855f5471600c34b93d1

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: Source photos of the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The shape and layout of the five-seat theater row look right: the armrests, cup-holder caps, folded seats and pedestal legs are all in place and nothing floats. However, the velvet texture is covered in black and white speckle noise, most visibly on the end side panels, along with some colour smears and blue patches. These spoil the photorealistic look and should be cleaned up. Please also re-render with correct view labels and include a true rear view.
- major: [2 (labelled front, actually the right side view) and 4 (labelled rear, actually ] End side panels and backrest sides: Heavy black, grey and white speckle noise is baked over the red velvet. It is concentrated toward the front and rear edges of the panel and on the lower backrest. It looks like a texture-baking or scan-noise artifact, not velvet, and is unacceptable for a photorealistic asset. (evidence: none)
- minor: [2 (right side) and 4 (left side)] Front top of the end armrests: A white or grey smear bleeds from the cup-holder cap onto the red armrest top, and the black armrest end block has blotchy edges. (evidence: none)
- minor: [3 (labelled side left, actually the front view)] Gaps between seats under the armrests, near the leg posts: Bluish-tinted patches and smeared colour appear on the inner side panels and leg posts, which are inconsistent with the red and black materials. (evidence: none)
- minor: [1 (three quarter)] Seat backs and inner armrest sides: Scattered speckling and dark noisy patches appear on the inner seat surfaces and around the armrest joins, especially on the left two seats. (evidence: none)
- minor: [All renders] View labels and coverage: The view labels do not match the images: 2 is a side view, 3 is the front, and 4 is the opposite side. No true rear view was rendered, so the backs of the backrests cannot be checked. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 5/10. Overall proportions and structure match an auditorium seating row, but prominent texture noise and compression artifacts on side panels require cleanup.
- minor: [RENDER 1] armrest supports and hinges: Visible texture fringing and stray discolored pixels along the metal uprights. (evidence: Blue and light-colored artifacts visible around the intermediate armrest supports.)
- major: [RENDER 2] outer armrest panel: Severe noise and grain in the texture map. (evidence: Speckled, noisy surface texture across the entire red side panel.)
- major: [RENDER 4] outer armrest panel: Heavy stippling and noise artifacts across the fabric texture. (evidence: Uniform dark speckling throughout the side fabric surface.)

**OpenAI** (gpt-4.1): fix first, 6/10. The model is well-shaped and materials look appropriate for theater seating, but it only contains four seats instead of the specified five. Please update the model to include five seats in the row as described in the requirements. No source photos were provided for further accuracy checks.
- major: [RENDER 1: three quarter, as painted] Seat row (all seats): The model only has four seats instead of the required five for a row of five. (evidence: none)
- missing reference: Source photos of the real subject
