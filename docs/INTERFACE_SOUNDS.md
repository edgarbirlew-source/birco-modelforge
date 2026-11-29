# Interface sound effects viability

Work order 16 includes interface one-shots. ModelForge already has a browser
Sounds page and a 48 kHz PCM WAV writer for vehicle recordings. The built-in
audio inventory has one vehicle family, the 1963 Mercury Comet. Its next useful
revision requires new held-RPM recordings for review. The other audio work
order categories have no registered sounds in the built-in inventory.

Interface cues can be synthesized on CPU with the existing WAV writer. The first
prototype uses original oscillators and envelopes, with no recordings or
third-party assets. An in-place Sounds page preview gives the owner direct
access to each one-shot. WAV masters and Ogg Vorbis copies cover editing and
compressed delivery. Stable event names can be linked by downstream
integrators after approval. This prototype uses local Node.js and FFmpeg.

The candidate files accompany the prototype on the PR branch. Public rights
review, game integration, in-game mix validation, live deployment and independent
review remain pending. See [asset source and licence records](ASSET_RECORDS.md).

Work order: https://drive.google.com/file/d/1V8Ez1vxziodsdBmrHAcJrv7MI_e9ZH9M/view

## Candidate library

Open **Sounds → Interface sounds** to play the three cues and download the
WAV master or Ogg delivery copy. Each cue is a mono 48 kHz one-shot. The
manifest records the intended event, SHA-256 hashes, file sizes, sample peak
in dBFS and root-mean-square level in dBFS for each WAV master. RMS is
reported over each entire cue. Integrated LUFS was not measured.

| Stable ID | Compatible event | Intent |
|---|---|---|
| `sfx-ui-confirm` | `ui.confirm` | Rising two-note cue for successful selection or save |
| `sfx-ui-warning` | `ui.warning` | Two lower, downward cues for a blocked action |
| `sfx-ui-dismiss` | `ui.dismiss` | Single downward cue for closing or cancelling |

The procedural recipe defines original, synthetic sounds. Third-party source
assets and licenses are inapplicable. Owner rights clearance remains pending.
There are zero new service charges. Local synthesis and encoding use CPU.

Run `node tools/sound/make_interface_sounds.mjs <new-output-directory>` with
FFmpeg and libvorbis available. Regenerate into a separate directory so
existing version files stay immutable. WAV and Ogg files matched byte for
byte on two builds with Node.js 24.22.3 and FFmpeg 7.1.5.
