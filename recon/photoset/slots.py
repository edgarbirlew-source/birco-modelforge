"""Expected photo positions, filename parsing and missing-angle detection.

A walk-around set has eight positions (01 front ... 08 front-right). A file is assigned to a position only by its
position number. A missing position is reported as missing and gets a specific retake request; nothing is ever
mirrored, copied or synthesised into it. Alternate shots of the same position (e.g. 03b) are kept as extra views of
that position, never moved to another one.
"""
import hashlib, json, os, re

POSITIONS = [
    # id, name, which sides of the car the position observes, which wheels it should show, retake request
    ('01', 'front', ['front'], ['FL', 'FR'],
     'Please photograph the vehicle directly from the front, showing the entire car and both front wheels.'),
    ('02', 'front_left', ['front', 'left'], ['FL', 'RL', 'FR'],
     'Please photograph the vehicle from the front-left corner, showing the entire car and both left-side wheels.'),
    ('03', 'left', ['left'], ['FL', 'RL'],
     'Please photograph the vehicle directly from the left side, showing the entire car and both left-side wheels.'),
    ('04', 'rear_left', ['rear', 'left'], ['RL', 'FL', 'RR'],
     'Please photograph the vehicle from the rear-left corner, showing the entire car and both left-side wheels.'),
    ('05', 'rear', ['rear'], ['RL', 'RR'],
     'Please photograph the vehicle directly from the rear, showing the entire car and both rear wheels.'),
    ('06', 'rear_right', ['rear', 'right'], ['RR', 'FR', 'RL'],
     'Please photograph the vehicle from the rear-right corner, showing the entire car and both right-side wheels.'),
    ('07', 'right', ['right'], ['FR', 'RR'],
     'Please photograph the vehicle directly from the right side, showing the entire car and both right-side wheels.'),
    ('08', 'front_right', ['front', 'right'], ['FR', 'RR', 'FL'],
     'Please photograph the vehicle from the front-right corner, showing the entire car and both right-side wheels.'),
]
BY_ID = {p[0]: p for p in POSITIONS}
NAME_RE = re.compile(r'_(\d{2})([a-z]?)_([a-z_]+?)(?:_v(\d+))?\.(png|jpe?g|webp)$', re.I)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def parse(fname):
    """'21_gt40_user_03b_left.png' -> ('03', 'b', 'left'); None if the name carries no position.
    A retake carries a version suffix ('_07_right_v2.png'); see version()."""
    m = NAME_RE.search(os.path.basename(fname))
    return (m.group(1), m.group(2).lower(), m.group(3).lower()) if m else None


def version(fname):
    """'..._07_right_v2.png' -> 2; a name without a suffix is version 1."""
    m = NAME_RE.search(os.path.basename(fname))
    return int(m.group(4)) if m and m.group(4) else 1


def validate(files, exclude=(), hash_files=True):
    """Assign files to the eight positions. `exclude` lists files withheld from processing (with a reason), e.g. an
    image whose provenance is not a photograph. Returns the slot report; never raises on a missing position."""
    excl = {os.path.basename(k): v for k, v in dict(exclude).items()}
    slots = {pid: [] for pid in BY_ID}; unassigned, withheld, problems, superseded = [], [], [], []
    # retakes: of several versions of one shot (same position + alternate letter), only the highest is used
    newest = {}
    for f in files:
        p = parse(f)
        if p and os.path.basename(f) not in excl: newest[p[:2]] = max(newest.get(p[:2], 0), version(f))
    for f in sorted(files):
        b = os.path.basename(f)
        rec = {'file': b, 'path': f}
        if hash_files and os.path.exists(f): rec['sha256'] = sha256(f)
        if b in excl:
            withheld.append({**rec, 'reason': excl[b]}); continue
        p = parse(b)
        if not p or p[0] not in BY_ID:
            unassigned.append(rec); continue
        pid, alt, label = p
        if version(b) < newest[p[:2]]:
            superseded.append({**rec, 'reason': f'superseded by retake v{newest[p[:2]]} of position {pid}{alt}'}); continue
        if not label.startswith(BY_ID[pid][1]):
            problems.append(f'{b}: position {pid} is {BY_ID[pid][1]}, filename says {label}; kept at position {pid}, label conflict recorded')
        slots[pid].append({**rec, 'alt': alt or '', 'primary': alt == ''})
    present = [pid for pid in BY_ID if slots[pid]]
    missing = [pid for pid in BY_ID if not slots[pid]]
    report = {
        'expected_positions': [{'id': p[0], 'name': p[1]} for p in POSITIONS],
        'positions_present': present, 'positions_missing': missing,
        'files_processed': [r['file'] for pid in present for r in slots[pid]],
        'files_withheld': withheld, 'files_superseded': superseded, 'files_unassigned': unassigned, 'label_conflicts': problems,
        'slots': slots,
        'missing': [{'id': pid, 'name': BY_ID[pid][1], 'sides_unobserved_directly': BY_ID[pid][2],
                     'retake_request': BY_ID[pid][4]} for pid in missing],
        'retake_requests': [BY_ID[pid][4] for pid in missing],
        'complete': not missing,
        'status': 'COMPLETE' if not missing else 'PARTIAL_MISSING_POSITIONS',
        'substitution': 'none: missing positions are left empty; no other angle is mirrored or copied into them',
    }
    return report


def sides_covered(report):
    """Which sides of the vehicle are directly observed by at least one present position."""
    out = {}
    for s in ('front', 'rear', 'left', 'right'):
        direct = [pid for pid in report['positions_present'] if BY_ID[pid][2] == [s]]
        oblique = [pid for pid in report['positions_present'] if s in BY_ID[pid][2] and len(BY_ID[pid][2]) > 1]
        out[s] = {'direct': direct, 'oblique': oblique,
                  'state': 'observed' if direct else ('oblique_only' if oblique else 'unobserved')}
    return out


if __name__ == '__main__':
    import sys
    r = validate(sys.argv[1:]); r.pop('slots'); print(json.dumps(r, indent=1))
