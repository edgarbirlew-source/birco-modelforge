# Pilot animals (Master Animal Library lane 7): researched sizes, anatomy and build words (2026-11-29)

Validation set of 14 animals for the Master Animal Asset Library work order (Edgar 2026-11-29 15:18Z).
Pipeline = creatures v2 (see recon/creatures_v2/SPECS.md): app words build (Gemini looks the species up online and
draws front/side/back views) -> Hunyuan3D-2mv on our RunPod route -> finish.py (strays, paint fill, eyeballs) ->
colour pass -> mouth.py (jaw, teeth, tongue, nostrils) -> Rig it (body-plan templates from the rigs lane) ->
skin_detail.py -> close-up 6-view check -> release-review (2 of 3 agree) -> library.
Raw Hunyuan meshes are shape references only and are never listed.

Sizes are commonly published adult figures (not measured); where sources differ the range is listed and the build uses
the middle. Sources: Britannica species pages, Smithsonian National Zoo animal pages, San Diego Zoo Wildlife Alliance
fact pages, Wikipedia species pages (anatomy sections). Skull and dentition notes from the same pages.

| Id | Subject | Size used | Anatomy that must read | Teeth / mouth | Rig plan |
|---|---|---|---|---|---|
| lion | African lion, adult male | head+body 2.0 m (1.7-2.5) + tail 1.0 m; 1.2 m at shoulder | full dark-edged mane, tail tuft, round ears, deep chest, big paws, retractile claws hidden | 4 long canines, carnassials, rough tongue | quadruped |
| gorilla | Western lowland gorilla silverback | 1.7 m standing; on all fours ~1.3 m at shoulder, 1.5 m long | sagittal crest, heavy brow ridge, broad flat nose with big nostrils, silver saddle, knuckle-walking, long arms | big canines | primate |
| orangutan | Bornean orangutan, flanged male | 1.37 m standing, arm span 2.2 m | cheek flanges, throat sac, long shaggy red-orange hair, very long arms, hook-like hands and feet | blunt teeth, small canines | primate |
| black_bear | American black bear | reuse lib cr2_black_bear_v4 (1.7 m) | (done; look review pending) | canines | quadruped |
| wolf | Gray wolf, adult | head+body 1.3 m (1.0-1.6) + tail 0.45 m; 0.8 m at shoulder | long legs, narrow chest, pointed ears, grizzled grey/tan/cream coat, bushy straight tail | 42 teeth, long canines | quadruped |
| giraffe | Giraffe (reticulated), adult male | 5.5 m to ossicone tips; 3.3 m at shoulder; body ~4.5 m long | two skin-covered ossicones, liver-brown patches with cream lines, sloping back, long legs, tufted tail | no upper incisors, long dark tongue | quadruped (long neck) |
| zebra | Plains zebra | head+body 2.3 m + tail 0.5 m; 1.3 m at shoulder | black and white stripes incl. legs and face, upright mane, hooves | horse teeth, browse mouth | quadruped (hooved) |
| beaver | North American beaver | body 0.8 m + flat tail 0.3 m; ~0.35 m tall | orange incisors, flat scaly paddle tail, webbed hind feet, small ears, dense brown fur | 2+2 big orange incisors | quadruped (small) |
| elephant | African savanna elephant bull | 3.2 m at shoulder; 6.0 m trunk tip to tail | big ears shaped like Africa, two tusks, wrinkled grey hide, two-finger trunk tip, pillar legs | tusks, molars, tongue | quadruped + trunk |
| crocodile | Nile crocodile | 4.5 m long (3.5-5) ; 0.5 m tall | sprawled legs, bony back scutes in rows, tail crest, eyes and nostrils on top of the head, 4th lower tooth shows when closed | 64-68 conical teeth | reptile sprawl |
| eagle | Bald eagle | 0.9 m long, wingspan 2.0 m | white head and tail, dark brown body, big yellow hooked beak, yellow feet with black talons, fingered primary feathers | beak (no teeth) | bird |
| dolphin | Common bottlenose dolphin | 2.8 m long (2-4) | short beak, melon, curved dorsal fin, flippers, flukes, blowhole, grey countershading | 80-100 conical teeth | marine mammal |
| snake | Eastern diamondback rattlesnake (Georgia native) | 1.8 m long (1.2-2.1) | broad triangular head, diamond pattern, rattle, heat pits, vertical pupils, forked tongue | hinged fangs | snake |
| raccoon | Common raccoon (wild animal; Recon the Raccoon character assets are separate and untouched) | head+body 0.6 m + ringed tail 0.3 m; 0.3 m at shoulder | black mask, ringed tail, hand-like front paws, grey grizzled coat | 40 teeth, canines | quadruped (small) |

All builds: "standing on all four legs, head forward" style neutral pose (mouth closed) so the mouth tool cuts the lip
line and Rig it gets a clean rest pose.

## Status: PAUSED 2026-11-29 15:45Z (Edgar: hold the mass asset library until his credits reset Wed 2026-12-02)
- Done: specs above; 13 words builds dispatched 15:25Z (app-builds runs 46278373498..46278420525). Run 46278404994 was
  building the first batch (up to 6) on RunPod when the pause came; the rest stay queued in the app and the hourly
  app-builds schedule builds them (about $0.15 each, GPU month was $9.81 of $40 before).
- Nothing finished, rigged, reviewed or listed yet. No library or Workbench entries.
- First on resume: fetch mf-gen-jobs, find jobs app_20261129T152*/out_gpu/textured.glb for the 13 names, look at each
  build's input_seen_*.png and a 6-view render (recon/elk_v2/render.py runs under `pip install bpy==5.1.2`), then
  finish.py -> colour pass -> mouth.py -> Rig it (rigs lane templates) -> skin_detail.py -> release-review -> library.
  Send each unrigged finished path to the rigs lane first. Fill docs/animals/targets.json (PR #470) pilot flags:
  snake = eastern diamondback rattlesnake, bear = black bear (cr2_black_bear_v4).
