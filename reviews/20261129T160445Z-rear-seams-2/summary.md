# Release review: Claude, Gemini and OpenAI

2026-11-29T16:05:25.778Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| '70 Fastback v3 (trunk + bumper lines) | ready, 8/10 | ready, 9/10 | ready, 9/10 | release (3 of 3 ready) |
| '69 Restomod v3 (trunk + bumper lines) | fix first, 6/10 | fix first, 6/10 | ready, 9/10 | fix first (1 of 3 ready) |

### '70 Fastback v3 (trunk + bumper lines) (`ccc_fastback70_v3`)

Pictures: ccc_fastback70_v3.jpg, ccc_fastback70_v3_rear_views.jpg, ccc_fastback70_v2_views.jpg

**Claude** (claude-opus-5-5): ready, 8/10. The new trunk shut line is cleanly cut, sits flush in the paint and reads as a real gap on the orange paint, with no holes, z-fighting or leftover tubes visible. The bumper valance line is subtler and could be made a touch more visible. Nothing blocks release, and the rest of the car matches the approved v2.
- minor: Deck-lid seam: The groove reads clearly as a real gap from rear 3/4, straight-rear and top views. The front edge runs very close to the rear-window chrome trim, so at a distance the two lines can merge into one double line.
- minor: Valance break under rear bumper: The break below the chrome bumper is faint. From straight behind it is hard to tell apart from the bumper's own shadow, so it may disappear at game distance.
- minor: Deck-lid surface: There is a soft horizontal light band across the middle of the lid in the rear 3/4 view, suggesting slight waviness in the lid surface around the cut. It looks smooth otherwise.
- minor: Exhaust tips: The pipes hang well below the valance with no visible hanger or connection to the body, so from some low angles they look slightly detached. This is unchanged from v2.

**Gemini** (gemini-3.8-flash): ready, 9/10. The updated rear shut lines for the deck lid and lower valance are cleanly cut and recessed with realistic depth, replacing the previous floating tubes without introducing shading artifacts or mesh distortion. The vehicle is clean, well-proportioned, and ready for release.


**OpenAI** (gpt-4.1): ready, 9/10. The new trunk and bumper shut lines are clean, well-placed, and consistent across all views, with no visible holes, floating geometry, or odd shading. The grooves are the right width and depth to read as real panel gaps in-game. All other details remain crisp and appropriate for the style. This is a solid, polished update—ready for release.


### '69 Restomod v3 (trunk + bumper lines) (`ccc_restomod69_v3`)

Pictures: ccc_restomod69_v3.jpg, ccc_restomod69_v3_rear_views.jpg, ccc_restomod69_v2_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The requested trunk and rear fascia shut lines are present: the deck-lid outline and the break between the plate and the lamp panel both show, and the old deck tubes are gone. The rear wheel flares have a wrinkled, lumpy surface that looks broken in the close-up and needs smoothing before release. Also tidy up the stray seam running onto the quarter panel.
- major: Right rear wheel-arch flare: In the close-up rear 3/4 the flare surface is lumpy and wrinkled, with crumpled, wavy shading and pinched folds where it meets the quarter panel and the sail. It reads like melted or collapsed geometry, not a smooth painted flare. It is also visible on the left flare in the top-down rear view. It is
- minor: Right rear quarter, end of ducktail: A thin dark diagonal line runs from the ducktail corner down the quarter panel. It looks like the deck-lid groove runs past the lid and onto the quarter, or like a stray cut. The deck seam should stop at the lid edge.
- minor: Deck-lid seam: The groove under the ducktail is very subtle on this near-black paint and reads more as a panel step than a dark gap. Check on a light paint colour that it shows as an actual shut line.
- minor: Exhaust tips: The quad tips hang below the rear valance with no visible hanger or cut-out, so they look slightly detached from the body in the straight-on rear view.
- minor: Rear side marker: The small lower-quarter marker light is tiny and sits right at the edge of the flare bulge, so it looks stuck on rather than set into the bodywork.

**Gemini** (gemini-3.8-flash): fix first, 6/10. While the new rear shut lines and fascia cutouts are cleanly cut and well defined, the rear widebody flares suffer from severe topology pinching and surface distortion under lighting that needs smoothing before release.
- major: rear fender flares: Severe surface pinching, lumpiness, and dented topology where the widebody haunches blend into the rear quarter panels, causing warped specular highlights.
- minor: rear window trim: The silver window frame trim is uneven, wavy, and faceted along the edges.
- minor: headlights: The front lamp lenses are flat white discs with simple circular dots, lacking depth or proper glass/reflector definition.

**OpenAI** (gpt-4.1): ready, 9/10. The new rear shut lines are clean, well-placed, and read as realistic grooves from all angles. There are no visible floating parts, holes, or geometry errors, and the rest of the model remains solid and polished. This update is ready for release and improves the realism without introducing any defects.

