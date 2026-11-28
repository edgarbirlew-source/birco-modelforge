# Car sounds (engine sound from the owner's videos)

Edgar 2026-11-28: "We need to be able to add the sound of these vehicles. How do we do that?"

## How it works

1. **Sounds page** (`/sounds/`, tab "Sounds"): choose a video or audio clip of the real car, pick the engine (V8, 6, 4, V-twin,
   single) and optionally the library model it belongs to, then **Make sound**. The browser decodes the clip; the video itself
   is never uploaded. Only the cut engine pieces are saved.
2. **Sound maker** (`host/public/mf-sound.mjs`, the same code in the browser and in `tools/sound/make_engine_sound.mjs`):
   - cleans: 4th-order high-pass at 28 Hz (DC, wind and handling rumble); the engine tone is not touched;
   - follows engine speed: firing frequency (cylinders / 2 per crank turn) by harmonic sum, anchored in the idle range, tracked frame to frame;
   - flags frames with wind or handling (rumble under 50 Hz up, engine band not), talking or music (300 Hz-3.4 kHz share), or no clear engine tone;
   - finds revs: the engine band (60-600 Hz) 6 dB or more over idle; blips under 0.8 s apart are one clip;
   - cuts the steadiest clean idle into a loop: end moved within one engine cycle to where the waveform matches the start,
     then a 60 ms equal-power crossfade (no click). Held higher-rpm stretches (1 s+, within 7 %, louder than idle) become extra loops;
   - writes `manifest.json` (format `modelforge-sound/1`): every piece with its rpm and where in the clip it came from, flagged
     stretches, notes, and `engine.synth` = the game's coded voice used above the recording.
3. **Test drive** on the page: start the engine, hold Gas, or drag the rpm slider. Above the top recorded layer the page
   plays the recording sped up; the game hands over to its coded voice there (the page says so).
4. **Save to this car**: append-only versions under `/data/sounds/<car>/v<n>/` (`host/sounds.mjs`, `/api/sounds`).
   "Use this version" restores an older one. **Approve for the game** (owner only, signed in) records the approval against that
   version's file hashes. Approval is not a ship: a Claude thread copies the approved set into car-game by PR.

Nothing invents engine sound: every layer is cut from the recording. Rpm values for revs are marked as estimates.

## Game contract (car-game)

- Sound set folder: `assets/sounds/<car>/` = `manifest.json` + the WAVs, copied as-is from ModelForge. Only approved sets go there.
- Vehicle field: `sound: 'sounds/<car>/'`. `src/engine_samples.js` loads it on first use; until it arrives the coded voice plays.
- `src/audio.js`: each loop layer plays at rate rpm / layer.rpm (0.6x-2.2x), equal-power crossfades between layers; the coded
  voice is retuned to the recording's idle rpm and fades in between 1.25x and 1.9x the top recorded rpm (`synthMix`).
  Pops, crackles and blow-off still come from the coded voice.
- Level: sets are normalised to -16 dBFS at idle; the game plays them at 0.24 so a recorded idle sits with the coded idles
  (car-game `test/recorded_engine.js` checks within 6 dB, no level jump at the hand-over).

## First set: 1963 Mercury Comet (`host/public/sounds/lib/comet63_v1/`)

From Edgar's parking-lot video (Drive file `1H4b44bQlM5tBDefR6L5Uqd644w0-_5N8`, 21 s, 2026-11-28). V8 assumed (8 cylinders).
Idle about 761 rpm (lumpy), 2.4 s idle loop from 3.1 s, rev clips at 12.6 s (3 blips) and 15.0 s (2 blips), 95 % clean,
wind/handling flagged after 15 s when the camera moves. Only idle is recorded, so above ~1,000-1,450 rpm the game uses its
coded muscle V8. **Not approved, not in the game.** Next recording: see "What to record" on the Sounds page.
