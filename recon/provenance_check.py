"""Provenance check for reported dimensions (MF-T22, rule MF-R003: AI renders are never dimension sources).

Pure JSON, no mesh libraries. Input: the assembly record (record()['parameters'], ['components']) and the object record
(points, sources). A violation is returned for every reported dimension whose basis is
  - missing (no stated source),
  - AI-derived (the source text names an AI generator, AI render or generated reference sheet),
  - labelled 'measured' without any traceable source, or
  - a landmark whose evidence class does not match its photo observations.
MF-T27: every non-unknown parameter must also carry a structured `basis` list (check_basis); it takes precedence over the
word-match heuristic. Legacy records are migrated with recon/migrate_basis.py.
MF-T26: sources must also pass an allow-list (see BASIS): name a photo mark, published spec or owner measurement
(or, for 'inferred' only, a declared assumption). The deny-list above is kept as a second net.
Allowed evidence classes for parameters: measured | inferred | unknown. 'inferred' and 'unknown' are fine (they are
flagged, not passed off as measured) but must still not rest on an AI-derived basis.
"""
import re
PARAM_CLASSES = {'measured', 'inferred', 'unknown'}
POINT_CLASSES = {'two_views', 'one_view_assumption', 'one_view_symmetric', 'one_view_centreline'}
AI_MARK = re.compile(r'(\bai\b|\ba\.i\.|artificial|trellis|hunyuan|triposr|tripo\b|sf3d|stable[- ]?diffusion|midjourney|dall[- ]?e|'
                     r'openart|replicate|generat(ed|or)|reference sheet|synthetic render|ai render|'
                     r'tripo3d|flux|\bsora\b|gemini|\bgpt|chatgpt|\bgrok\b|\bllm\b|claude|copilot|nano banana|meshy|luma (ai|genie|dream)|\brodin\b|'
                     r'\bkling\b|imagen|ideogram|firefly|zero123|wonder3d|instantmesh|dreamgaussian|diffusion|neural|machine[- ]learning|'
                     r'text[- ]to[- ]3d|image[- ]to[- ]3d|\bgan\b|hallucinat|\bml model)', re.I)


# MF-T26 allow-list: a dimension source must NAME a traceable basis, not merely avoid naming an AI tool.
#   photo_mark  - a mark/landmark/observation on a listed source photo (photo A/B, "(A, both sides)", "two views", "G1 hub")
#   published   - a published specification (manufacturer spec, VIN decode, published width/length)
#   owner       - a measurement taken by the owner (tape measure etc.)
#   assumption  - an explicitly declared assumption; allowed ONLY on 'inferred' dimensions, never on 'measured'
BASIS = {
    'photo_mark': re.compile(r'(\bphotos?\s+[A-Z]\b|\(\s*[A-Z]\s*[,)]|\(\s*[A-Z],|\b(one|two|both) views?\b|\bviews?\s*\(|\bmarks?\b|\bG[123]\s+(hub|plane|solve)|\bG1\b|\b[A-Z] only\b)'),
    'published': re.compile(r'\bpublished\b|\bmanufacturer spec|\bOEM spec|\bVIN decode'),
    'owner': re.compile(r'\bowner[- ](measure|tape)|\bmeasured by (the )?owner|\btape[- ]measure'),
    'assumption': re.compile(r'\bassum(ed|ption)\b'),
}


# Media that are never a basis on their own (a source that names one of these and no photo mark/spec/owner measurement fails).
UNSOURCED_MEDIUM = re.compile(r'\b(model|mesh|render|image|picture|sheet|preview|viewer|file|typical|estimat\w*|looks?|guess\w*|about)\b', re.I)
STOP = {'the', 'and', 'with', 'from', 'one', 'two', 'both', 'view', 'views', 'mark', 'marks', 'at', 'of', 'a', 'to', 'in', 'on', 'x', 'y', 'z'}


def _words(t):
    return {w[:-1] if w.endswith('s') and len(w) > 4 else w for w in re.findall(r'[a-z]+', (t or '').lower())} - STOP


def landmark_match(text, points):
    """a legacy free-text source counts as a photo mark when it shares >= 2 content words with one named landmark
    (name + 'what' text) and names no unsourced medium"""
    if UNSOURCED_MEDIUM.search(text or ''): return None
    tw = _words(text)
    for n, p in (points or {}).items():
        if len(tw & _words(n.replace('_', ' ') + ' ' + (p.get('what') or ''))) >= 2: return n
    return None


def basis_kinds(text, points=None):
    k = [k for k, rx in BASIS.items() if rx.search(text or '')]
    if 'photo_mark' not in k and landmark_match(text, points): k.append('photo_mark')
    return sorted(k)


def ai_basis(text):
    m = AI_MARK.search(text or '')
    return m.group(0) if m else None


BASIS_KINDS = {'photo_mark', 'published', 'owner', 'assumption'}


def derive_basis(src, ev, default_photo=None):
    """MF-T27 migration helper: build a structured basis list from a legacy free-text source. Landmarks are never guessed
    (the word-match heuristic is too loose to record as a fact); photos are read from the text or fall back to default_photo."""
    out = []; k = basis_kinds(src)
    photos = sorted(set(re.findall(r'\bphotos?\s+([A-Z])\b', src or '') + re.findall(r'\(\s*([A-Z])\s*[,)]', src or '')))
    if 'photo_mark' in k or (not k and default_photo):
        out.append({'kind': 'photo_mark', 'photos': photos or ([default_photo] if default_photo else []), 'ref': src})
    if 'published' in k: out.append({'kind': 'published', 'ref': src})
    if 'owner' in k: out.append({'kind': 'owner', 'ref': src})
    if 'assumption' in k: out.append({'kind': 'assumption', 'ref': src})
    return out


def attach_basis(params, default_photo=None):
    for p in params.values():
        if p.get('evidence') != 'unknown' and 'basis' not in p: p['basis'] = derive_basis(p.get('source'), p.get('evidence'), default_photo)
    return params


def check_basis(name, p, points, photos):
    """MF-T27: structured basis = list of {kind, ref | photos | landmarks}. photo_mark needs listed photos or landmark ids that
    exist in the object record; published/owner need a non-empty ref; assumption only on 'inferred'. 'measured' needs a non-assumption entry."""
    v = []; ev = p.get('evidence'); b = p.get('basis')
    if not isinstance(b, list) or not b: return [{'item': name, 'problem': 'basis: no structured basis (list of {kind, ...}) on a ' + ev + ' dimension'}]
    good = 0
    for i, e in enumerate(b):
        kind = e.get('kind') if isinstance(e, dict) else None
        if kind not in BASIS_KINDS: v.append({'item': name, 'problem': f'basis[{i}]: kind {kind!r} not one of {sorted(BASIS_KINDS)}'}); continue
        ref = (e.get('ref') or '').strip(); hit = ai_basis(ref)
        if hit: v.append({'item': name, 'problem': f'basis[{i}]: AI-derived basis ({hit!r}) in ref'}); continue
        if kind == 'photo_mark':
            ph, lm = e.get('photos') or [], e.get('landmarks') or []
            if not ph and not lm: v.append({'item': name, 'problem': f'basis[{i}]: photo_mark names no photo and no landmark id'}); continue
            bad = [x for x in ph if x not in photos] + [x for x in lm if x not in (points or {})]
            if bad: v.append({'item': name, 'problem': f'basis[{i}]: unknown photo/landmark {bad}'}); continue
        elif len(ref) < 6: v.append({'item': name, 'problem': f'basis[{i}]: {kind} needs a ref'}); continue
        elif kind == 'assumption' and ev != 'inferred': v.append({'item': name, 'problem': f'basis[{i}]: an assumption cannot back a {ev} value'}); continue
        good += 1
    if not v and (good == 0 or (ev == 'measured' and all(e.get('kind') == 'assumption' for e in b))):
        v.append({'item': name, 'problem': 'basis: no usable entry'})
    return v


def check_parameters(params, points=None, photos=None, strict=True):
    v = []
    for name, p in params.items():
        ev = p.get('evidence'); src = (p.get('source') or '').strip()
        if ev not in PARAM_CLASSES: v.append({'item': name, 'problem': f'evidence class {ev!r} not one of {sorted(PARAM_CLASSES)}'}); continue
        if ev != 'unknown' and not src: v.append({'item': name, 'problem': f'{ev} dimension has no stated source'})
        hit = ai_basis(src)
        if hit: v.append({'item': name, 'problem': f'AI-derived basis ({hit!r}) in source: {src[:80]}'})
        if ev != 'unknown' and src:
            kinds = basis_kinds(src, points)
            ok = [k for k in kinds if k != 'assumption'] or (['assumption'] if ev == 'inferred' and 'assumption' in kinds else [])
            if strict: v += check_basis(name, p, points, photos or {})
            if not ok and not (strict and p.get('basis')): v.append({'item': name, 'problem': f'allow-list: source names no photo mark, published spec or owner measurement'
                                 + (' (an assumption cannot back a measured value)' if ev == 'measured' and 'assumption' in kinds else '') + f': {src[:80]}'})
    return v


def check_components(comps):
    v = []
    for name, c in comps.items():
        sh = c.get('evidence_share') or {}
        if not sh or not set(sh) <= PARAM_CLASSES: v.append({'item': name, 'problem': f'evidence_share classes {sorted(sh)} invalid or empty'}); continue
        if abs(sum(sh.values()) - 1.0) > 0.01: v.append({'item': name, 'problem': f'evidence_share sums to {sum(sh.values()):.3f}, not 1'})
    return v


def check_points(points, photos):
    v = []
    for name, p in points.items():
        ev = p.get('evidence'); obs = p.get('observations') or {}
        if ev not in POINT_CLASSES: v.append({'item': name, 'problem': f'point evidence {ev!r} unknown'}); continue
        if not obs: v.append({'item': name, 'problem': 'landmark has no photo observation (no measured basis)'})
        for ph in obs:
            if ph not in photos: v.append({'item': name, 'problem': f'observation in photo {ph!r} which is not a listed source photo'})
        if ev == 'two_views' and len(obs) < 2: v.append({'item': name, 'problem': 'labelled two_views but observed in fewer than two photos'})
        txt = ' '.join([p.get('what', '')] + [a.get('why', '') for a in p.get('assumptions', [])])
        hit = ai_basis(txt)
        if hit: v.append({'item': name, 'problem': f'AI-derived basis ({hit!r}) in landmark text'})
    return v


def check(assembly_record, object_record, strict=True):
    """returns (violations, summary)"""
    photos = object_record.get('sources', {}).get('photos', {})
    v = check_parameters(assembly_record.get('parameters', {}), object_record.get('points', {}), photos, strict) + check_components(assembly_record.get('components', {})) \
        + check_points(object_record.get('points', {}), photos)
    for ph, d in photos.items():
        if not d.get('drive_id') and not d.get('file'): v.append({'item': 'photo ' + ph, 'problem': 'source photo has no file or drive id'})
    n = lambda c: sum(1 for p in assembly_record.get('parameters', {}).values() if p.get('evidence') == c)
    return v, {'parameters': len(assembly_record.get('parameters', {})), 'measured': n('measured'), 'inferred': n('inferred'), 'unknown': n('unknown'),
               'landmarks': len(object_record.get('points', {})), 'violations': len(v)}
