"""Published size lookup (year / make / model -> spec). This is the ONLY car-specific data in recon.g9 (rule R7):
everything else (cut-outs, cameras, shape, paint, gates) runs unchanged on any customer's car.

Size comes from here, never from the photos (locked rule 1). Inches.
"""
SPECS = {
    # Owner-locked GT40 Mk I numbers (issue #65 rule 1, #76). Tyres: Superformance published sizes (front 10.5x23x15,
    # rear 14x27x15, hillbankusa.com Superformance GT40 spec sheet), used for the wheels and the camera solve.
    ('superformance', 'gt40 mk i'): dict(
        length=164.5, width=70.0, height=40.5, wheelbase=95.0, track_f=57.5, track_r=58.5,
        tyre_f=dict(diameter=23.0, width=10.5, rim=15.0), tyre_r=dict(diameter=27.0, width=14.0, rim=15.0),
        published_check=dict(
            source='https://www.hillbankusa.com/models/gt40/50th%20anniversary (Superformance GT40 spec sheet)',
            length=163.0, width_over_scoops=70.5, height=40.5, wheelbase=95.0, track_f=56.0, track_r=59.0,
            note='superformance.com renders its spec page with JavaScript (no numbers readable); conceptcarz lists '
                 'L 188.2 / W 82.7 / WB 108.98 in for a "2009 Superformance GT40 Mk1", which are not plausible for a '
                 'GT40 body (a unit-conversion error on that site) and are ignored'),
    ),
}


def lookup(make, model):
    return dict(SPECS[(make.lower(), model.lower())])


def check(spec):
    """Spec vs the published figures: flag every difference over 1 %."""
    pc = spec.get('published_check') or {}; out = []
    for k, pk in (('length', 'length'), ('width', 'width_over_scoops'), ('height', 'height'), ('wheelbase', 'wheelbase'),
                  ('track_f', 'track_f'), ('track_r', 'track_r')):
        if pk not in pc: continue
        a, b = spec[k], pc[pk]; d = 100 * (b - a) / a
        out.append(dict(item=k, spec=a, published=b, diff_pct=round(d, 2), flag=abs(d) > 1.0))
    return out
