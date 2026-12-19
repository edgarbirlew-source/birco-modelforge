# Trunk lid and rear bumper lines: Track Pony GT and Widebody Pony

Research done 2026-11-29 after Edgar said the trunk lines on all the cars are wrong.

## What the reference photos show

Sources are Edgar's own sheets: `pony_v2/refs_2026-11-29/trackgt_gtd_sheet.jpg` (2025 Mustang GTD) and `widebody_snake_r_sheet.jpg` (the red car). The close crops are `gtd_rear34.jpg` and `wb_rear34.jpg` in this folder.

1. **The trunk lid is not just the flat deck.** It runs back over the deck, then turns down the rear face between the tail lamps.
   - GTD crop: the black centre panel with the hex mesh and the GTD badge is part of the lid.
   - Red car crop: the red panel with the small badge between the lamps is part of the lid.
2. **The side shut lines come down the rear corners onto the tops of the tail lamps.**
   - GTD crop, right side: the line on the deck runs back, drops down the corner and meets the lamp at its top.
   - The lamps sit in the line, so the lid's side edges run around or through the lamp housings.
3. **The lid's bottom edge is the top of the rear bumper cover, just below the lamps.**
   - That line runs across the whole rear, under both lamps, and wraps around the corners toward the rear wheel arches. The GTD crop shows it continuing outboard below the right lamp.
   - The bumper cover below it carries the plate.
4. **The mf23 seam was wrong.** It closed across the rear face at z 0.905, above the lamps, so the lid stopped short of the bumper.

## What the text sources say (no shut-line geometry in any of them)

- [Mustang7G "Trunk seam?" thread](https://www.mustang7g.com/forums/threads/trunk-seam.159250/): an owner says that on spoiler cars the lid is "two pieces, with the main lid and the extension". This is unverified.
- [Mustang7G "Black rear decklid" thread](https://www.mustang7g.com/forums/threads/black-rear-decklid.156576/page-2): mentions "the massive cut line breaks up the trunk lid itself" and "the black around the tail lamps".
- [The Autopian on the GTD](https://www.theautopian.com/the-ridiculous-engineering-that-turned-a-regular-ford-mustang-into-an-815-horsepower-track-monster-called-the-gtd/): "the GTD gets a 'tech panel' instead of a trunk lid", and the wing is bolted to the roof structure under the carbon rear quarters, not to the lid.
- Aftermarket replacement lids ([FFP](https://ffperformance.co/product/maz-2024-2026-ford-mustang-s650-carbon-fiber-trunk-with-ducktail/), [Anderson GTD-style](https://www.americanmuscle.com/anderson-composites-mustang-type-gtd-decklid-double-sided-carbon-fiber-ac-tl24fdmu-gtd-ds.html)) are sold as one piece that matches the factory outer shape. No line positions are given.

None of the text gives exact line positions, so the layout comes from the photos. The one open question is whether the lamps move with the lid or stay on the quarter panels. Neither sheet shows the lid open, so a photo of a real S650 or GTD with the trunk open would settle it.

## Planned layout on both ponies (car frame: z up from the ground)

| Line | Where it runs |
|---|---|
| Lid front | Across the deck behind the rear glass, as before (u 4.27) |
| Lid sides | Back along the deck at about ±0.60 m, then down the rear corners onto the top of each lamp (lamps at x 0.46 to 0.76, z 0.75 to 0.88), and continuing below the lamp |
| Lid bottom / bumper top | One groove across the rear at z 0.72, about 3 cm under the lamps, wrapping around the corners toward the rear wheel arches |
| Build method | Real grooves cut into the paint, about 5.5 mm wide and 12 mm deep with a near-black floor. The old tube on the paint is removed. |

## Built (mf24)

Both cars were rebuilt to this layout. Workbench close-ups are in `pony_v2/mf24/`. The dark band on the Track GT's deck in the third close-up is the wing's shadow, not a part.
