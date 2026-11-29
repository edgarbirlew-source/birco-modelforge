# Environmental effects viability and prototype

Work order 11 lists water ripples. The ModelForge repository already has
seeded CPU scenery noise and a browser host. The inventory has no dedicated
water ripple shader or flipbook. A baked transparent flipbook can use the
existing procedural noise without paid generation or external imagery.

The candidate is a circular water impact ripple at rest before and after each
impulse. It is a generic visual effect. Dimensions of a real specimen and
measured fluid characteristics are unknown. The two file sizes represent
mobile and desktop tiers of the same asset.

Work order: https://drive.google.com/file/d/1yimgE8skL2iyxIZW4IAHoGtNuvua0Ual/view

## Candidate `vfx-water-impact-ripple`

The existing ModelForge host serves the private preview at `/effects/`.
The preview can play once, loop or scrub the effect. It exposes speed,
intensity, scale, tint and light or dark compositing backgrounds. The
candidate uses three expanding rings and dissolves to transparent.

The desktop atlas uses 144 px frames and the mobile atlas uses 64 px frames.
Both contain 48 frames at 24 frames per second. The first and last frames
are transparent. The hashes, frame order, color space and alpha convention
are in `host/public/effects/water_ripple_v1/manifest.json`.

Build it into a new directory with
`python tools/effects/make_ripple.py <new-output-directory> [--seed INTEGER]`.
Run `python tests/ripple_pack_test.py` for file hashes, opacity, tile bounds,
seam and outward wave checks. The same seed reproduced the exact atlas
files twice on the development CPU. Local authenticated Chromium checked
playback, compositing and download at desktop and mobile viewport widths.

This is a baked effect. Target engine import, device performance, rights
review and independent review are pending.
