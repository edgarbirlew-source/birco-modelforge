# STATUS.md: ModelForge snapshot (2026-12-12, about 2:00 AM UTC)

## State
- Drive work orders 1-19 were read, except PDF 16. The unbuilt list is `docs/UNBUILT_WORK_ORDERS.md`.
- December GPU spend is $11.23 after the failed robot attempt. Cap $100, hard stop $95. One GPU job at a time. Nothing is approved. Cohen and Comet stay untouched.
- PDF 19 room types, PDF 17's 37 materials, and every PDF 15 period set now have models. PDF 18's remaining rows are motion clips, not meshes.

## In flight
- PDF 14 robot arm retry `20261212T015459Z-e9b6f0`. 300,000 faces requested. On the GPU path. Attempt `5db9e5` ($0.0209) did not save a mesh.

## Already reached this resume
- Bank vault `8eaf31` and kit `bk-bank`. Workbench `41ea05`, pallet rack `74d539`, kit `bk-factory`. Pew `a75fe8`, altar `406ba6`, kit `bk-church`. Theater seats `511006`, proscenium `fb5438`, kit `bk-theater`. Wine rack `dcd4c5`, sofa `9e7bbe`, kit `bk-residential`. Power loom `ad6437` replaces failed `e79027`.
- Ancient Greek Temple Portico `fbe92d`, GPU $0.089, needs correction 4/4/5. Roman Chariot `61b1ab`, GPU $0.2083. Kit `bk-ancient`.
- Roadside Diner `4068cf`, GPU $0.0468. Chrome Diner Booth `a6cd52`, GPU $0.0354. Kit `bk-twentieth-century`. Booth attempt `0883b8` ($0.0177) did not reach the app.
- Woolly Mammoth `2020ff`, GPU $0.1491. Saber-Toothed Cat `a8a168`, GPU $0.0969. Kit `bk-prehistoric`.
- Green-Grey Dragon `788211`, GPU $0.0573, needs correction 6/6/8. White Unicorn `8a6263`, GPU $0.0592, needs correction 5/4/9. Kit `bk-mythical`.
- Tawny Griffin `853d2f`, GPU $0.0608, needs correction 4/4/6. Grey Hippogriff `60f2f2`, GPU $0.3452. Kit `bk-griffin`.
- Woolly Rhinoceros `09c279`, GPU $0.1973, needs correction 4/4/5. Giant Ground Sloth `9c57ae`, GPU $0.0478. Kit `bk-ice-age`. Sloth attempt `a0f845` ($0.0392) did not reach the app.
- Chimera `b3f004`, GPU $0.0554, needs correction 5/4/8. Cerberus `8a6007`, GPU $0.0669, needs correction 5/4/8. Kit `bk-mythical-beasts`.
- Fantasy Elf `c3d7ff`, GPU $0.0626, needs correction 5/4/5. Fantasy Dwarf `b9ec00`, GPU $0.0674, needs correction 6/5/5. Kit `bk-fantasy-humanoids`.
- Castle Gatehouse `404fed`, GPU $0.0721, needs correction 4/4/6. Stone Castle Keep `5e3cde`, GPU $0.0406, needs correction 4/4/5. Kit `bk-castle`.
- Crystal Wizard Staff `abf48c`, GPU $0.0656, needs correction 6/6/8. Iron-Banded Treasure Chest `af4bbb`, GPU $0.1025, needs correction 6/5/9. Kit `bk-magical-props`.
- GPU attempts that did not reach the app: proscenium `77b911` ($0.1782, texture-weight download), sofa `d81c5f` ($0.0304, texture-tool install), diner booth `0883b8` ($0.0177, texture-tool install), ground sloth `a0f845` ($0.0392, texture-tool install), robot arm `5db9e5` ($0.0209, texture-tool install). The first four retries are in the app. The robot retry is in flight.

## Next
- Finish the robot arm, then a second robot and its kit, then the rest of PDF 14.
