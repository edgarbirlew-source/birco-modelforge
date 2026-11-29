# Release review: Claude, Gemini and OpenAI

2026-11-29T04:38:24.471Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| 911 GT3 RS (992) v3 | fix first, 4/10 | fix first, 3/10 | fix first, 6/10 | fix first |

### 911 GT3 RS (992) v3 (`gt3rs_v3`)

Pictures: gt3rs_v3_thumb.jpg, gt3rs_v3_vs_photos.jpg, gt3rs_v3_views.jpg, gt3rs_v3_side_outline.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. The model is tidy, with smooth surfaces, centred wheels and no floating major parts, and most of the requested parts are present: three-opening front, red light bar, louvred lid, yellow calipers and 10-spoke wheels. However, it still does not read as a 911 GT3 RS. The silhouette has a long drooping nose, a high boxy tail and no teardrop roof, the headlamps are small low bug eyes, and the wing is undersized. Rework the side silhouette, the fender-mounted headlamps and the wing scale before release.
- major: Overall side profile / roofline: The 911 teardrop is missing. The roof runs fairly flat, then steps down onto a tall, flat-topped rear deck ending in a blunt, vertical tail. On the real car the roof slopes in one continuous line down to a low rear lip. The outline overlay shows the model's tail sitting well above and behind the pho
- major: Front nose / overhang: The nose sticks out well ahead of the front wheel and droops into a long, low, rounded snout. The 992 has a short, steep front with the bumper close to the wheel, so this reads as a different car.
- major: Headlamps: The lamps are small, round, chrome-ringed bug eyes set low on the sides of the nose. The brief asks for large upright ovals on top of raised front fenders. Fender tops barely rise above the front lid, so the set-down lid between tall fenders is hard to see.
- major: Rear wing: Seen from the side the wing is small, low and thin. It barely clears the roof line and is much smaller than the towering RS wing in the photos. The uprights meet the underside of the wing, so they do not read as swan necks over the top, and the upper flap is not visible.
- minor: Exhausts / rear underside: The twin exhaust tips hang down below the rear bumper on a separate dark lower block. A flat dark slab sticks out behind the rear wheel at sill height in the side view. Both look loose rather than built into a diffuser.
- minor: Arch exits and rear quarter intakes: The black areas behind each wheel are flat rectangles stuck on the body, and the quarter intakes are thin slanted slashes. Neither has the sculpted depth seen in the photos.
- minor: Front fender vents / front lid vents: The front lid vents look like raised scoops rather than the recessed exits on the real car. The fender-top slats are small and hard to read at game distance.
- minor: Mirrors: The mirrors are bright orange-red blocks that stand out from the body colour, and in the front view they sit loosely out from the A-pillars.
- minor: Front wheel arch: There is a large gap above the front tyre compared with the rear, so the car looks raised at the front in profile.

**Gemini** (gemini-3.8-flash): fix first, 3/10. While v3 attempts to add key details like hood vents and a rear wing, the core proportions fundamentally fail to represent a 911 GT3 RS. The silhouette is shaped like a flat wedge mid-engine sports car rather than a rear-engine 911, and the body exhibits lumpy surfacing and blocky intake geometry that require major remodeling.
- major: Front nose and fenders: The nose is excessively low, flattened, and stretched forward like a wedge, completely missing the iconic upright 911 front profile and raised fender crests.
- major: Cabin and roofline: The greenhouse lacks the distinctive 911 teardrop flyline; the windshield rake is too shallow and the roof abruptly drops into a flat rear deck rather than tapering smoothly into a rear-engine fastback.
- major: Headlights: Headlamps are swept horizontally back along the fenders instead of standing upright in distinct raised fender buckets typical of the 992.
- major: Rear fascia and deck: The rear terminates in an elongated, flat vertical Kamm tail with a simple straight light bar, failing to capture the round, muscular rear overhang and diffuser architecture of the real car.
- major: Front bumper intake: The central and outer bumper intakes are crude, boxy cutouts with uneven, faceted walls and lumpy geometry.
- minor: Body surfacing: Noticeable waviness, pinching, and uneven reflections along the front hood depression, fender tops, and rear quarter panels.
- minor: Rear wing assembly: The wing plane is overly thick and flat, and the swan-neck uprights are chunky and positioned too far back over the trailing edge.
- minor: Side mirrors: Mirrors are tiny, blocky, and poorly integrated onto crude stalks rather than matching the aerodynamic aero-bridges of the 992.

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the general idea of a GT3 RS, but the proportions—especially the front fenders, roofline, and rear hips—are off, making it look puffy and less dynamic. The wing and wheels are too blocky and lack detail, and the side windows don't taper enough. Refine these areas to better match the real car's sharp, athletic look before release.
- major: Front fenders and headlamps: Fender tops are too rounded and bulbous, and the headlamps are set too high and far apart, losing the signature upright oval look and making the front look puffy.
- major: Side windows and roofline: The side windows do not taper enough toward the rear and the roofline is too flat, missing the teardrop narrowing and signature 911 flow.
- major: Rear hips and arches: Rear fenders are not wide or pronounced enough, and the arches are too smooth and lack the sharp definition of the real car.
- major: Rear wing: The swan-neck wing is too thick and blocky, with crude supports and an oversized, flat look that lacks the real car's aerodynamic shape and detail.
- minor: Front splitter and lower intakes: The lower front intakes and splitter are overly simplified and lack the crisp, aggressive shapes of the reference car.
- minor: Wheels: Wheels are missing the deep dish and concave profile, and the spokes are too thick and simple for a centre-lock racing wheel.
- minor: Rear light bar: The rear light bar is too thick and not sharply defined, making the rear look soft and less high-tech than intended.
