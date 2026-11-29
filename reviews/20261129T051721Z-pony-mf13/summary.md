# Release review: Claude, Gemini and OpenAI

2026-11-29T05:18:08.147Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Track Pony GT | fix first, 6/10 | ready, 8/10 | ready, 9/10 | fix first |
| Widebody Pony | fix first, 6/10 | fix first, 4/10 | ready, 9/10 | fix first |

### Track Pony GT (`ccc_trackgt`)

Pictures: ccc_trackgt_mf13.jpg, ccc_trackgt_mf13_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The front, wheels, glass and pillars now look clean and the car reads well as a colourful GT. The rear still lets it down: the tail lamps are flat red cards, the promised red light bar and mesh panel are missing, and the lower rear bumper looks lumpy. Fix the tail end and reposition the wing before release.
- major: Tail lamps: The red lamps are flat red rectangular cards rather than see-through lenses with bowls and a projector. In the rear view the left cluster appears to hang past the rounded body corner instead of sitting in a pocket.
- major: Rear light bar / mesh panel: The brief calls for a red light bar and a mesh panel joining the tail clusters. The renders show a plain flat black strip with no red bar and no mesh.
- major: Rear bumper / tail corners: There is blotchy, uneven shading on the lower rear bumper and tail corners, especially under the left lamp and around the exhaust. It reads as a lumpy, wavy surface rather than a crisp, smooth panel.
- minor: Rear wing: In the top and side views the wing sits at the very tail edge and overhangs it, not 'further forward and lower' as the brief says. The end plates read as chunky boxes in profile.
- minor: Front fender / nose corner: In the front view a small notch or step shows where the fender edge meets the right headlamp corner. The headlamps read as thin dark slits with dots, so the deeper tri-bar LED fangs barely register.
- minor: Hood scoops: The two hood vents look like simple raised blocks with flat dark tops. They lack the depth of real openings.
- minor: Side profile front bumper: In side view the front bumper and splitter area looks blocky and stepped compared with the smooth rest of the body.

**Gemini** (gemini-3.8-flash): ready, 8/10. Strong, cohesive track pony model with clean window pillars, fully modeled interior with roll cage, well-aligned bronze wheels, and aggressive GTD styling. Only minor surface pinching on the rear bumper and slight faceting around the front intake corners remain to polish.
- minor: rear bumper fascia: Noticeable horizontal pinching and uneven shading reflections across the middle of the rear bumper panel between the taillight band and the diffuser.
- minor: taillight panel: The center section between the tri-bar taillight clusters is a flat dark blank panel rather than featuring the connecting red light bar or mesh mentioned in the design notes.
- minor: front lower bumper: Slightly lumpy geometry and faceted specular highlights around the lower intake outer corners.

**OpenAI** (gpt-4.1): ready, 9/10. This model is polished and matches the intended Track Pony GT design very well. The bodywork is smooth, edges are crisp, and all trim and lighting details are clean and well-placed. The wheels are now bright and readable, and all previous issues with floating or overlapping geometry, window outlines, and trim alignment appear resolved. It is ready for release into the game.


### Widebody Pony (`ccc_widebody`)

Pictures: ccc_widebody_mf13.jpg, ccc_widebody_mf13_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The front, sides, wheels, pillars and window trim look clean, and the car reads as a polished arcade muscle car. The rear still needs work: the left exhaust tips poke out of the bumper corner and the promised red light bar between the tail lamps is missing. Fix the exhaust placement and add the light bar before release; the lamp lenses and hood scoop could use a quick touch-up at the same time.
- major: Rear quad exhaust tips (left side): In the rear and rear three-quarter views, the left-hand tips stick sideways out of the bumper corner as a loose dark cylinder instead of sitting flush in their cut-out. They look bolted on and poking through rather than integrated, and the left and right sides do not match.
- major: Tail light bar: The red light bar that should join the two tail lamp clusters is not visible. The panel between the lamps is plain red paint.
- minor: Tail lamps: The tri-bar tail lamps read as flat red slabs in black pockets, with no visible see-through lens, bowl depth or projector behind them.
- minor: Rear tail panel: The large flat tail face is bare and slab-like, and its reflections waver slightly across the middle. It looks less finished than the detailed front.
- minor: Hood scoop: The black scoop is a simple flat-topped box with a thin ledge that looks pasted onto the hood rather than blended into it.
- minor: Rear wing in side view: From the side, the wing reads as a small dark box on a thin stalk at the very tail. The swan necks and blade barely register from this angle.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Fix first. The model has major modeling errors at the rear, including broken asymmetrical exhaust pipes, mismatched taillight elements, and a lumpy, unfinished rear fascia.
- major: exhaust: Exhaust setup is completely asymmetrical and broken: the right side has dual exhaust tips in a recess, while the left side has a single disconnected pipe jutting out into the diffuser area.
- major: taillights: Taillights are mismatched: the left cluster displays only two light bars, while the right cluster displays three.
- major: rear bumper / fascia: The rear bumper and trunk face are lumpy, wavy, and lack essential structural modeling such as bumper seams, license plate recess, or clean transitions into the diffuser.
- minor: front bumper: Surfaces around the grille opening, lower air intake, and bumper corners are warped and wavy with pinched shading.
- minor: rear wing: The rear wing and mounting uprights are overly blocky, primitive, and lack refined edge bevels.

**OpenAI** (gpt-4.1): ready, 9/10. This model is polished and visually cohesive, with crisp edges, clean window outlines, and all major surfaces smooth and well-defined. The wheels are properly centered in their arches, the glass and trim are neatly aligned, and all body features match the intended design. No floating parts, holes, or major defects are visible. This is ready for release.

