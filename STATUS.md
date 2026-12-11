# STATUS.md: ModelForge snapshot (2026-12-11, about 10:15 AM UTC)

## State
- PDF 19 rooms from the 2026-12-01 outage are built, plus a new PDF 15 power loom. Cohen and Comet were not touched. Nothing was approved.
- December GPU spend was $8.28 before this work and is $9.22 after it. Cap $100, hard stop $95. One GPU job at a time.
- `/healthz` was 200. Kits were confirmed by the app's kit job. This session cannot sign in, so the kits were not opened in a browser.

## Reached ModelForge (all 300,000 faces; all gates need correction)
- Bank Vault Door `20261211T023223Z-8eaf31`, GPU $0.0978, 5/5/6. Kit `bk-bank` with teller `608ed6`: https://modelforge-web-production.up.railway.app/models/?m=kit-bk-bank
- Industrial Workbench `20261211T032040Z-41ea05`, $0.0553, 4/4/6. Pallet Rack Bay `20261211T035608Z-74d539`, $0.0465, 4/4/8. Kit `bk-factory`: https://modelforge-web-production.up.railway.app/models/?m=kit-bk-factory
- Church Pew `20261211T043139Z-a75fe8`, $0.0666, 4/4/6. Church Altar Platform `20261211T050912Z-406ba6`, $0.0716, 4/4/6. Kit `bk-church`: https://modelforge-web-production.up.railway.app/models/?m=kit-bk-church
- Theater Seat Row `20261211T054838Z-511006`, $0.0508, 5/5/6. Theater Stage Proscenium `20261211T073746Z-fb5438`, $0.0827, 5/4/8. Kit `bk-theater`: https://modelforge-web-production.up.railway.app/models/?m=kit-bk-theater
- Wine Cellar Rack `20261211T081233Z-dcd4c5`, $0.0589, 3/3/4. Home Theater Recliner Sofa `20261211T091810Z-9e7bbe`, $0.0581, 5/5/6. Kit `bk-residential`: https://modelforge-web-production.up.railway.app/models/?m=kit-bk-residential
- PDF 15 Cast-Iron Power Loom `20261211T094238Z-ad6437`, $0.1447, 5/4/8. Replaces failed `e79027`. [review](https://github.com/edgarbirlew-source/birco-modelforge/blob/release-reviews/reviews/20261211T100913Z-app-builds-48756786755/summary.md)

## Did not reach the app
- Proscenium `20261211T061531Z-77b911`, GPU $0.1782. Texture weights download from Hugging Face broke (`ChunkedEncodingError`). Retried as `fb5438`.
- Sofa `20261211T084529Z-d81c5f`, GPU $0.0304. The pod died installing the texture tools. Retried as `9e7bbe`.

## Left alone
- PDF 16. Cohen. Comet. `28466a` and `11b793`. Adult Man `3f5c3c` already has Athletic Man `ed2717` (same instruction, done). PDF 18 phase 2 had no queued item list.
