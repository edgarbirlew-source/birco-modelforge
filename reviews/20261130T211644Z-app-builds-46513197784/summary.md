# Release review: Claude, Gemini and OpenAI

2026-11-30T21:17:28.140Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Clinic Casework Run | fix first, 4/10 | fix first, 2/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Clinic Casework Run (`job-20261130T194649Z-1f4a32`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall layout and proportions of the casework are convincing, and every requested component is present and attached. However, the surfaces are covered in speckle noise and colour bleed, and the sink and faucet lack any metallic finish, so it falls well short of photorealistic clinic materials. Clean up the textures and give the sink and faucet proper stainless and chrome materials before release.
- major: Cabinet side panels (both side views): Dense white and dark speckle noise covers the end panels of the uppers and the base. Red, yellow and orange colour smears bleed onto the lower side panels near the floor and the countertop.
- major: Sink basin: The basin is a matte flat grey with no metallic reflection, so it does not read as stainless steel.
- minor: Gooseneck faucet: The faucet is dull grey and grainy instead of polished chrome. Its surface is lumpy and speckled in the side views.
- major: Countertop: Random red, blue and dark flecks are scattered unevenly, clustering on the left and right of the top. This reads as texture artefacts rather than a uniform solid-surface pattern.
- minor: Base cabinet sides: Dotted dark vertical lines run down the end panels, as if door and drawer seams are bleeding through the side surface.
- minor: Sharps container: The top lid is blurry and lumpy with smeared pink and white texture. The label is soft and indistinct.
- minor: Glove box dispenser: The box shape is soft and blobby, and a stray red line droops beneath it on the backsplash.
- minor: Door and drawer fronts: Faint mottling and stray red specks appear on the white laminate fronts, especially on the upper right cabinet. The pulls are blobby bars rather than crisp wire pulls.

**Gemini** (gemini-3.8-flash): fix first, 2/10. This asset has the hallmarks of an uncleaned raw scan rather than a production-ready 3D asset. The geometry is soft and melted, components are fused together, and textures are degraded with severe noise and color artifacts.
- major: entire model: Appears to be a raw or poorly processed 3D scan with rounded, melted, doughy geometry instead of crisp architectural millwork.
- major: upper and base cabinets: Cabinets, back panel, and countertop are fused into an unnatural, continuous monolithic block rather than separate constructed assemblies.
- major: materials and textures: Severe point-cloud/scan noise and colored artifact speckles across the surfaces; lacks true photorealistic PBR materials for laminate, stainless steel, and solid surface.
- major: faucet and hardware: Faucet, wire pulls, and accessories are blobby, warped, and lack sharp mechanical definitions.
- major: sharps container and glove dispenser: Geometry and textures on wall-mounted accessories are distorted, low-resolution, and visibly melted into the backsplash.

**OpenAI** (gpt-4.1): fix first, 5/10. The model has the correct overall layout and recognizable clinic elements, but the materials and textures are not photorealistic as required. The countertop has distracting speckling, and the cabinetry lacks sharpness. Improve materials, add realistic surface details, and refine props for a more convincing clinic asset.
- major: all visible surfaces: Materials are flat and lack the photorealistic qualities expected (no gloss, reflection, or realistic surface detail for laminate, metal, or solid surface).
- major: countertop: Surface appears to have random colored speckles or noise, which does not resemble a real solid surface countertop and looks like texture artifacting.
- minor: cabinet doors and handles: Edges and handles are overly rounded and soft, lacking the crispness and definition of real clinic cabinetry and wire pulls.
- minor: sharps container and glove box: Color and detail are very basic, lacking the labeling, transparency, and material separation expected for these items.
