# Release review: Claude, Gemini and OpenAI

2026-11-29T15:58:54.264Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Police Interceptor v6 (trunk + bumper lines) | ready, 7/10 | fix first, 6/10 | ready, 9/10 | release (2 of 3 ready) |
| Boss 429 Mustang v8 (trunk + valance lines) | fix first, 6/10 | ready, 8/10 | ready, 9/10 | release (2 of 3 ready) |
| '70 Muscle Coupe v4 (trunk + bumper lines) | ready, 8/10 | ready, 10/10 | ready, 9/10 | release (3 of 3 ready) |
| Fifties Cruiser v4 (trunk + bumper lines) | fix first, 5/10 | fix first, 5/10 | ready, 9/10 | fix first (1 of 3 ready) |
| '70 Fastback v3 (trunk + bumper lines) | app error 502 | | | |
| '69 Restomod v3 (trunk + bumper lines) | app error 502 | | | |

### Police Interceptor v6 (trunk + bumper lines) (`ccc_police_v6`)

Pictures: ccc_police_v6.jpg, ccc_police_v6_rear_views.jpg, ccc_police_v4_views.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The new trunk and bumper shut lines are present where the brief asks: behind the back glass, down both sides and across above the tail panel, plus a lower bumper break. No floating parts, holes or z-fighting are visible on the rear. The grooves are fairly subtle on black paint, and the bumper break could be a touch deeper or darker. The exhaust tips and blank plate are small polish items, so v6 can go in as a replacement for v5.
- minor: Deck-lid and bumper shut lines on black paint: The grooves show mainly as a soft shading line, not a crisp dark gap. They read best where the highlight crosses them, for example the right-hand side seam in the close-up, and are faint in flat-lit areas. The lower bumper break is the weakest and nearly vanishes in the straight-rear view.
- minor: Exhaust tips under the rear bumper: The two small dark tips hang below the bumper lip and look like tiny loose blobs from the rear views rather than pipes leaving the fascia.
- minor: Number plate: The plate is a plain blank light-grey rectangle and looks unfinished next to the printed POLICE lettering.
- minor: Reference image: The third attachment is labelled ccc_police_v4_views, but the entry says the front photo is of ccc_police_v5. The full-car comparison may not be of the approved base.

**Gemini** (gemini-3.8-flash): fix first, 6/10. Adding physical shut lines improves definition, but the groove geometry introduces severe normal pinching at the outer rear corners of the deck lid. Since this is the primary chase-cam angle, clean up the corner topology and support loops before release.
- major: Trunk lid rear corners / shut line: Severe surface pinching and normal shading distortion at both rear corners where the groove turns, creating noticeable dimples and broken specular highlights directly in the chase-cam view.
- minor: Trunk shut line design: The seam cuts horizontally across the top deck rather than down the rear fascia around the tail panel, creating an unrealistic mail-slot opening that doesn't match standard sedan deck-lid functionality.
- minor: Tail lights: Tail lights are flat 2D decals projected over curved bodywork with zero depth, bezel, or lens geometry.
- minor: Exhaust tips: Exhaust pipes are plain thin-walled open tubes floating beneath the bumper without mounting brackets or modeled piping extending into the chassis.

**OpenAI** (gpt-4.1): ready, 9/10. The new trunk and bumper shut lines are clean, consistent, and add realism without disrupting the cartoon style. No floating parts, holes, or geometry issues are visible. The model is ready for release and is a clear improvement for rear detail and readability.


### Boss 429 Mustang v8 (trunk + valance lines) (`boss429_v8`)

Pictures: boss429_v8.jpg, boss429_v8_rear_views.jpg, boss429_v7_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The car itself is the approved v7 and still looks good, but the whole point of v8 is visible trunk and valance shut lines, and in these renders they are either too faint or not there. Make the deck-lid outline, including the cross line behind the glass, and the valance break clearly read as dark gaps. Smooth out the waviness around the cut, then re-render on a light paint colour to prove it. Until then, keep v7 in the game.
- major: Deck-lid seam (rear deck behind fastback glass): The seam does not read as a dark gap. The sides of the deck show only faint shading creases, and there is no distinct line across the front of the lid behind the glass trim. In the top-down rear view it looks like a soft raised slab, not a cut 12 mm groove with a near-black floor.
- major: Valance break under chrome rear bumper: No clear horizontal groove is visible below the bumper in the close-up or the straight-on rear view. The lower panel merges into the bumper shadow, so the requested valance line is not evident.
- minor: Rear deck surface around the seam: There is uneven, wavy shading on the deck near the left and right edges, with a sharp crease highlight at the right rear quarter where the deck meets the tail panel. It suggests the groove cut has disturbed the surface smoothing.
- minor: Review renders: The model is only shown in near-black paint. The claim that the grooves read on any paint colour cannot be checked, because a dark floor on dark paint is the hardest case to see.
- minor: Exhaust tips: The tips splay outward at an angle below the bumper and look somewhat detached from the underbody.

**Gemini** (gemini-3.8-flash): ready, 8/10. The trunk and rear valance shut lines successfully add the requested panel definition without introducing mesh tears or geometry errors. The model holds its muscle car proportions well and is ready for integration.
- minor: rear decklid / quarter panel transition: Slight surface pinching and sharp specular reflection where the new trunk shut line terminates near the upper corner of the quarter panel haunch
- minor: fuel filler cap: Center gas cap on the rear fascia is an untextured blank disc

**OpenAI** (gpt-4.1): ready, 9/10. The new trunk and valance shut lines are clean, consistent, and visually convincing from all angles. There are no visible geometry or shading issues, and the lines read well against the paint. The rest of the model remains solid and polished. This is ready for game release.


### '70 Muscle Coupe v4 (trunk + bumper lines) (`ccc_mopar_v4`)

Pictures: ccc_mopar_v4.jpg, ccc_mopar_v4_rear_views.jpg, ccc_mopar_v2_views.jpg

**Claude** (claude-opus-5-5): ready, 8/10. The new trunk seam and the line above the bumper are cut cleanly, follow the deck lid and tail panel properly, and read as real panel gaps with no floating tubes, holes or flicker. Only small shading wobbles on the bumper and rear quarter are visible, plus a risk that the thin seams fade at gameplay distance. It is fine to replace v3 with this version.
- minor: Rear bumper (lower right end, first close-up): Faint blotchy dark streaks in the chrome shading suggest slightly uneven normals or wavy geometry on the bumper's underside curve.
- minor: Right rear quarter / C-pillar blend (first close-up): Slight wavy shading where the quarter panel rolls into the rear deck, visible in the highlight.
- minor: Deck-lid and tail-panel grooves: The grooves read correctly as dark gaps, but at 5.5 mm they become very thin hairlines in the wider rear views. They may disappear at in-game camera distance.
- minor: Review coverage: Only rear close-ups are of v4; the full turnaround is of v2, so the unchanged front and sides of the v4 file cannot be checked directly from these renders.

**Gemini** (gemini-3.8-flash): ready, 10/10. The modeled panel gaps for the trunk lid and lower rear tail panel / bumper break are cleanly integrated, well-proportioned, and resolve the missing shut line issue without causing any shading artifacts or geometry errors. The model is clean and ready for release.


**OpenAI** (gpt-4.1): ready, 9/10. The new trunk and bumper shut lines are clean, even, and convincingly deep, reading well as real panel gaps from all angles. There are no floating or misplaced parts, holes, or visible mesh issues. The rest of the model remains polished and consistent with the approved version. This is a solid, game-ready update.


### Fifties Cruiser v4 (trunk + bumper lines) (`ccc_chevy_v4`)

Pictures: ccc_chevy_v4.jpg, ccc_chevy_v4_rear_views.jpg, ccc_chevy_v3_views.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The new trunk seam is in the right place and follows the v3 lid shape, but cutting it has left the deck lid badly creased and pinched around the plate and the lower corners, so the rear looks crumpled. Clean up the topology and normals around the groove so the panel is smooth again, and make the under-bumper valance line clearly visible. Keep v3 as the shipped version until then.
- major: Deck lid around licence plate and plate light: The paint shell shows creases, dark streaks and pinched, crumpled-looking shading radiating from the plate frame and plate light. The lid looks like wrinkled foil instead of smooth sheet metal, most likely from bad normals or messy topology left by the groove cut.
- major: Deck lid lower corners and seam near tail lamps: Where the groove turns down beside the tail lamps and meets the bumper, there is visible pinching and shading kinks. This is worst at the lower left corner and beside the right lamp, and it shows in all three rear views.
- minor: Rear quarter tops beside the lid seam: The upper rear corners near the seam show wavy highlights and slight lumpiness that v3 does not have. The surface no longer reads as one smooth panel.
- minor: Lower valance break under bumper: The requested valance shut line under the bumper is barely visible. At most a faint dark arc shows in the straight rear view, so it does not clearly read as a real gap from these angles.
- minor: Deck-lid groove: The seam reads as a thin black outline rather than a gap with depth. It is acceptable, but at 5.5 mm it will likely disappear or shimmer at gameplay distance.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Cutting the physical shut line grooves into the rear shell introduced heavy normal shading distortion, pinching, and crease lines across the rear fenders and lower trunk panel. The topology around the new cutouts needs proper support loops and normal weighting before this version can replace v3.
- major: Rear fascia / quarter panels: Severe surface pinching and creasing artifacts radiating outward from the vertical trunk shut lines toward the taillights and outer fenders, caused by improper topology/lack of support loops around the cut grooves.
- major: Trunk lid / lower rear panel: Lumpy, pinched shading distortions along the bottom edge of the deck-lid above the rear bumper and diagonal shading pull marks around the license plate mount.

**OpenAI** (gpt-4.1): ready, 9/10. The new trunk and bumper shut lines are clean, even, and well-placed, giving the rear a much more authentic look. There are no visible mesh or texture issues, and the lines read well from all angles. This is a solid upgrade over the previous version and is ready for release.

