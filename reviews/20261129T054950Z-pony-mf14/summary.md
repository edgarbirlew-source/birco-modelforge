# Release review: Claude, Gemini and OpenAI

2026-11-29T05:50:42.425Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Track Pony GT | fix first, 6/10 | fix first, 6/10 | ready, 9/10 | fix first |
| Widebody Pony | fix first, 6/10 | fix first, 6/10 | ready, 9/10 | fix first |

### Track Pony GT (`ccc_trackgt`)

Pictures: ccc_trackgt_mf14.jpg, ccc_trackgt_mf14_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The overall shape, wheels, grille and pillars are now solid, and the car reads well as the Track Pony GT with clearly visible bronze rims. The rear end still has wavy, dented-looking surfaces on the tail panel and corners. Smaller rough spots remain at the front bumper corner, the hood vents and the diffuser lights. Smooth the tail and rear corners before release, and tidy the minor items if time allows.
- major: Tail panel and rear corners: In the rear close-up the tail panel and rounded rear corners show wavy, lumpy reflections. The lower right corner looks dented and uneven rather than a crisp, smooth surface, which undercuts the 'crisper edges' goal.
- minor: Rear quarter / C-pillar area: The surface around the hip and the quarter slot behind the door shows uneven shading and a slight pinch in the 3/4 views. The flare does not blend smoothly into the sail.
- minor: Front bumper lower corner (side view): The lower front corner where the splitter meets the intake shows a stepped, notched silhouette instead of the described flush taper into the bumper corner.
- minor: Hood vents: The two hood vents read as flat white blocks sitting on the hood in the 3/4 views. Their openings only show dark from directly above, so they look like stuck-on boxes rather than recessed vents.
- minor: Rear diffuser reflectors: The small red/white rectangles on top of the diffuser beside the exhausts look like pasted-on blocks rather than integrated lamps or reflectors.
- minor: Rear wing endplates: In the side view the endplates read as a chunky box perched high at the very tail. The wing does not look 'further forward and lower' as described, and it looks oversized against the short deck.
- minor: Headlamps: The head lamps read as thin dark slits with small dots in the 3/4 views. The tri-bar LED fangs and projector barely register at game distance.

**Gemini** (gemini-3.8-flash): fix first, 6/10. The overall silhouette and GT styling are solid, but the hollow opening visible behind the front headlight/fender corner in the side profile must be closed, and the front wheel alignment and wing mounting need cleanup before it is ready for the game.
- major: front bumper / fender corner: Visible open gap and missing inner geometry behind the front headlight assembly in the side profile, showing empty space through the fender cavity.
- minor: front wheel arch: The front wheel is shifted backwards in the arch rather than being centered.
- minor: rear wing mounts: The wing uprights sit awkwardly far forward, anchoring directly into the edge of the rear glass / deck seam with thick, unrefined mounting blocks.
- minor: tail lights / rear fascia: The intended connecting light bar between the tri-bar tail lamp clusters is absent, leaving an uninterrupted blank mesh cavity.
- minor: front lower bumper intake: Visible faceting and harsh polygon edges around the lower chin spoiler and intake chamfers.

**OpenAI** (gpt-4.1): ready, 9/10. This model is cleanly built and well-polished, with crisp edges, smooth surfaces, and all major features matching the intended design. The glass, trim, and body lines are sharp and correctly aligned, and the wheels now read clearly with the improved rim and tire contrast. No floating parts, holes, or major alignment issues are visible. It is ready for release into the game.


### Widebody Pony (`ccc_widebody`)

Pictures: ccc_widebody_mf14.jpg, ccc_widebody_mf14_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The front end, side profile, wheels and paint are in good shape: the grille, lamps and splitter read cleanly and the wheels sit well in their arches. The rear still needs work, because the exhaust tips stick out of the bumper corners like loose lumps and the tail panel shows rippled reflections. Fix the exhausts and smooth the tail panel, then check that the tail lamps are symmetric before release.
- major: Exhaust tips (rear bumper corners): The tips read as bulky black lumps that poke sideways out past the bumper corners instead of sitting cleanly in cut-outs. The left one especially looks like a loose clump stuck onto the outside of the body.
- major: Rear tail panel: The reflections across the tail panel between the lamps are streaky and rippled, so the surface reads as wavy rather than a smooth bowed panel.
- minor: Tail lamp clusters: In the straight rear and rear three-quarter views, the left cluster shows two bars and looks cropped by the corner, while the right shows three. It reads as asymmetric or clipped.
- minor: Rear wing: From the side the wing looks small and perched on thin stalks right at the tail edge, so it reads as an afterthought rather than a planted swan-neck wing. The endplates are barely visible.
- minor: Hood scoop: The scoop is a flat black block with a pale grey front face that looks like a slab set on the hood rather than blended into it.
- minor: Rear diffuser: The fins hang low and protrude below the bumper line in the rear three-quarter view, which makes the lower rear look heavy and cluttered.

**Gemini** (gemini-3.8-flash): fix first, 6/10. The widebody silhouette and aggressive styling work well, but the model needs fixes first: specifically resolving the broken/asymmetrical exhaust pipes in the rear bumper and widening the wheel track so the tires fit the widebody arches properly.
- major: exhaust tips: The exhaust tips are asymmetrical and unfinished; the left cutout has a protruding pipe, while the right cutout has crumpled geometry with missing or misplaced exhaust pipes.
- minor: wheel track width / fitment: Both front and rear wheels are noticeably sunken deep inside the flared widebody arches rather than sitting flush with the fenders.
- minor: front bumper corners: Visible shading pinching and faceted transitions where the bumper corners blend into the lower intake scoops and flared fenders.
- minor: rear license plate: The license plate is an untextured blank white rectangle that stands out abruptly against the rear fascia.

**OpenAI** (gpt-4.1): ready, 9/10. This model is cleanly built and matches the intended design well, with crisp panel lines, smooth reflections, and all the key features present and well-placed. The glass, trim, and lamp details are all tidy, and there are no visible geometry or shading issues. It is ready for release into the game.

