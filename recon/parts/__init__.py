"""Reusable vehicle parts library (G5): parts built from a vehicle's own surface and measurements.

Every builder takes the vehicle's parametric body surface (any object with eval(s, u) -> (..., 3) inches and a
normals function) and/or its measurements (wheel specs, cabin stations), so any customer car gets the same parts
scaled to its own numbers:

  surface   openings with rolled edges and real depth (windows, lamp buckets, intakes, vents), glass and seal
            panels that sit in those openings, panel-gap grooves, inward offset skins (panel thickness)
  glazing   windshield / side / rear glass with rubber seals, glass-to-glass clearance check
  lamps     headlamp, driving lamp, tail / brake / turn lamp assemblies (housing, reflector, bulb, lens, cover)
  running   brake discs, calipers, uprights, wishbones, coil-over springs and shocks, half shafts
  cabin     seats, dash with gauges, steering wheel, shifter, roll bar (clipped to the cabin with a set clearance)
  underbody transaxle, exhaust routing and tips
All parts are closed solids (manifold3d) in inches, x forward, y left, z up.
"""
