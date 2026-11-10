"""Which photos was a score measured on? A fit to the photos used during development is NOT an independent test.

Labels (attached to every per-photo row and summarised per gate file):
  development            - the photo was used to fit the shape or solve the camera (role "fitted"; owner photos A/B of the
                           F-350 kit; anything fitted).
  development_holdout    - kept out of the shape fit, BUT its camera is solved on that same photo after the freeze and its
                           score has been looked at while choosing between candidates (every GT40 build since G9 was picked
                           partly on the 4 hold-outs). Useful as a check, not independent.
  independent            - only photos in a SEALED set (evidence/independent_sets/<asset>.json) recorded before the
                           candidate was frozen, with file hashes, and not yet "spent". A set is spent the first time its
                           scores are used to change or choose a candidate; after that it counts as development_holdout.
Today no sealed set exists for any asset, so no ModelForge score is independent.

    python -m engine.trust.independence GATES.json [ASSET]      # prints the labelled summary
"""
import os, sys, json, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
TEXT = {'development': 'development photo (fitted) - not an independent test',
        'development_holdout': 'hold-out from the shape fit, but seen during development (camera solved on it, used to choose candidates) - not an independent test',
        'independent': 'sealed independent photo (never used to fit, solve or choose)'}


def sealed(asset):
    p = os.path.join(ROOT, 'evidence', 'independent_sets', f'{asset}.json')
    if not os.path.exists(p): return {}
    s = json.load(open(p))
    return {} if s.get('spent') else {ph['name']: ph for ph in s.get('photos', [])}


def label(role, photo, sealed_set):
    if photo in sealed_set: return 'independent'
    return 'development_holdout' if role in ('holdout', 'hold-out') else 'development'


def annotate(gates, asset='gt40'):
    S = sealed(asset); counts = {}
    add = gates.get('addons'); rows = list(gates.get('contour', [])) + (list(add.get('rows', [])) if isinstance(add, dict) else [])
    for row in rows:
        row['independence'] = label(row.get('role'), row.get('photo'), S)
    for row in gates.get('contour', []):
        counts[row['independence']] = counts.get(row['independence'], 0) + 1
    gates['independence'] = dict(counts=counts, independent_photos=counts.get('independent', 0),
                                 note='No sealed independent photo set exists for this asset: every score here is on development photos.'
                                 if not counts.get('independent') else 'Only rows labelled independent are an independent test.')
    return gates


def summary_line(gates, asset='gt40'):
    g = annotate(json.loads(json.dumps(gates)), asset)['independence']['counts']
    d, h, i = g.get('development', 0), g.get('development_holdout', 0), g.get('independent', 0)
    return f"Measured on {d} development photos and {h} development hold-outs; independent photos: {i}. Not an independent test." if not i else \
           f"Measured on {d} development + {h} hold-out photos; {i} sealed independent photos."


if __name__ == '__main__':
    g = json.load(open(sys.argv[1])); asset = sys.argv[2] if len(sys.argv) > 2 else 'gt40'
    print(summary_line(g, asset)); print(json.dumps(annotate(g, asset)['independence'], indent=1))
