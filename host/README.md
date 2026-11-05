# ModelForge web app (standalone hosting)

The installable ModelForge app: the Generator page (model gallery, parts, paint, export) served from its own
host instead of a claude.ai page, so it can live on a phone homescreen with the ModelForge icon.

- `server.mjs`: Node standard-library server, no dependencies. One owner password (`MF_PASSWORD`), 180-day
  sign-in cookie, 10 wrong tries per 15 minutes per IP. With no password set it serves nothing (fails closed).
  Optional `MF_SECRET` signs cookies; change it to sign everyone out.
- `public/`: the page, `manifest.webmanifest`, icons (`icon.svg` is the source), a service worker that caches
  models and photos after first load, three.js 0.160.0 vendored (MIT, `public/vendor/three/LICENSE`).
- `public/m/*.glb`: the Generator's models, meshopt-compressed (126 MB to 30 MB) with
  `gltf-transform meshopt --level medium`. Copied from the Generator artifact on 2026-11-05.
- Generate (upload photos, start a job) still runs through Claude; the hosted page says so.
- `npm test` runs `test.mjs`: sign-in, public manifest/icons, refused wrong and forged sign-ins, no path traversal.

Deploy: Railway service with root directory `/host`; `railway.json` sets the health check and sleep when idle.
