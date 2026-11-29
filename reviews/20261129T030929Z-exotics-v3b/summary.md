# Release review: Claude, Gemini and OpenAI

2026-11-29T03:10:22.961Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Split-Window Sting Coupe ('63 Corvette-style) v3 | fix first, 5/10 | fix first, 5/10 | no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Twin-Turbo Berlinetta (F40-style) v3 | fix first, 6/10 | fix first, 4/10 | no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |

### Split-Window Sting Coupe ('63 Corvette-style) v3 (`exo_c2`)

Pictures: exo_c2_v3_thumb.jpg, exo_c2_v3_views.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The model is tidy and the split window, quad tail lamps and chrome trim are good, but the overall shape does not read as a '63 Sting Ray. It needs the sharp wraparound beltline crease, a pointed nose and a tapering boat-tail roof. The wavy fender outline seen from above should also be smoothed before release.
- major: Body sides / beltline: The Sting Ray's defining sharp crease running all round the body at mid-height is missing. The sides are soft and rounded, so the car loses its Corvette identity from every angle.
- major: Fenders (top view): The plan outline still bulges and pinches in a wavy line around each wheel arch. This reads as the pontoon or lumpy fenders that v3 was meant to remove, not a single top lifting smoothly over the wheels.
- major: Nose / front end: The nose is broad and bulbous with oval pod outlines and a small low slot. It lacks the pointed, knife-edged Sting Ray nose. The egg-crate grille mesh is barely readable and looks like a flat dark strip.
- minor: Roof / rear window: The split rear glass sits on a short, flat, boxy deck instead of tapering down a boat-tail fastback. The rear window renders almost opaque white in the straight rear view, and the split bar reads as a thin rod lying across the glass in the top view.
- minor: Hood: The hood is outlined by a large flat rectangular shut line with two flat dark rectangle vents. It looks drawn on rather than shaped, and the shut line runs awkwardly over the headlamp pod area in the front view.
- minor: Tail underside: A small blob (exhaust or diffuser piece) hangs alone below the centre of the rear bumper and looks disconnected.
- minor: Wheels / tyres: Tyres look narrow and slightly inset under the wide body in the front and rear views, giving a weak stance for an arcade racer.

**Gemini** (gemini-3.8-flash): fix first, 5/10. While the split rear window and quad round taillights hint at a '63 Sting Ray, the car suffers from bloated, overly soft surfacing that loses the sharp C2 character. The wheel track is far too narrow, the headlight shutlines are messy, and the vents look like unfinished placeholder cutouts.
- major: body surfacing and beltline: Lacks the iconic sharp horizontal razor-edge crease and peaked fender crowns of the C2 Corvette; the midsection, haunches, and tail are overly rounded and bulbous.
- major: headlight covers: The shutlines and cutouts for the front light pods are lumpy, distorted, and unevenly spaced against the fenders.
- major: wheel track width: Both front and rear wheel tracks are too narrow, leaving the wheels sunken deep inside the swollen fender flares.
- minor: side and hood vents: Fender extractors and hood grilles are crude, flat rectangular recesses lacking louver slats, grilles, or depth.
- minor: rear split window: Glass panels are completely flat with thick, crude bezels rather than following the compound curves of the roof and fastback deck.
- minor: front bumper: The chrome bumper strip is paper-thin and poorly defined against the nose.

**OpenAI**: no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Twin-Turbo Berlinetta (F40-style) v3 (`exo_f40`)

Pictures: exo_f40_v3_thumb.jpg, exo_f40_v3_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. Proportions, wheel fitment, arches, glass and the louvred rear deck are solid, and the car reads well as an exotic. Before release, move the mirrors onto proper door or A-pillar mounts and tuck the diffuser fins fully under the tail. Then tidy the deck gaps, the lumpy front-wing surfacing and the thin wing.
- major: Mirrors: The mirrors are tiny red blobs on tall thin stalks, planted on the front wing tops well ahead of the A-pillars. In the thumbnail and the front 3/4 view they look like stray knobs sticking up from the bodywork, not door mirrors.
- major: Rear diffuser: In the rear 3/4 view the dark diffuser fins hang visibly below and behind the tail panel. That contradicts the v3 goal of tucking the diffuser under the tail.
- minor: Engine cover / rear deck (top view): Dark rectangular patches beside the louvred cover and near the wing roots read as holes or untextured gaps in the deck.
- minor: Front wings and nose surfacing: Reflections ripple over the front wing behind the wheel arch (side view) and around the headlamp corners (front view). The surface looks lumpy where it should be smooth.
- minor: Headlamps: Thin swept LED-style strips don't match the F40's wide clear-covered lamp bays, which weakens the intended look.
- minor: Rear wing: The wing blade is very thin and reads almost as a wire between the endplates in the rear-on view. It needs more chord and thickness to feel like the signature F40 wing.
- minor: Tail panel: The lower rear is a plain bulbous mass under the lamps with little shaping or shut-line detail. It looks unfinished next to the busy upper deck.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Cannot release due to two critical assembly errors: the side mirrors are mounted in completely different positions on each side of the car, and a set of rear louvers is floating detached in mid-air above the roof.
- major: wing mirrors: Severe asymmetry in mirror placement: the right-side mirror is attached near the A-pillar base, whereas the left-side mirror is mounted far forward on top of the front fender.
- major: engine cover louvers: A duplicate or detached set of black slats/louvers is visibly floating in mid-air above the rear window and roofline (clearly seen hovering in both the side profile and direct rear views).
- minor: doors: The horizontal rectangular intake slots on the door skins appear crudely cut without recessed duct depth or finished inner geometry.
- minor: ride height / front stance: Suspension ride height and ground clearance are noticeably high for an F40-inspired exotic racer, leaving excessive air in the wheel arches.

**OpenAI**: no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)
