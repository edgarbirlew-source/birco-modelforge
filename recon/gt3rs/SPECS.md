# Porsche 911 GT3 RS (992, 2023) spec sheet

Edgar sent two photo sheets on 2026-11-29 (`gt3rs_white_3views.jpg`, `gt3rs_black_manthey_3views.jpg`; cropped views in
`photos/`). The photos decide the shape; the published figures below decide the size (rule R1). No badges, no "GT3 RS"
lettering, no crest, no number plates. Gathered 2026-11-29.

| Item | Value | Source |
|---|---|---|
| Length | 4,572 mm | all four sources agree |
| Width without mirrors | 1,900 mm | all four sources agree |
| Width with mirrors | 2,027 mm | all four sources agree |
| Height | 1,322 mm (the wing top is the highest point; roof is about 3 cm lower in Edgar's side photo) | all four sources agree |
| Wheelbase | 2,457 mm | all four sources agree |
| Front track | 1,630 mm (Porsche data sheet); 1,601 mm (CarExpert) | sources disagree: the Porsche figure is used |
| Rear track | 1,582 mm (Porsche data sheet); 1,553 mm (CarExpert) | sources disagree: the Porsche figure is used |
| Ground clearance | 100 mm | CarExpert, Porsche configurator |
| Front wheel / tyre | 10 J x 20, 275/35 ZR 20 (tyre about 700 mm tall) | Porsche data sheet, CarExpert |
| Rear wheel / tyre | 13 J x 21, 335/30 ZR 21 (tyre about 734 mm tall) | Porsche data sheet, CarExpert |
| Kerb weight (DIN) | 1,450 kg | all four sources agree |
| Drag | cd 0.39, frontal area 2.21 m2 | Porsche data sheet |
| Front / rear overhang | 1,014 / 1,101 mm | ESTIMATE: no source found; the 2,115 mm of overhang is split in the ratio seen in Edgar's white side photo |
| Rear wing size | about 1.62 m span, 0.38 m main chord plus upper flap | ESTIMATE from the photos; not published |

## Features taken from the photos (both sheets agree)
- Upright oval LED headlamps on the noses of the raised front fenders, four-point daytime light inside each.
- Front lid set down between the fenders, two large radiator exit vents in its front half.
- Slatted vents on top of each front fender behind the headlamp; open arch exit behind each front wheel.
- Three-opening black lower front with a splitter.
- Slanted intake in each rear quarter behind the door; arch exit behind each rear wheel.
- Swan-neck rear wing: uprights rise from the engine lid and hold the main plane from its top; upper flap; tall end plates.
- Slim full-width rear light bar, louvred engine lid, black lower rear with diffuser, two centre exhausts.
- Centre-lock forged wheels; yellow ceramic brake calipers (white car shows gold-yellow calipers).
- The black car is a Manthey kit car (gold wheels, bigger end plates, rear diffuser fins). The builder follows the standard
  car (white sheet); the Manthey sheet is used for shape only where both agree.

## Colours
Default plain red (Guards Red-style) or white; every colour is selectable in the app. No Gulf scheme (GT40 only).

## Sources
- [CE] https://www.carexpert.com.au/porsche/911/2024/gt3-rs/exterior-and-dimensions
- [CFG] https://configurator.porsche.com/en-WW/model/992850/technical-data
- [PDF] Porsche newsroom technical data sheet, MY 08/2022: https://download.newsroom.porsche.com/dam/jcr:1d390f77-93c3-49c0-89c7-634f5f02b26a/S22_3515_en.pdf
- [UK] https://www.porsche.com/uk/models/911/911-gt3-rs/

## Build
`python3 recon/exotics/exotic_g1.py out.glb --car=gt3rs` (data `gt3rs()` in recon/exotics/cars.py). Side outline check:
`python3 recon/gt3rs/side_overlay.py out.glb recon/gt3rs/photos/w_side.jpg ov.png --wheels=282,329,960,326 --ends=41,1219,418`.
The side photo is a close perspective shot (its wheelbase looks 7% long against its length), so it is lined up on the
bumper ends and the ground; the profile was traced from it with the wheel centres pinned to the real axles.

## Versions
- v1 (2026-11-29): first build. 3-API release review: Claude 4, Gemini 3, OpenAI 6, all "fix first" (cabin a wide box, weak hips, flat lid, boxy end plates).
- v2 (2026-11-29): cabin narrows toward the tail (`gh_inset` as (y, inset) pairs, the 911 teardrop), smoother glass-to-body blend
  (`gh_blend`), wider rear hips, taller front fenders, bigger rear window, cleaner lower intakes, full-span wing with slimmer
  end plates, one continuous light bar, 10-spoke wheels. v1 archived.
- v2 review: Claude 4, Gemini 3, OpenAI 6, still "fix first" (engine lid read as a black hole, swan necks not visible, light bar chrome, flat deck).
- v3 (2026-11-29): side windows run back to -1.16 m so the glass tapers along the roof slope, front lid 2-3 cm lower between
  taller fenders, thicker swan-neck uprights (`post_r`), shallow louvred lid (`louvres.depth`), light bar with a black surround
  (`lamps.bezel`) instead of chrome, bigger rear window. v2 archived.
- v3 review: Claude 4, Gemini 3, OpenAI 6 (small round bug-eye lamps, long low nose, small wing).
- v4 (2026-11-29): bigger upright oval lamps (0.30 x 0.26 m), taller blunter nose, wing chord 0.42 m. v3 archived.
  Edgar 2026-11-29: hand-building won't get the details; next step is a body from his photos (Hunyuan3D jobs
  gt3rs_w34_hy2 and gt3rs_sides_hy2mv on mf-gen-jobs) with these parts fitted on top.
- v5 (2026-11-29): body from Edgar's photo. Hunyuan3D-2 turbo on the white front 3/4 photo (job gt3rs_w34_hy2, free CPU
  runner, 2.5 h), then `photo_build.py mesh.glb gt3rs_v4.glb out.glb`: axes into the builder frame, scaled to the data sheet
  (4.572 x 2.027 with mirrors x 1.292 m), tyre contact patches stretched onto the published axles, light Taubin smoothing,
  blob wheels cut out. Faces are labelled by zone (paint, black lower front/rear and sills, glass above the belt line, the
  dark recess under the ducktail with the red light bar in it). Kit parts on top: wheels and calipers, swan-neck wing,
  diffuser, exhausts, and the oval head lamps with four-point lights moved onto the photo fenders by a per-side plane fit.
  Game copy `dec.py out.glb game.glb 0.38` (94,737 tris), master at 0.6. All gates PASS. v4 archived.
  Known gaps: soft surfaces from the photo mesh, no fender-top vents or rear quarter intakes yet, side window frames not black.
- v5 review: Claude 3, Gemini 2, OpenAI 5 (lumpy photo-scan surface, ragged zone edges); proportions judged right.
- v6 (2026-11-29, Edgar chose "crisp body fitted to photo shape"): the hand-built body's ZT, HW, FB, HC and gh_inset refitted to
  sections of the v5 photo body (rounder nose in plan, nose and lid ~10 cm higher, windscreen foot at 0.95, wider cabin, roof
  sloping from the B-pillar to the tail, lower rear hips). Side outline now follows Edgar's side photo. All gates PASS, 98,123
  tris. v5 archived.
- v6 review: Claude 4, Gemini 3, OpenAI 6 (flat roof into a long deck, faint red-on-red light bar, chrome lamp bowls, loose exhausts).
- v7 (2026-11-29): side glass tapers up to the rear (`dlo_kick`, glass to -1.26), light bar one piece across the car as a dark
  band with a red line (`mirror=False`, `strips`, `kit_mat`), satin black head lamp rings, exhausts at z 0.40 in the black
  rear panel, diffuser flush at z 0.162 with fins hanging below (`fins_down`), ducktail hx 0.66. All gates PASS, 98,433 tris.
- v8 (2026-12-02): Edgar's four circles on v7. Splitter rows that missed the nose are dropped (`keep`) and the lip sits
  4 cm behind the face (`lip`); greenhouse inset 0.215 at the cowl so the A-pillar foot lands inboard of the fender crown,
  `foot_run` 0.6 (softer pillar foot); corner intakes x 0.46-0.72 with flat floors (`straight`); headlamps `style='led992'`
  (`led_oval_lamp`: clear cover over the pocket, LED ring, rounded projector with lit outline, modules above and below,
  every point laid onto the fender along the pocket's rays). Gates all PASS, 99,445 tris. Rear seam cutter (PR #472) tried:
  its boolean leaves folds on this deck (smooth gate), so not applied yet.
