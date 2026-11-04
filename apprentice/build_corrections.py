"""Writes the recovered F-350 correction history as birco-correction/2 records (apprentice/corrections/*.json).
Each record is recovered from a committed doc; nothing is invented. `learned` stays false until the rule it feeds has
passed on an asset it was not developed on (apprentice/rules.json generalisation). Re-run after a transfer test:
python apprentice/build_corrections.py"""
import json, os
D = os.path.dirname(os.path.abspath(__file__))
IMG = ['realphotos A 20241127_081836.png', 'realphotos B 20260501_065024.jpg']
C = []
def rec(id, title, version, owner, requested, category, parts, root, established, before_after, kind, rules, change, f350_test, confidence, applies, limits, src, at):
    C.append(dict(id=id, title=title, asset='f350_2013_crewcab_drw', model_version=version, input_images=IMG, owner_annotation=owner,
                  requested_result=requested, defect_category=category, affected_geometry=parts, root_cause=dict(text=root, established=established),
                  before_after=before_after, classification=kind, rule_ids=rules, rule_change=change, test_f350=f350_test,
                  test_unseen=None, confidence=confidence, applicability=applies, limitations=limits, sources=src, at=at, learned=False))

# --- root-cause review (F350_CORRECTION.md)
rec('COR-001', 'Game F-350 is the wrong truck (AI sheet + 2023 specs)', 'game f350.glb sha ebd267', 'Rejected the game and AI models (2026-11-04)',
    'A model that matches his 2013 truck in the photos', 'proportions', ['whole vehicle'], 'Blueprint numbers read off an AI sheet and scaled to 2023 F-350 figures', True,
    dict(wheelbase_cm_off=13.0, tyre_radius_cm_off=10.0, windshield_top_cm_off=22.4), 'reusable', ['MF-R003', 'MF-R004'], 'AI renders are never a dimension source; published specs + two-view photo marks only',
    'landmark_distance.py measures it (docs/F350_CORRECTION.md)', 'high', 'any vehicle built from photos', 'proportion gate needs solved cameras; not yet inside the Apprentice loop', ['docs/F350_CORRECTION.md'], '2026-11-04')
rec('COR-002', 'Hunyuan3D output melted', 'AI generator output', 'Rejected', 'Crisp surfaces', 'panel_edges', ['whole vehicle'], 'Defect is already in the raw generator output, not our post-processing', True,
    dict(), 'process', [], 'Inspect raw generator output before blaming post-processing', 'clay renders of mesh_raw.glb vs processed are identical', 'high', 'any generator', 'not a geometry rule', ['docs/F350_CORRECTION.md'], '2026-11-04')
rec('COR-003', 'TRELLIS.2 invents the hidden side and comes out short', 'AI generator output', 'Rejected', 'Correct size and hidden side', 'proportions', ['rear duals', 'shell'], 'single-photo generator; scaled ×1.34', True,
    dict(length_short_pct=25), 'reusable', ['MF-R003'], 'scale from published specs, mark unseen surfaces as inferred', 'overlay ov_t2_B.jpg', 'high', 'image-to-3D outputs', 'does not fix invented geometry', ['docs/F350_CORRECTION.md'], '2026-11-04')
# --- Cleaned (F350_CLEANUP.md)
rec('COR-004', 'Open strip between hood and fenders', 'Candidate C', 'Owner review of C: open seams', 'Closed hood-to-fender shut lines', 'intersecting_or_disconnected_panels',
    ['hood', 'fender_top_L/R'], 'photo-fitted hood narrower than the game hood it replaced', True, dict(gap_cm='15-20'), 'reusable', ['MF-R011'],
    'detect: grid ray probes find slots and see-through gaps between panels; fix stays manual (new panel)', 'tests/apprentice_test.py F350 origin R011', 'medium', 'any multi-part body', 'detection only; wheel arches excluded', ['docs/F350_CLEANUP.md'], '2026-11-04')
rec('COR-005', 'Open slot between grille surround and hood front', 'Candidate C', 'Owner review of C', 'Closed', 'intersecting_or_disconnected_panels', ['grille', 'hood'], 'no panel spanned it', True,
    dict(), 'reusable', ['MF-R011'], 'same gap probe', 'covered by R011 tests', 'medium', 'any', 'detection only', ['docs/F350_CLEANUP.md'], '2026-11-04')
rec('COR-006', 'Hood front lip folded into shards', 'Candidate C', 'crumple at the front right', 'clean hood front edge', 'panel_edges', ['hood'], 'fit folded the surface back on itself', True,
    dict(), 'reusable', ['MF-R012'], 'knife-edge detector (dihedral > 160°)', 'synthetic fold test', 'medium', 'any surface', 'warning only; fix is a re-skin', ['docs/F350_CLEANUP.md'], '2026-11-04')
rec('COR-007', 'Lamp corner 4 cm proud of the fender', 'Candidate C', 'slab look', 'lamp flush', 'protrusions_around_lights', ['light_head_L/R'], 'box lamp placed from marks with 5.6 cm uncertainty', True,
    dict(proud_cm=4), 'f350_specific', [], 'set flush at the measured fender side', 'n/a', 'n/a', 'F-350 only', 'geometry edit', ['docs/F350_CLEANUP.md'], '2026-11-04')
rec('COR-008', 'Rear fenders and body arches were single-sided sheets with open edges', 'Candidate C', 'paper-thin', 'closed parts', 'mesh_validity', ['fender_RR/RL', 'body'], 'generator made single sheets', True,
    dict(open_edges_before=739, after=0), 'reusable', ['MF-R006'], 'open boundaries after a position weld; small holes filled automatically', 'R006 tests', 'high', 'any', 'large openings go to the owner', ['docs/F350_CLEANUP.md'], '2026-11-04')
rec('COR-009', 'Collapsed faces and touching CSG vertices', 'Candidate C', 'mesh audit', 'clean mesh', 'mesh_validity', ['wheels', 'steps', 'mirrors'], 'CSG output not welded', True,
    dict(zero_area_before=1344, after=24), 'reusable', ['MF-R007'], 'weld, drop collapsed faces only if no hole opens', 'R007 tests', 'high', 'any', 'needle slivers are warnings, not removed', ['docs/F350_CLEANUP.md'], '2026-11-04')
rec('COR-010', 'Ten closed parts with inverted normals', 'Candidate C', 'mesh audit', 'outward normals', 'mesh_validity', ['10 parts'], 'double flip after mirroring', True,
    dict(before=10, after=0), 'reusable', ['MF-R010'], 'negative volume -> invert', 'R010 tests', 'high', 'closed parts', 'open sheets cannot be judged', ['docs/F350_CLEANUP.md'], '2026-11-04')
rec('COR-011', 'Door trim buried 26 mm in the rear bumper', 'Candidate C', 'mesh audit', 'no hidden overlap', 'intersecting_or_disconnected_panels', ['door_trim', 'bumper_R'], 'placed on old body', True,
    dict(depth_mm=26), 'reusable', ['MF-R009'], 'overlap check both ways', 'R009 tests', 'high', 'closed parts', 'removal was a design call', ['docs/F350_CLEANUP.md'], '2026-11-04')
rec('COR-012', 'Shell rear window hidden 2 cm inside the shell', 'Candidate C', 'mesh audit', 'window on the surface', 'intersecting_or_disconnected_panels', ['shell_glass', 'camper_shell'], 'offset sign', True,
    dict(depth_mm=22), 'reusable', ['MF-R009'], 'overlap check; lift repair', 'R009 tests', 'high', 'closed parts', '', ['docs/F350_CLEANUP.md'], '2026-11-04')
# --- C4 rejected (identity lock)
rec('COR-013', 'C4 drifted toward a Defender/generic SUV', 'C4', 'Edgar 19:13Z "STOP FRONT-END DESIGN DRIFT"', 'Keep the truck identity; change only what the photos support', 'unwanted_changes',
    ['grille surround', 'headlights'], 'lamps set 14 cm back and grille surround deepened 16 cm to fit a new component', True, dict(lamp_setback_cm=14, surround_deepened_cm=16), 'reusable', ['MF-R013'],
    'every pass declares a change set; any other part that differs from the baseline is restored', 'R013 tests; transfer test', 'high', 'any revision of any asset', 'cannot judge whether a change inside the set is good', ['docs/F350_C4.md', 'memory: identity lock'], '2026-11-04')
# --- C5
rec('COR-014', 'Headlamp outer mark mispicked in photo B', 'C4/C5', 'n/a (found by trace)', 'correct mark', 'proportions', ['headlamp mark'], 'click on the inner edge', True,
    dict(mark_error_cm=14.8), 'reusable', [], 'two-view reprojection check of every mark (photo_trace.py)', 'C5 doc', 'medium', 'photo-marked assets', 'needs two views', ['docs/F350_C5.md'], '2026-11-04')
rec('COR-015', 'Bumper and lamps rebuilt from photo traces', 'C5', 'C4 rejected', 'real Super Duty proportions', 'proportions', ['bumper_F', 'light_head_L/R'], 'box primitives', True,
    dict(iou_A=[0.892, 0.927], landmark_median_cm=[1.8, 0.8]), 'f350_specific', [], 'traced geometry', 'C5 doc', 'n/a', 'F-350', 'geometry edit', ['docs/F350_C5.md'], '2026-11-04')
# --- C6 (owner's eight items, 20:45Z)
c6 = 'Edgar 20:45Z "very close, but not approved", eight items'
rec('COR-016', 'Windshield flat and 12-15 cm off its marks', 'C5', c6 + ' (1)', 'windshield on the two-view corners with curvature', 'windshield_and_pillars', ['windshield_*', 'body', 'window_frames'],
    'built flat from old body', True, dict(top_corner_cm=[6.2, 0.8]), 'f350_specific', ['MF-R015'], 'facet detector flags coarse faces on curved panels; the curvature fit itself is not general yet', 'C6 doc', 'medium', 'curved glass', 'plan sag inferred', ['docs/F350_C6.md'], '2026-11-04')
rec('COR-017', 'Flare rear leg hanging in free air, see-through gap to the door', 'C5', c6 + ' (2)', 'flare attached', 'intersecting_or_disconnected_panels', ['flare_FL/FR', 'body'], 'fender corner missing under the leg', True,
    dict(), 'reusable', ['MF-R011'], 'see-through probe', 'R011 on C5 vs C6', 'medium', 'any', 'restoration shape inferred', ['docs/F350_C6.md'], '2026-11-04')
rec('COR-018', 'Roof lights 5-11 cm off their marks', 'C5', c6 + ' (3)', 'on marks', 'proportions', ['light_roof*'], 'placed on old roof', True, dict(cm=[[7.1, 1.1], [10.4, 1.7], [11.0, 1.3]]),
    'f350_specific', [], 'landmark gate', 'C6 doc', 'high', 'F-350', '', ['docs/F350_C6.md'], '2026-11-04')
rec('COR-019', 'Black frame filling the cab-to-shell gap, 25 mm into the cab glass', 'C5', c6 + ' (4)', 'gap open again', 'intersecting_or_disconnected_panels', ['light_brake3_af910c', 'cab_glass'], 'a wrong part', True,
    dict(depth_mm=24.7), 'reusable', ['MF-R009'], 'detected; the automatic repair cannot tell a wrong part from a misplaced one (it clears the overlap by shrinking the frame)', 'tests F350 origin R009', 'medium', 'closed parts', 'removal needs the owner', ['docs/F350_C6.md'], '2026-11-04')
rec('COR-020', 'Slot under each lamp and lamp-to-flare pocket', 'C5', c6 + ' (5b, 5c)', 'closed front', 'protrusions_around_lights', ['light_head_L/R', 'bumper_F', 'flare'], 'no panel behind the lamp edge', True,
    dict(slot_cm='1-5', pocket_depth_m=4.1), 'reusable', ['MF-R011'], 'pocket and see-through probes', 'tests F350 origin R011 (6 cells on C5, 0 on C6)', 'medium', 'any', 'closing panel shapes inferred', ['docs/F350_C6.md'], '2026-11-04')
rec('COR-021', 'Hidden lamp housing 19-20 mm into the fender top', 'C5', c6 + ' (5d)', 'no overlap', 'intersecting_or_disconnected_panels', ['light_head_L/R', 'fender_top_L/R'], 'housing built to the lamp outline, fender to the hood shut line', True,
    dict(depth_mm=[18.9, 20.1]), 'reusable', ['MF-R009'], 'automatic: the less visible part gives way, compressed along the clearing axis, mesh-damage guard', 'tests F350: both housings cleared automatically', 'high', 'closed parts', 'adds triangles in the hidden part', ['docs/F350_C6.md'], '2026-11-04')
rec('COR-022', 'Fascia corner 4-8 cm ahead of the bumper face', 'C5', c6 + ' (5a)', 'behind the bumper', 'protrusions_around_lights', ['body'], 'old game body vertices', True, dict(cm='4-8'),
    'f350_specific', [], 'vertices pulled back', 'C6 doc', 'n/a', 'F-350', '', ['docs/F350_C6.md'], '2026-11-04')
rec('COR-023', 'Mirror arms at the wrong height; old mark was the foot', 'C5', c6 + ' (6)', 'mirrors from photos', 'mirrors', ['mirror_L/R'], 'mark on the foot, not the head', True, dict(arm_root_y=[0.86, 0.75]),
    'reusable', ['MF-R014', 'MF-R016'], 'symmetry and attachment checks; the mirror shape itself is traced per vehicle', 'R014/R016 tests', 'medium', 'paired parts', 'head depth inferred', ['docs/F350_C6.md'], '2026-11-04')
# --- engine lessons found while making C6
rec('COR-024', 'Audit missed C5 overlaps (one direction only)', 'C5', 'n/a (found in C6 work)', 'audit both ways', 'intersecting_or_disconnected_panels', [], 'one-way sampling by part order', True, dict(missed_mm=[19, 20, 25]),
    'reusable', ['MF-R009'], 'sample both directions', 'tests F350 origin R009', 'high', 'any', '', ['docs/F350_C6.md'], '2026-11-04')
rec('COR-025', 'Fragments removed before welding opened 6 holes', 'C6 draft', 'n/a', 'judge after the weld', 'mesh_validity', ['window_frames'], 'connectivity judged on the unwelded mesh', True, dict(holes_opened=6),
    'reusable', ['MF-R008'], 'floating = welded component, small, and clear of everything', 'tests F350: window frames not flagged', 'high', 'any', '', ['docs/F350_C6.md'], '2026-11-04')
rec('COR-026', 'Large housing faces could not follow a local clamp', 'C6 draft', 'n/a', 'refine before deforming', 'mesh_validity', ['light_head_L/R'], 'faces bigger than the clamp region', True, dict(),
    'reusable', ['MF-R009'], 'conforming refinement of the region before any push', 'R009 tests', 'high', 'any', 'adds triangles', ['docs/F350_C6.md'], '2026-11-04')
# --- C7 brief (21:42Z, eight screenshots not received)
c7 = 'Edgar 21:42Z "C6 IS NOT APPROVED", priorities 1-5 (marked screenshots not received)'
rec('COR-027', 'Triangular protrusions and strips above the headlights; hood boundaries', 'C6', c7 + ' P1', 'shared interface curves, no protrusions', 'protrusions_around_lights', ['hood', 'fender_top_L/R', 'light_head_L/R', 'grille_shroud'],
    'not established for each mark (screenshots missing)', False, dict(), 'reusable', ['MF-R012', 'MF-R011'], 'knife-edge and gap probes locate them', 'see C7 report', 'medium', 'any', 'without the marks, matches are by location', ['docs/F350_C7.md'], '2026-11-04')
rec('COR-028', 'Oversized triangles and interior-looking faces at the A-pillars', 'C6', c7 + ' P2', 'clean pillar surfaces', 'windshield_and_pillars', ['body', 'window_frames', 'windshield_*'], 'C6 moved the cab front with a field over coarse faces', False, dict(),
    'reusable', ['MF-R015', 'MF-R012'], 'facet and knife detectors; refine-before-deform', 'see C7 report', 'medium', 'any', '', ['docs/F350_C7.md'], '2026-11-04')
rec('COR-029', 'Mirror housings, arms and brackets must attach to the doors', 'C6', c7 + ' P3', 'attached assemblies', 'mirrors', ['mirror_L/R'], 'not established', False, dict(),
    'reusable', ['MF-R016', 'MF-R014'], 'attachment and symmetry checks', 'see C7 report', 'medium', 'any', '', ['docs/F350_C7.md'], '2026-11-04')
rec('COR-030', 'Mesh validation checklist (floating, overlaps, open, normals, slivers, broken edges, unintended changes)', 'C6', c7 + ' P4', 'all checked, no surface over defects', 'mesh_validity', ['affected parts'],
    'n/a', True, dict(), 'reusable', ['MF-R006', 'MF-R007', 'MF-R008', 'MF-R009', 'MF-R010', 'MF-R013'], 'the Apprentice pass runs this list on every model', 'pipeline report', 'high', 'any', '', ['docs/F350_C7.md'], '2026-11-04')

if __name__ == '__main__':
    tr = os.path.join(D, 'transfer_results.json')
    res = json.load(open(tr)) if os.path.exists(tr) else {}
    for c in C:
        u = [res[r] for r in c['rule_ids'] if r in res]
        if u:
            c['test_unseen'] = u
            c['learned'] = c['classification'] == 'reusable' and any(x.get('improved') for x in u)
        json.dump(c, open(os.path.join(D, 'corrections', c['id'] + '.json'), 'w'), indent=1)
    k = {}
    for c in C: k[c['classification']] = k.get(c['classification'], 0) + 1
    print(len(C), 'records', k, 'learned', sum(c['learned'] for c in C))
