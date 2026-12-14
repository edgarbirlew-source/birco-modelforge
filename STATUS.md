# STATUS.md: ModelForge snapshot (2026-12-13, about 10:05 AM UTC)

## State
- Drive work orders 1-19 were read, except PDF 16. The unbuilt list is `docs/UNBUILT_WORK_ORDERS.md`.
- December GPU spend is $15.32. Cap $100, hard stop $95. The RunPod balance is below zero, so no further pod will start. Nothing is approved. Cohen and Comet stay untouched.
- PDF 19 room types, PDF 17's 37 materials, and every PDF 15 period set now have models. PDF 18's remaining rows are motion clips, not meshes.

## In flight
- Nothing. The warehouse retry `20261213T093537Z-55ddff` found no GPU. Further meshes are blocked until the RunPod balance is above zero.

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
- Industrial Robot Arm `e9b6f0`, GPU $0.0739, needs correction 5/4/6. Wheeled Inspection Robot `3555cd`, GPU $0.0602, needs correction 5/4/8. Kit `bk-robots`. Attempt `e2bcb0` ($0.2614) did not reach the app.
- Compact Crewed Spacecraft `e3a50c`, GPU $0.0964, review incomplete 7/6/9. Cargo Lander `889792`, GPU $0.039, needs correction 7/5/8. Kit `bk-spacecraft`.
- Futuristic Ground Car `a52b80`, GPU $0.0435, needs correction 6/4/8. Futuristic Cargo Hauler `dedf34`, GPU $0.0512, needs correction 5/5/8. Kit `bk-futuristic-vehicles`.
- Orbital Space Station `a237f4`, GPU $0.0405, needs correction 4/4/8. Ring Space Station `9ad849`, GPU $0.063, needs correction 5/4/8. Kit `bk-space-stations`.
- Futuristic Glass Pavilion `c5b4b7`, GPU $0.1038, needs correction 3/4/4. Futuristic Glass Tower `bc22b2`, GPU $0.0763, needs correction 4/4/8. Kit `bk-futuristic-buildings`.
- Server Rack Cabinet `90e5f1`, GPU $0.1203, needs correction 5/3/4. Desktop Workstation `0a213c`, GPU $0.2488, needs correction 5/4/5. Kit `bk-technology`.
- Street Name Sign `88c3fb`, GPU $0.1361, needs correction 2/3/2. Directional Arrow Sign `adec89`, GPU $0.0953, needs correction 7/5/8. Kit `bk-road-signs`. Attempts `7d8bf4` ($0.0662) and `747998` ($0.2887) did not reach the app.
- Parking Sign `ffd4d3`, GPU $0.0437, needs correction 4/4/6. Hanging Storefront Sign `e7fc53`, GPU $0.0993, needs correction 5/6/6. Kit `bk-shop-signs`. Attempt `c713b8` ($0.0751) did not reach the app.
- Roadside Billboard `8f5e4c`, GPU $0.0973, needs correction 7/5/6. Attempt `8db632` ($0.5118) did not reach the app.
- Building Number Plaque `c86448`, GPU $0.0607, needs correction 3/4/4. Reduced to 300,000 faces.
- Wayfinding Sign `f61857`, GPU $0.0632, needs correction 3/4/6. Reduced to 300,000 faces. The saved mesh is a short post, not the 2.2 m pole in the instruction. It is in the app. No retry for that.
- Wayfinding Directory Kiosk `5ce501`, GPU $0.086, needs correction 5/4/6. Reduced to 300,000 faces. Kit `bk-wayfinding-signs`.
- Safety Warning Sign `f58baf`, GPU $0.0533, needs correction 7/5/6. Saved mesh 233,984 faces. Attempt `dbc55f` ($0.2853) never got a pod.
- A-Frame Floor Sign `6609fd`, GPU $0.0619, needs correction 5/4/6. Reduced to 300,000 faces. Attempt `bd172c` ($0.0715) failed the texture-tool install. Kit `bk-safety-signs`.
- Construction Warning Sign `d4dba7`, GPU $0.059, needs correction 7/4/8. Saved mesh 233,584 faces.
- Sawhorse Barricade `cfebfc`, GPU $0.0777, needs correction 7/6/6. Reduced to 300,000 faces. Kit `bk-construction-signs`.
- GPU attempts that did not reach the app: proscenium `77b911` ($0.1782), sofa `d81c5f` ($0.0304), diner booth `0883b8` ($0.0177), ground sloth `a0f845` ($0.0392), robot arm `5db9e5` ($0.0209), wheeled robot `e2bcb0` ($0.2614). Each of those was retried and the retry is in the app. Android `bdc6c3` ($0.0339) and `8aba25` ($0.0384) both failed the weight load. Outcrop `b3b63c` ($0.0533) and `4d2f59` ($0.1166) both failed before a mesh. Safety sign `dbc55f` ($0.2853) waited 90 minutes and the pod never became ready. Its retry `f58baf` is in the app. A-frame `bd172c` ($0.0715) failed the texture-tool install. Its retry `6609fd` is in the app. Warehouse aisle sign `3295c3` ($0.3345) hung while loading the shape model and hit the 90 minute cap. Retry `55ddff` found no GPU and added no cost. No third try on the androids, the outcrop, or the warehouse sign.

## Next
- Stopped. RunPod will not start a pod while its balance is below zero. Warehouse labels, a second billboard, a second building-number plate, and PDFs 12 through 01 are still unbuilt. Androids and the alien outcrop stay unbuilt after two failed fetches each.
