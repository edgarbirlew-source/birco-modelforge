# ModelForge web app (standalone hosting)

The installable ModelForge app: the Generator page (model gallery, parts, paint, export) served from its own
host instead of a claude.ai page, so it can live on a phone homescreen with the ModelForge icon.

- `server.mjs`: Node standard-library server, no dependencies. One owner password (`MF_PASSWORD`), 180-day
  sign-in cookie, 10 wrong tries per 15 minutes per IP. With no password set it serves nothing (fails closed).
  Optional `MF_SECRET` signs cookies; change it to sign everyone out.
- `public/`: the page, `manifest.webmanifest`, icons (`icon.svg` is the source), a service worker that caches
  models and photos after first load, three.js 0.160.0 vendored (MIT, `public/vendor/three/LICENSE`).
- `/` opens `/workbench/` (F-350 Correction Workbench, all candidates, default = latest draft). `/generator/` is the
  Generator gallery. Both are copies of their claude.ai pages (2026-11-05) with a top nav, vendored three.js, binary
  GLB instead of base64 text, and normals computed for meshes that ship without them (otherwise phones render black).
- Models are stored lossless. Meshopt compression was tried and dropped: it broke the pre-quantized TRELLIS.2
  models and the parts edit test. To publish a new candidate, add its GLB to `public/workbench/data/` and an
  `<option>` to the workbench page, then merge to main (Railway redeploys).
- Generate (upload photos, start a job) still runs through Claude; the hosted page says so.
- `npm test` runs `test.mjs`: sign-in, public manifest/icons, refused wrong and forged sign-ins, no path traversal.

Deploy: Railway service with root directory `/host`; `railway.json` sets the health check and sleep when idle.

## Uploads

`/uploads/` lets the owner send photos and files from the phone (up to 200 MB each, with an optional note). Files go to
the Railway volume mounted at `/data` (`MF_UPLOAD_DIR`, default `/data/uploads`), each with a `.meta.json` sidecar.
Uploaded files are only ever served as images, PDF, GLB or a download, never as a page.

A Claude session collects them with the read-only inbox key (`MF_INBOX_KEY`), through a web fetch. Railway only
shows variable names to Claude, so the key is not recorded anywhere else: a session that needs it sets a fresh value
on the `modelforge-web` service (Railway `set-variables`), waits for the redeploy, then uses it:
`GET /api/inbox?key=…` lists uploads; `GET /api/inbox/file?key=…&name=…` downloads one.

## Phone controls

`public/mf-mobile.css` and `public/mf-mobile.js` are shared by the workbench and generator pages. They keep the page
inside the screen (long model names used to stretch it to ~2,800 px), make the viewer tall on phones, and add
turn-left/right (hold), Spin, Reset and Full-screen buttons over the viewer plus a Turn slider under it. A page opts
in by setting `window.__mfView = { camera, controls, baseAspect, reset }`. View presets step the camera back on tall
screens so the whole vehicle fits.
