"""Animal Asset Library: permanent registry, master target list and evidence-based progress tracker.

Reads   docs/animals/targets.json        hand-edited master list (permanent asset ids, species, rig family, version prefixes)
        host/public/models/library.json  live models   (current versions)
        host/public/models/archive.json  older models  (preserved versions, kept for rollback)
        docs/animals/gpu_jobs.json       GPU build ledger snapshot (cost per app build, from the mf-gen-jobs branch)
        the model GLBs themselves        triangles, textures, skeleton, clips, morph targets are read from the file,
                                         never taken from a title or a note
Writes  host/public/animals/registry.json   (read by the Animal Library screen)
        the ANIMALS block of host/public/status/index.html and docs/STATUS.md (progress tracker)

    python3 tools/animal_registry.py               rebuild registry + tracker
    python3 tools/animal_registry.py --check       fail on a duplicated asset id, slug, name or alias; warn if the registry is
                                                   out of date or a library creature has no entry (--strict: fail on those too)
    python3 tools/animal_registry.py --find NAME   duplicate prevention: is this animal (or an alias) already listed?
    python3 tools/animal_registry.py --refresh-gpu rebuild docs/animals/gpu_jobs.json from origin/mf-gen-jobs (git)

Stage definitions (docs/ANIMAL_LIBRARY_VIABILITY.md section 8). Each stage needs the one before it:
  identified        on the master list
  queued            assigned to an active production lane (pilot group) or a GPU build ran, no finished model yet
  generated         a finished model (not a raw GPU mesh) is in the library; kit v1 models count but are flagged
                    awaiting correction because Edgar rejected that style (2026-11-28)
  textured          the model file carries a base-colour texture
  rigged            the model file carries a skin (skeleton bound to the mesh)
  animated          the model file carries at least one animation clip
  qc_passed         every automatic check recorded on the model passes AND Edgar's look review is recorded as passed
  production_ready  qc_passed AND export/re-import evidence AND a facial expression set AND the minimum clip set
"""
import json, os, re, sys, struct, hashlib, subprocess, html

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
P = lambda *a: os.path.join(ROOT, *a)
E = html.escape
TARGETS = P('docs', 'animals', 'targets.json')
GPU = P('docs', 'animals', 'gpu_jobs.json')
OUT = P('host', 'public', 'animals', 'registry.json')
MODELS = P('host', 'public', 'models')
STAGES = ['identified', 'queued', 'generated', 'textured', 'rigged', 'animated', 'qc_passed', 'production_ready']
MIN_CLIPS = {'idle', 'walk', 'run'}          # production-ready floor; the full per-species set lives with the rigs lane
VIABILITY_DOC = 'docs/ANIMAL_LIBRARY_VIABILITY.md'
VIABILITY_SECTIONS = ['Existing ModelForge creature work', 'Generation engines', 'Rigging and animation', 'Facial expressions',
                      'Licensing', 'Storage', 'Processing capacity and costs', 'Asset registry and tracker']

# Section 9 of the work order: features of the library screen. Met when the evidence is found in the code:
# the Animal Library page marks a feature with data-feature="<key>", or the Workbench already has it (regex).
PROTOTYPE = [
    ('search', 'Searchable animal names', None), ('category_filter', 'Category filters', None), ('species_filter', 'Species filters', None),
    ('thumbnails', 'Visual thumbnails', None),
    ('preview3d', 'Interactive 3D preview', ('host/public/workbench/index.html', r'OrbitControls')),
    ('rotate360', 'Full 360-degree rotation', ('host/public/workbench/index.html', r'OrbitControls')),
    ('zoom_pan', 'Zoom and pan', ('host/public/workbench/index.html', r'OrbitControls')),
    ('wireframe', 'Wireframe view', ('host/public/workbench/index.html', r'id="wire"')),
    ('skeleton', 'Skeleton view', None),
    ('texture_preview', 'Texture preview', ('host/public/workbench/index.html', r'id="mats"')),
    ('animation_select', 'Animation selection', ('host/public/workbench/index.html', r'id="anims"')),
    ('expression_select', 'Facial expression selection', None), ('anim_speed', 'Animation speed control', None),
    ('anim_loop', 'Animation looping', None), ('lighting_bg', 'Lighting and background controls', None),
    ('style_select', 'Realistic versus stylized preview', None), ('poly_count', 'Polygon count shown', None),
    ('texture_res', 'Texture resolution shown', None), ('rig_status', 'Rigging status shown', None),
    ('anim_count', 'Animation count shown', None), ('qc_status', 'Quality-control status shown', None),
    ('export', 'Export controls', None), ('version_history', 'Asset version history', None),
    ('correction', 'In-app correction request', ('host/public/mf-corrections.js', r'correction')),
]


# ---------------------------------------------------------------- GLB inspection (no dependencies)
def _img_size(b):
    if b[:8] == b'\x89PNG\r\n\x1a\n': return struct.unpack('>II', b[16:24])
    if b[:2] == b'\xff\xd8':
        i = 2
        while i < len(b) - 9:
            if b[i] != 0xFF: i += 1; continue
            m = b[i + 1]
            if m in (0xC0, 0xC1, 0xC2): h, w = struct.unpack('>HH', b[i + 5:i + 9]); return (w, h)
            i += 2 + struct.unpack('>H', b[i + 2:i + 4])[0]
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP' and b[12:16] == b'VP8X':
        return (1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little'))
    return None


def inspect_glb(path):
    """facts read from the file itself"""
    if not os.path.exists(path): return None
    raw = open(path, 'rb').read()
    if raw[:4] != b'glTF': return {'error': 'not a GLB'}
    jl = struct.unpack('<I', raw[12:16])[0]; J = json.loads(raw[20:20 + jl])
    binoff = 20 + jl + 8
    acc = J.get('accessors', [])
    tris = 0; morph = 0; morph_names = set()
    for m in J.get('meshes', []):
        for n in (m.get('extras') or {}).get('targetNames', []) or []: morph_names.add(n)
        for p in m.get('primitives', []):
            if p.get('mode', 4) != 4: continue
            c = acc[p['indices']]['count'] if 'indices' in p else acc[p['attributes']['POSITION']]['count']
            tris += c // 3; morph = max(morph, len(p.get('targets', [])))
    slots = {}
    for mt in J.get('materials', []):
        pbr = mt.get('pbrMetallicRoughness', {})
        for k, v in (('baseColor', pbr.get('baseColorTexture')), ('metallicRoughness', pbr.get('metallicRoughnessTexture')),
                     ('normal', mt.get('normalTexture')), ('occlusion', mt.get('occlusionTexture')), ('emissive', mt.get('emissiveTexture'))):
            if v is not None: slots[k] = slots.get(k, 0) + 1
    sizes = []
    for im in J.get('images', []):
        if 'bufferView' in im:
            bv = J['bufferViews'][im['bufferView']]; o = binoff + bv.get('byteOffset', 0)
            s = _img_size(raw[o:o + min(bv['byteLength'], 65536)])
            if s: sizes.append(list(s))
    skins = J.get('skins', [])
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'triangles': tris,
            'materials': len(J.get('materials', [])), 'texture_slots': slots, 'texture_sizes': sizes,
            'max_texture': max((max(s) for s in sizes), default=0),
            'joints': max((len(s.get('joints', [])) for s in skins), default=0), 'skinned': bool(skins),
            'clips': [a.get('name') or f'clip{i}' for i, a in enumerate(J.get('animations', []))],
            'morph_targets': morph, 'morph_names': sorted(morph_names)}


# ---------------------------------------------------------------- GPU ledger snapshot
def refresh_gpu():
    ref = 'origin/mf-gen-jobs'
    names = subprocess.run(['git', '-C', ROOT, 'ls-tree', '-r', '--name-only', ref, 'jobs/'], capture_output=True, text=True, check=True).stdout.split()
    jobs = {}
    for f in names:
        m = re.match(r'jobs/(app_([0-9TZ]+-[0-9a-f]+)_a\d+)/(job\.json|gpu_attempts\.jsonl)$', f)
        if not m: continue
        bid = m.group(2); j = jobs.setdefault(bid, {'name': None, 'kind': None, 'model': None, 'attempts': []})
        txt = subprocess.run(['git', '-C', ROOT, 'show', f'{ref}:{f}'], capture_output=True, text=True).stdout
        if m.group(3) == 'job.json':
            d = json.loads(txt); a = d.get('app_build', {}); j.update(name=a.get('name'), kind=a.get('kind'), model=d.get('model'))
        else:
            for l in txt.splitlines():
                try: r = json.loads(l)
                except ValueError: continue
                j['attempts'].append({k: r.get(k) for k in ('status', 'gpu', 'usd_per_hour', 'pod_lifetime_s', 'cost_usd_estimate', 'finished_utc')})
    for j in jobs.values(): j['cost_usd'] = round(sum(a.get('cost_usd_estimate') or 0 for a in j['attempts']), 4)
    out = {'_doc': 'Snapshot of the GPU build ledger (mf-gen-jobs branch, jobs/*/gpu_attempts.jsonl). cost_usd = pod price per hour x pod '
                   'lifetime, as recorded by engine/gen3d/gpu/runpod_run.py (an estimate from RunPod list prices, not an invoice). '
                   'Refresh: python3 tools/animal_registry.py --refresh-gpu',
           'source_commit': subprocess.run(['git', '-C', ROOT, 'rev-parse', ref], capture_output=True, text=True).stdout.strip(),
           'jobs': dict(sorted(jobs.items()))}
    json.dump(out, open(GPU, 'w'), indent=1); open(GPU, 'a').write('\n')
    print('gpu ledger snapshot:', len(jobs), 'builds, $', round(sum(j['cost_usd'] for j in jobs.values()), 2))


# ---------------------------------------------------------------- registry
def _versions(prefixes, lib, arc):
    def hit(i): return any(i == p or i.startswith(p + '_v') or re.fullmatch(re.escape(p) + r'_v\d+', i) for p in prefixes)
    v = [dict(m, _state='current') for m in lib if hit(m['id'])] + [dict(m, _state='archived') for m in arc if hit(m['id'])]
    def num(m): r = re.search(r'_v(\d+)$', m['id']); return int(r.group(1)) if r else 1
    return sorted(v, key=lambda m: (not m['id'].startswith('cr_'), num(m)))   # kit first, then build order


def _is_kit(i): return i.startswith('cr_')       # v1 SDF creature kit: style rejected by Edgar 2026-11-28 02:39Z


def build():
    T = json.load(open(TARGETS)); lib = json.load(open(P(MODELS, 'library.json')))['models']; arc = json.load(open(P(MODELS, 'archive.json')))['models']
    gpu = json.load(open(GPU))['jobs'] if os.path.exists(GPU) else {}
    animals = []; errors = []
    seen_ids, seen_aid, seen_names = {}, {}, {}
    for a in T['animals']:
        for k, d in (('id', seen_ids), ('asset_id', seen_aid)):
            if a[k] in d: errors.append(f'duplicate {k} {a[k]}')
            d[a[k]] = 1
        for n in [a['name']] + a.get('aliases', []):
            k = re.sub(r'[^a-z0-9]', '', n.lower())
            if k in seen_names and seen_names[k] != a['id']: errors.append(f'name/alias "{n}" used by {seen_names[k]} and {a["id"]}')
            seen_names[k] = a['id']
        vers = _versions(a.get('library', []), lib, arc)
        cur = [m for m in vers if m['_state'] == 'current']
        best = (sorted([m for m in cur if not _is_kit(m['id'])], key=lambda m: m.get('date', ''))[-1:] or cur[-1:] or [None])[0]
        g = inspect_glb(P(MODELS, best['glb'].lstrip('/').replace('models/', '', 1))) if best else None
        jobs = {b: gpu.get(b) for b in a.get('gpu_jobs', [])}
        cost = round(sum((j or {}).get('cost_usd', 0) for j in jobs.values()), 4) if jobs else 0.0
        checks = [{'check': c[0], 'pass': c[1]} for c in (best or {}).get('checks', [])]
        look = [c for c in checks if 'look review' in c['check'].lower()]
        auto = [c for c in checks if c not in look and not c['check'].lower().startswith('game copy')]
        ev = P('evidence', 'animals', a['id'])
        export_ev = sorted(f for f in os.listdir(ev) if f.startswith('export')) if os.path.isdir(ev) else []
        st = {s: False for s in STAGES}; st['identified'] = True
        st['generated'] = bool(best and g and not g.get('error'))
        st['textured'] = st['generated'] and g['texture_slots'].get('baseColor', 0) > 0
        st['rigged'] = st['textured'] and g['skinned']
        st['animated'] = st['rigged'] and len(g['clips']) > 0
        st['qc_passed'] = st['animated'] and bool(auto) and all(c['pass'] is True for c in auto) and bool(look) and all(c['pass'] is True for c in look)
        clips = {c.lower() for c in (g or {}).get('clips', [])}
        st['production_ready'] = st['qc_passed'] and bool(export_ev) and (g['morph_targets'] > 0) and MIN_CLIPS <= clips
        st['queued'] = st['generated'] or a.get('priority') == 'pilot' or bool(jobs)
        stage = [s for s in STAGES if st[s]][-1]
        lod = bool(best) and not _is_kit(best['id']) and any(os.path.exists(P(MODELS, 'data', best['id'] + x + '.glb')) for x in ('_game', '_lod1', '_mobile'))
        kit_only = bool(best) and _is_kit(best['id'])
        failed_jobs = [b for b, j in jobs.items() if j and j['attempts'] and all(x['status'] != 'done' for x in j['attempts'])]
        failing = [c['check'] for c in auto if c['pass'] is False]
        awaiting = kit_only or bool(failing) or any(c['pass'] is False for c in look)   # a pending look review is not a correction
        limits = []
        if kit_only: limits.append('Only the v1 kit model exists (simple-shape style Edgar rejected 2026-11-28); needs a realistic rebuild.')
        if failing: limits.append('Failing checks: ' + '; '.join(failing))
        if look and look[0]['pass'] is None: limits.append("Waiting for Edgar's look review of the current version.")
        if g and g['morph_targets'] == 0 and st['generated']: limits.append('No facial expressions (no morph targets) yet.')
        if g and st['generated'] and not g['texture_slots'].get('normal'): limits.append('Base colour only: no normal, roughness or AO maps yet.')
        if st['generated'] and not export_ev: limits.append('Export / re-import not tested yet (GLB only).')
        if failed_jobs: limits.append('GPU build failed: ' + ', '.join(failed_jobs))
        if jobs and not st['generated']: limits.append('Raw GPU build exists but is not finished into the library (references only, never shown as done).')
        status = ('approved' if st['qc_passed'] else 'review' if st['generated'] and not failing and not kit_only and look and look[0]['pass'] is None
                  else 'building' if st['queued'] else 'planned')
        rec = {
            'asset_id': a['asset_id'], 'id': a['id'], 'name': a['name'], 'group': a['group'], 'species': a['species'], 'rig': a['rig'],
            'status': status, 'stage': stage, 'stages': st, 'failed': bool(failed_jobs) and not st['generated'], 'awaiting_correction': awaiting,
            'priority': a.get('priority'), 'aliases': a.get('aliases', []), 'variant_of': a.get('variant_of'),
            'models': {'realistic': best['id'] if best else None, 'stylized': None},
            'version': (best['id'] if best else None),
            'versions': [{'id': m['id'], 'title': m.get('title'), 'date': m.get('date'), 'state': m['_state'], 'kit_v1': _is_kit(m['id']),
                          'file': 'models/' + m['glb'].lstrip('/').replace('models/', '', 1), 'sha256': m.get('sha256'),
                          'note': m.get('why') or ''} for m in vers],
            'files': ({'model': 'models/' + best['glb'].lstrip('/').replace('models/', '', 1),
                       'textures': f"embedded in the model GLB ({len(g['texture_sizes'])} image(s), largest {g['max_texture']} px)" if g['texture_sizes'] else None,
                       'rig': f"embedded in the model GLB ({g['joints']} joints)" if g['skinned'] else None,
                       'animations': 'embedded in the model GLB' if g['clips'] else None,
                       'expressions': 'embedded morph targets' if g['morph_targets'] else None} if best and g else {}),
            'model_facts': ({k: g[k] for k in ('triangles', 'bytes', 'materials', 'texture_slots', 'max_texture', 'joints', 'morph_targets')} if g else None),
            'animations': (g or {}).get('clips', []), 'expressions': (g or {}).get('morph_names', []),
            'exports': [f'evidence/animals/{a["id"]}/{f}' for f in export_ev],
            'references': ([best['source']] if best and best.get('source') else []) + ([a['notes']] if a.get('notes') else []),
            'licence': (('Own pipeline output: AI-drawn reference views from words, shape by Hunyuan3D-2mv on our RunPod GPU '
                         '(Tencent Hunyuan 3D 2.0 Community License: see ' + VIABILITY_DOC + ' section 5); no photos, scans or third-party meshes.')
                        if best and not _is_kit(best['id']) and 'words build' in (best.get('source') or '').lower() else
                        ('Built by Hunyuan3D-2 on our RunPod GPU from photos Edgar uploaded (Tencent Hunyuan 3D 2.0 Community License: see '
                         + VIABILITY_DOC + ' section 5). Photo rights: Edgar to confirm before any public release.')
                        if best and not _is_kit(best['id']) and 'Hunyuan' in (best.get('source') or '') else
                        'Own procedural kit (recon/creatures), no third-party content.' if kit_only else
                        'Built from owner photos; see model source.' if best else 'Not built yet.'),
            'qc': checks, 'limitations': limits,
            'cost_usd': cost, 'cost_basis': 'GPU estimate from docs/animals/gpu_jobs.json; Claude/Gemini review calls not metered per asset' if jobs else None,
            'gpu_builds': {b: ({'name': j['name'], 'cost_usd': j['cost_usd'], 'status': [x['status'] for x in j['attempts']]} if j else 'not in ledger snapshot') for b, j in jobs.items()},
            'modified': max([m.get('date') or '' for m in vers] or ['']) or None,
            'notes': a.get('notes'), 'has_lod': lod,
        }
        animals.append(rec)
    # every creature in the live library must belong to a registry animal (no orphan, no silent duplicate)
    owned = {v['id'] for r in animals for v in r['versions']}
    for m in lib:
        if m.get('kind') == 'creature' and m['id'] not in owned: errors.append(f'library creature {m["id"]} has no registry entry (add its prefix to docs/animals/targets.json)')
    reg = {'_doc': 'GENERATED by tools/animal_registry.py from docs/animals/targets.json, models/library.json, models/archive.json, '
                   'docs/animals/gpu_jobs.json and the model files. Do not edit by hand. Stage definitions: ' + VIABILITY_DOC + ' section 8.',
           'version': 1, 'updated': max((r['modified'] or '') for r in animals), 'pause': T.get('pause'), 'groups': T['groups'], 'animals': animals}
    reg['tracker'] = tracker(animals)
    return reg, errors


# ---------------------------------------------------------------- tracker
def tracker(animals):
    n = len(animals); c = lambda f: sum(1 for r in animals if f(r))
    counts = {s: c(lambda r, s=s: r['stages'][s]) for s in STAGES}
    counts['failed'] = c(lambda r: r['failed']); counts['awaiting_correction'] = c(lambda r: r['awaiting_correction'])
    pilots = [r for r in animals if r['priority'] == 'pilot']
    doc = open(P(VIABILITY_DOC)).read() if os.path.exists(P(VIABILITY_DOC)) else ''
    vcrit = [(s, bool(re.search(r'^##\s+\d+\.\s+' + re.escape(s), doc, re.M))) for s in VIABILITY_SECTIONS]
    vcrit.append((f'Pipeline validated on the 14 pilot animals (QC passed: {sum(r["stages"]["qc_passed"] for r in pilots)} of {len(pilots)})',
                  len(pilots) > 0 and all(r['stages']['qc_passed'] for r in pilots)))
    page = P('host', 'public', 'animals', 'index.html'); ptxt = open(page).read() if os.path.exists(page) else ''
    pcrit = []
    for key, label, wb in PROTOTYPE:
        ok = f'data-feature="{key}"' in ptxt
        if not ok and wb and os.path.exists(P(wb[0])): ok = bool(re.search(wb[1], open(P(wb[0])).read()))
        pcrit.append((label, ok))
    def phase(name, met, total, plain, evidence):
        return {'phase': name, 'met': met, 'total': total, 'percent': round(100 * met / total, 1) if total else 0.0, 'status': plain, 'evidence': evidence}
    nt = c(lambda r: r['stages']['generated'] and r['model_facts']['texture_slots'].get('normal'))
    nm = c(lambda r: (r['model_facts'] or {}).get('morph_targets', 0) > 0)
    ne = c(lambda r: bool(r['exports']))
    lod = c(lambda r: r['has_lod'])
    vm = sum(ok for _, ok in vcrit); pm = sum(ok for _, ok in pcrit)
    phases = [
        phase('Viability research', vm, len(vcrit), ('Assessment written; waiting on the pilot animals to prove the pipeline.' if vm == len(vcrit) - 1 else
              'Done.' if vm == len(vcrit) else 'In progress.'), [VIABILITY_DOC] + [f'{"met" if ok else "open"}: {s}' for s, ok in vcrit]),
        phase('Interactive prototype', pm, len(pcrit), 'Workbench covers the 3D viewing basics; the Animal Library screen is being built.' if pm < len(pcrit) else 'All listed features present.',
              [f'{"met" if ok else "open"}: {s}' for s, ok in pcrit]),
        phase('Animal modeling', counts['generated'], n, f"{counts['generated']} of {n} animals have a finished model; {c(lambda r: r['awaiting_correction'] and r['stages']['generated'])} of those need correction or a realistic rebuild.", ['stage generated']),
        phase('Texture development', counts['textured'], n, f"{counts['textured']} have a colour texture; {nt} have a normal map (species surface detail).", ['stage textured', 'normal maps: ' + str(nt)]),
        phase('Skeletal rigging', counts['rigged'], n, f"{counts['rigged']} have a working skeleton (quadruped, two-legged and flyer rigs exist).", ['stage rigged']),
        phase('Facial expressions', nm, n, f'{nm} animals carry facial morph targets.' if nm else 'Not started on animals yet (separate lane).', ['GLB morph targets']),
        phase('Animation development', counts['animated'], n, f"{counts['animated']} have clips in the file (clip names are not proof of good motion: QC decides).", ['stage animated']),
        phase('Export compatibility', ne, n, f'{ne} animals have export/re-import test evidence.' if ne else 'No export test evidence yet (separate lane).', ['evidence/animals/<id>/export*']),
        phase('Performance optimization', lod, n, f'{lod} animals have a game or mobile LOD version.' if lod else 'No LOD or mobile versions yet; every live animal is inside the 200,000-triangle gate.', ['current model has a <id>_game / _lod1 / _mobile GLB (kit v1 game copies do not count)']),
        phase('Quality control', counts['qc_passed'], n, f"{counts['qc_passed']} passed every check including Edgar's look review of the current version.", ['stage qc_passed']),
        phase('Production readiness', counts['production_ready'], n, f"{counts['production_ready']} production-ready (needs QC, export test, expressions and the core clip set).", ['stage production_ready']),
    ]
    return {'identified': n, 'counts': counts, 'phases': phases,
            'cost_usd_gpu_animals': round(sum(r['cost_usd'] for r in animals), 4),
            'definitions': VIABILITY_DOC + ' section 8'}


def tracker_html(reg):
    t = reg['tracker']; cnt = t['counts']
    bars = ''.join(f'<tr><td>{E(p["phase"])}</td><td style="min-width:120px"><div style="background:var(--line);border-radius:6px;height:10px">'
                   f'<div style="width:{p["percent"]}%;background:var(--accent);height:10px;border-radius:6px"></div></div>'
                   f'<small>{p["met"]} of {p["total"]} ({p["percent"]}%)</small></td><td><small>{E(p["status"])}</small></td></tr>' for p in t['phases'])
    labels = [('identified', 'Identified'), ('queued', 'Queued'), ('generated', 'Generated'), ('textured', 'Textured'), ('rigged', 'Rigged'),
              ('animated', 'Animated'), ('qc_passed', 'QC passed'), ('production_ready', 'Production-ready'), ('failed', 'Failed'), ('awaiting_correction', 'Awaiting correction')]
    cells = ''.join(f'<div style="min-width:74px;padding:4px 6px"><b>{cnt[k]}</b><br><small>{l}</small></div>' for k, l in labels)
    live = [r for r in reg['animals'] if r['stages']['generated']]
    rows = ''.join(f'<tr><td>{E(r["asset_id"])}</td><td><a href="/workbench/?model=lib:{E(r["models"]["realistic"])}">{E(r["name"])}</a></td><td>{E(r["stage"])}</td>'
                   f'<td>{len(r["versions"])}</td><td><small>{E(" ".join(r["limitations"])[:220])}</small></td></tr>' for r in live)
    pz = reg.get('pause'); pause = (f'<p><b>Paused since {E(pz["since"])} until {E(pz["until"])}.</b> {E(pz["note"])}</p>' if pz else '')
    return (f'<h2>Animal Asset Library</h2><div class="card">{pause}<p class="sub">Generated {E(reg["updated"])} by tools/animal_registry.py from the model files and '
            f'their recorded checks; percentages are counts of met acceptance items, never estimates. Registry: <a href="/animals/registry.json">registry.json</a>, '
            f'assessment: {E(VIABILITY_DOC)}. GPU spend on animal builds so far: ${t["cost_usd_gpu_animals"]:.2f} (estimate).</p>'
            f'<div style="display:flex;flex-wrap:wrap;gap:2px;margin:6px 0">{cells}</div><table><tr><th>Phase</th><th>Progress</th><th>Status</th></tr>{bars}</table>'
            f'<details><summary>Animals with a model ({len(live)})</summary><table><tr><th>Asset</th><th>Animal</th><th>Stage</th><th>Versions</th><th>Open items</th></tr>{rows}</table></details></div>')


def inject(reg):
    a, b = '<!-- ANIMALS:BEGIN -->', '<!-- ANIMALS:END -->'
    f = P('host', 'public', 'status', 'index.html'); pg = open(f).read(); blk = a + tracker_html(reg) + b
    pg = pg[:pg.index(a)] + blk + pg[pg.index(b) + len(b):] if a in pg else pg.replace('<h2>Open findings', blk + '\n<h2>Open findings', 1)
    open(f, 'w').write(pg)
    t = reg['tracker']; cnt = t['counts']
    md = (f'- Animal Asset Library ({reg["updated"]}): {cnt["identified"]} identified, {cnt["queued"]} queued, {cnt["generated"]} generated, '
          f'{cnt["textured"]} textured, {cnt["rigged"]} rigged, {cnt["animated"]} animated, {cnt["qc_passed"]} QC passed, {cnt["production_ready"]} production-ready, '
          f'{cnt["failed"]} failed, {cnt["awaiting_correction"]} awaiting correction. Registry host/public/animals/registry.json (tools/animal_registry.py).')
    f = P('docs', 'STATUS.md'); st = open(f).read(); blk = a + '\n' + md + '\n' + b
    st = st[:st.index(a)] + blk + st[st.index(b) + len(b):] if a in st else st.replace('<!-- CURRENT:BEGIN -->', blk + '\n<!-- CURRENT:BEGIN -->', 1)
    open(f, 'w').write(st)


def dump(reg): return json.dumps(reg, indent=1) + '\n'


def main():
    if '--refresh-gpu' in sys.argv: refresh_gpu(); return
    if '--find' in sys.argv:
        q = re.sub(r'[^a-z0-9]', '', ' '.join(sys.argv[sys.argv.index('--find') + 1:]).lower())
        hits = [a for a in json.load(open(TARGETS))['animals'] if any(q and (q in re.sub(r'[^a-z0-9]', '', n.lower())) for n in [a['name'], a['id'], a['species']] + a.get('aliases', []))]
        for a in hits: print(a['asset_id'], a['id'], '|', a['name'], '|', a['species'], '| aliases:', ', '.join(a.get('aliases', [])))
        print(f'{len(hits)} match(es)' if hits else 'no match: safe to add with the next free asset id'); return
    reg, errors = build()
    if '--check' in sys.argv:
        # duplicates in the master list always fail; an out-of-date registry or a new library creature without an entry
        # only warns (so parallel threads adding models are not blocked), unless --strict
        stale = not os.path.exists(OUT) or open(OUT).read() != dump(reg)
        dup = [e for e in errors if not e.startswith('library creature')]
        for e in errors: print(('ERROR ' if e in dup or '--strict' in sys.argv else 'WARNING ') + e)
        if stale: print(('ERROR ' if '--strict' in sys.argv else 'WARNING ') + 'host/public/animals/registry.json is out of date: run python3 tools/animal_registry.py')
        sys.exit(1 if dup or ('--strict' in sys.argv and (errors or stale)) else 0)
    if errors: print('\n'.join('ERROR ' + e for e in errors)); sys.exit(1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True); open(OUT, 'w').write(dump(reg)); inject(reg)
    t = reg['tracker']['counts']; print('registry written:', len(reg['animals']), 'animals;', ', '.join(f'{k} {v}' for k, v in t.items()))


if __name__ == '__main__':
    main()
