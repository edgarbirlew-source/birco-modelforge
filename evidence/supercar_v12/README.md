# Supercar v12 (2026-11-27)

Edgar on v11: "Still several issues". His close-ups showed torn edges around the windows and wheel arches, a see-through
cabin with a rough window frame, lumpy paint on the doors, cowl and mirror, and scanned wheels (jagged tyre, crumpled spokes).

v12 rebuilds those as clean geometry fitted to the original game car (v8), not a redesign:
- `supercar_v12_before_after.jpg`: v11 vs v12 at the spots Edgar flagged (side window/door, A-pillar/cowl, front arch/wheel) plus whole car and rear.
- `supercar_v12_overlay.jpg`: outline overlay against the original, side 98.6%, front 99.0%, top 98.5% match.
- `ingame_v8_vs_v12.jpg`: local car-game capture, current game car (v8) left, v12 right. Not shipped.

Perceptifx M01, M02, M04, M05 pass (M03/M06/M09 not applicable: no textured paint). Host smoke test passes. 176,838 triangles.
Known: the front fender vent at the top of the front arches keeps the scan's shape; the cowl vent area is dark trim as in the original.
