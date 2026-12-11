# STATUS.md: ModelForge snapshot (2026-12-11, about 7:45 AM UTC)

## State
- Resume is in progress. Cohen and Comet are untouched. This session approves nothing.
- December GPU spend was $8.28 before this work and is $8.85 after the builds below, including one failed proscenium attempt. Cap $100, hard stop $95. One GPU job at a time.
- `/healthz` was 200. Kits are confirmed by the app. This session cannot sign in.

## Reached ModelForge
- Bank Vault Door `20261211T023223Z-8eaf31`, GPU $0.0978, needs correction 5/5/6. Kit `bk-bank`: https://modelforge-web-production.up.railway.app/models/?m=kit-bk-bank
- Industrial Workbench `20261211T032040Z-41ea05`, GPU $0.0553, needs correction 4/4/6. Pallet Rack Bay `20261211T035608Z-74d539`, GPU $0.0465, needs correction 4/4/8. Kit `bk-factory`: https://modelforge-web-production.up.railway.app/models/?m=kit-bk-factory
- Church Pew `20261211T043139Z-a75fe8`, GPU $0.0666, needs correction 4/4/6. Church Altar Platform `20261211T050912Z-406ba6`, GPU $0.0716, needs correction 4/4/6. Kit `bk-church`: https://modelforge-web-production.up.railway.app/models/?m=kit-bk-church
- Theater Seat Row `20261211T054838Z-511006`, GPU $0.0508, 300,000 faces. Review was started by the build. Not approved.

## Blocked, then retried
- Theater Stage Proscenium `20261211T061531Z-77b911` did not reach the app. The shape was made, then the texture-weight download from Hugging Face stopped (`ChunkedEncodingError`, incomplete read). GPU $0.1782. Status failed. Retry `20261211T073746Z-fb5438` is on the GPU (run 48737709933).

## Still to build
- Theater kit after a successful proscenium. Residential wine cellar and home-theater sofa, then the kit.
- PDF 15 power loom replacement for failed `e79027`. PDF 16 is not touched. Do not re-dispatch `28466a` or `11b793`.
