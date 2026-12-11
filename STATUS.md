# STATUS.md: ModelForge snapshot (2026-12-11, about 4:40 AM UTC)

## State
- Edgar 2026-12-10: resume PDF work. Cohen (v1/v2/v3) and Comet stay untouched. Nothing is approved by this session.
- GPU December spend on `mf-gen-jobs` was $8.28 before this work. After three finished GPU builds it is $8.48. Cap $100, hard stop $95. One GPU job at a time.
- `/healthz` returned 200. This session cannot sign in (Railway does not return the site password), so kits were confirmed by the app's kit job, not by a browser open.

## Reached ModelForge
- PDF 19 Bank, item 2, Bank Vault Door `20261211T023223Z-8eaf31`. 300,000 faces. GPU $0.0978. sha256 `14593e8a…4131`. Gate: needs correction (5/5/6). [review](https://github.com/edgarbirlew-source/birco-modelforge/blob/release-reviews/reviews/20261211T030728Z-app-builds-48698698264/summary.md)
- Bank kit `bk-bank` (teller `608ed6` + vault). https://modelforge-web-production.up.railway.app/models/?m=kit-bk-bank
- PDF 19 Factory, item 1, Industrial Workbench `20261211T032040Z-41ea05`. GPU $0.0553. sha256 `fc6463c5…88ea`. Gate: needs correction (4/4/6). [review](https://github.com/edgarbirlew-source/birco-modelforge/blob/release-reviews/reviews/20261211T034437Z-app-builds-48704889546/summary.md)
- PDF 19 Factory, item 2, Pallet Rack Bay `20261211T035608Z-74d539`. GPU $0.0465. sha256 `fc2da5b0…5853`. Perceptifx passed. Gate: needs correction (Claude 4, Gemini 4, OpenAI 8). [review](https://github.com/edgarbirlew-source/birco-modelforge/blob/release-reviews/reviews/20261211T041929Z-app-builds-48709304423/summary.md)
- Factory kit `bk-factory` (workbench + pallet rack). https://modelforge-web-production.up.railway.app/models/?m=kit-bk-factory

## In flight
- PDF 19 Church, item 1, wooden pew `20261211T043139Z-a75fe8`. On the GPU (app-builds run 48714006179). Not in the app yet.

## Still to build
- Church altar, then the Church kit. Theater seating row and proscenium, then the kit. Residential wine cellar and home-theater sofa, then the kit.
- PDF 15 cast-iron power loom replacement for failed `e79027` (same instruction, new build).
- PDF 16 not touched. Adult Man `3f5c3c` was replaced by Athletic Man `ed2717` (same instruction, done). Do not re-dispatch `28466a` or `11b793`.
