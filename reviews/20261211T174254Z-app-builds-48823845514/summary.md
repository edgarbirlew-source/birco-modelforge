# Release review: Claude, Gemini and OpenAI

2026-12-11T17:43:31.670Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Woolly Rhinoceros | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | **needs correction** |

### Woolly Rhinoceros (`job-20261211T162220Z-09c279`)

File sha256: 58dc3e068eb54341f55061d2f7cf696261f762ff792ab8157033c92fa99c4dbf

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. This is a well-proportioned rhino with two horns and a heavy body, but it has no shaggy fur, so it looks like a modern rhino rather than a woolly rhinoceros. There are also stray pale spiky pieces hanging under the belly and some dangling flaps and noisy texture on the legs. It needs a fur coat and cleanup before it can go into the library.
- major: [1. RENDER 1: three quarter; 3. RENDER 3: side left] whole body coat: The body has no shaggy fur. Skin is smooth and hairless with modern-rhino skin folds, which directly contradicts the brief for a shaggy woolly rhinoceros. (evidence: none)
- major: [3. RENDER 3: side left; 2. RENDER 2: front] underside of belly between the legs: A row of pale grey-white spiky protrusions hangs under the belly. They have a different colour and material from the body and read as a stray artifact. (evidence: none)
- minor: [2. RENDER 2: front; 4. RENDER 4: rear] elbows and lower body edges: Thin dangling skin flaps or drips hang off the elbows and the chest underside. Their tips are pale and stretched. (evidence: none)
- minor: [1. RENDER 1: three quarter; 2. RENDER 2: front] inner legs and front of forelegs: Dark, blotchy texture with white speckle noise appears on the inner legs and lower forelegs, unlike the rest of the coat. (evidence: none)
- minor: [3. RENDER 3: side left] chest and dewlap below the neck: Lumpy, irregular hanging geometry with dark spots sits behind the forelegs and under the throat. (evidence: none)
- minor: [1. RENDER 1: three quarter] whole body coat: Small dark and white speckles are scattered across the hide, most visible on the head and rump. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset resembles a standard hairless rhino with noticeable mesh defects beneath the belly and lacks the requested shaggy woolly coat.
- major: [side left] underbelly: Unwanted spiked mesh artifacts (evidence: Row of dangling spike-like geometry extending beneath the torso)
- minor: [side left] front right leg: Detached surface mesh (evidence: Jagged, disconnected skin flap visible behind the elbow joint)
- major: [three quarter] body surface: Missing shaggy coat texture (evidence: Skin appears entirely smooth and leathery rather than woolly)

**OpenAI** (gpt-4.1): fix first, 5/10. The model has the general proportions of a rhinoceros but does not convincingly represent a woolly rhinoceros. The absence of a shaggy coat and the modern rhino-like horns are major issues for a prehistoric animal. Please add visible fur detail and adjust the horns and hump to better match the intended subject.
- major: [RENDER 1: three quarter] body surface: The model lacks any visible shaggy fur or texture that would indicate a woolly coat; the surface appears smooth and uniform, more like a modern rhino. (evidence: none)
- minor: [RENDER 3: side left] shoulder hump: The shoulder hump is present but not as pronounced or distinct as typically depicted in woolly rhinoceros reconstructions. (evidence: none)
- minor: [RENDER 1: three quarter] horns: The horns are shaped more like those of a modern rhinoceros; the front horn should be longer and more curved for a woolly rhinoceros. (evidence: none)
