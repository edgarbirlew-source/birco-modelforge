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

## RPM loops, pitch, crossfade and one-shots (Edgar 2026-11-29)

Edgar asked for a loop-based engine: each steady engine speed is a seamless loop, live rpm drives pitch, neighbouring loops
crossfade, and quick blips and lift-off crackle are separate one-shots. Gemini does the listening.

- **Gemini listens** (`host/sound-listen.mjs`): the clip's audio goes to Gemini (key stays on Railway) from the Sounds page
  ("Have Gemini listen", `POST /api/sounds/listen`) or from the `sound-listen` workflow (`tools/sound/listen.mjs`, results on the
  `sound-listens` branch). Gemini returns segments (idle, steady, blip, crackle, pull_away, noise), loop candidates, the pulse
  timing and what is not the engine. Its JSON is range-checked (`cleanHints`) and never trusted blindly.
- **Loops are locked on the waveform**: `buildSoundSet(..., { hints })` cuts each loop at Gemini's marks, then moves the end
  (within one engine cycle) to where the waveform matches the start and crossfades a quarter cycle (15-60 ms). The rpm of each loop
  comes from the pulse count; if Gemini heard a different rpm the notes say so. Gemini's noise marks keep those stretches out.
- **Player** (`SampleEngine`, same in car-game `src/engine_samples.js`): each loop plays at rpm / loop rpm, held to
  1/maxStretch .. maxStretch (`engine.maxStretch`, default 1.5); loops crossfade with equal power on a log-rpm scale.
  `engine.coveredRpm` says how far the recording reaches. A recorded-only set (`engine.handoff: false`) holds its pitch above
  that; other sets hand the top end to the coded voice.
- **One-shots** have a `kind`: `blip` (rev_N.wav; old sets: every one-shot), `crackle` (crackle_N.wav), `pull_away`
  (pullaway_N.wav). `trigger(kind)` plays one (taking turns between clips); during a blip or pull-away the loops dip, since the
  clip has its own idle in it. The game triggers a blip on a throttle stab while stopped, crackle on lift-off from high revs,
  pull-away when a stopped car moves off on full throttle.
- To cover the whole rev range the car must be recorded held at about 2,000, 3,500 and 4,500 rpm: no amount of stretching an
  idle makes a believable 4,000 rpm (Edgar: "sounds like it's blowing bubbles").

### Voices under the engine (comet63_v3)
Gemini called the Comet idle clean, but Edgar heard crowd talk under the v2 idle loop. `devoice(x, sr, {from, to})` in
`mf-sound.mjs` (CLI: `make_engine_sound.mjs --devoice 0-12`) splits the spectrogram with median filters: exhaust pulses are
vertical, voices are horizontal. Above about 210 Hz only the vertical part is kept; the engine's low rumble is untouched.
Use it only over idle or held-rpm stretches: a blip's rising pitch is a slanted line and would be thinned.

## Audio.com (Edgar 2026-11-29)
The Sounds page can take a clip straight from the owner's audio.com library. **Connect Audio.com** signs in once (OAuth 2.1 +
PKCE, scope `public`); the token stays on the server in `MF_AUDIOCOM_DIR` (default `/data/audiocom`). ModelForge registers
itself with audio.com (dynamic client registration), or uses `AUDIO_COM_CLIENT_ID` / `AUDIO_COM_CLIENT_SECRET` from Railway
when they are set (redirect URL `https://<host>/api/audiocom/callback`). **Show my audio** lists `/v1/audio/list`; **Use**
downloads that audio's `play.url` (audio.com hosts only) through `/api/audiocom/audio` and runs the normal sound maker on it.
Code: `host/audiocom.mjs`; API reference: audio.com Public API (OpenAPI 3.0).
