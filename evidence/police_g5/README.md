# Police Interceptor v5: even shade on the white livery (2026-11-26)

The first-run gates check found grey speckle on v4's white panels: 22% of `kit_livery_doors` and 16% of `kit_livery_roof`
vertices had a baked shade under 0.6. Cause: the ambient-occlusion bake saw the black paint 2 mm underneath as an occluder
(same cause as the hot rod v3 windshield). Fix in recon/sedan/sedan_g1.py: `kit_livery_*` takes a fixed shade of 0.98 in
`bake_ao`, like the glass. Every livery vertex is now 0.98.

Shape is unchanged (same 96,993 triangles; size, outline 0.944 / 0.907 / 0.959, smooth, overlap and orphan all PASS,
gates.json). `livery_shade_before_after.jpg`: Workbench, v4 left, v5 right. v4 is archived as `ccc_police_v4`.

Not yet in the game: car-game still has v4 (PR #294); the shade fix goes there only with Edgar's OK.
Open from the same check: there is no interior (seats, dash, wheel) behind the glass.
