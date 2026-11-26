# '32 Hot Rod v3: square windshield and mounted mirror (2026-11-26)

Edgar's note on v2: "windshield is not square, side mirror is not attached".

## Windshield

In v2 the windshield glass was picked from columns of the body grid. Those columns drift with the roof lean, so the glass was narrower at the top than at the bottom.

In v3 the windshield is its own part. It is a rectangle with small rounded corners, half width 0.395 m, running from 1.32 m to 1.585 m in height. It sits 4 mm over the body surface inside a chrome frame.

## Mirror

In v2 the mirror head sat on a short stalk about 2 cm off the cab.

In v3 the mirror stands on a foot at the A-pillar base, with an arm up to a round head. The foot, arm and head are welded into one piece.

## Where the change comes from

The change comes from the model only. Every other part is byte-identical to v2.

## Gates

Full results are in integ_summary_v3.txt and integ_v3.json.

- The only new contacts are designed ones: the windshield frame on the paint, the frame around the glass, and the mirror foot on the paint.
- Loose pieces drop from 24 to 23.

## Rollback

v2 is listed in archive.json.
