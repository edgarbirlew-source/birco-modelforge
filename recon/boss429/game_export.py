"""Boss 429 -> car-game (Cross Country Chaos) files, in one command.

Builds the two game files from a Boss 429 spec with the pony builder's game switches (fine shut lines, PFX-M11) and renames
everything that carries the maker's name (the game's no-maker-names rule, car-game test/pony_cars.js):
  root node 'boss_429' -> 'bigblock_69', scene extras vehicle/car -> 'bigblock_69'.

  python3 recon/boss429/game_export.py <spec.json> <out_dir> [--decals]
    -> <out_dir>/bigblock69.glb     LOD0  --q=1.0 --qbody=1.2 --game  (about 214k tris, under car-game's 220k cap with modelLo)
    -> <out_dir>/bigblock69_lo.glb  rivals --q=0.6 --qbody=0.75 --game (about 110k)

The v7 "BOSS 429" fender lettering is brand script on the badge layer. A game file always has that layer removed
(engine/vehicle/badges.py), including when --decals was passed: the workbench keeps the script, the game file does not.

v6 (shipped 2026-11-28): spec = recon/boss429/v6/spec_boss429_v6.json. To swap in a later version (v7...), run this with that
version's spec, copy both files over car-game assets/vehicles/bigblock69*.glb and bump modelDate on 74_bigblock_69 in
src/vehicles.js (a date in the past, newer than the old one).
"""
import json, os, re, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDER = os.path.join(HERE, '..', 'pony_v2', 'pony_g1.py')
LODS = {'bigblock69.glb': ['--q=1.0', '--qbody=1.2'], 'bigblock69_lo.glb': ['--q=0.6', '--qbody=0.75']}
NEW = 'bigblock_69'


def rename(path):
    raw = open(path, 'rb').read()
    n = struct.unpack('<I', raw[12:16])[0]
    j = json.loads(raw[20:20 + n]); rest = raw[20 + n:]
    for nd in j.get('nodes', []):
        if re.search('decal', nd.get('name', ''), re.I): nd['name'] = 'fender_decal'
        elif re.search('boss', nd.get('name', ''), re.I): nd['name'] = NEW
    sc = j['scenes'][j.get('scene', 0)]
    if sc.get('name') and re.search('boss', sc['name'], re.I): sc['name'] = NEW
    ex = sc.get('extras', {})
    if 'birco' in ex:
        b = json.loads(ex['birco']); b['vehicle'] = NEW; b['car'] = NEW; ex['birco'] = json.dumps(b)
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    if re.search(rb'ford|mustang|boss|shelby|cobra|emblem|badge|logo', js, re.I):
        sys.exit(f'{path}: a maker name is still in the file')
    body = struct.pack('<II', len(js), 0x4E4F534A) + js + rest
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 12 + len(body)) + body)


def main():
    spec, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    sp = json.load(open(spec))
    if '--decals' not in sys.argv and sp.pop('decal_boss', None) is not None:
        spec = os.path.join(out, 'game_spec.json'); json.dump(sp, open(spec, 'w'))
    for f, q in LODS.items():
        p = os.path.join(out, f)
        subprocess.run([sys.executable, BUILDER, p, '--car=boss429', *q, '--game', '--spec', spec], check=True,
                       stdout=subprocess.DEVNULL)
        # brand script is a badge__ node; take the layer off before the maker-name rename
        sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
        from engine.vehicle.badges import strip_file, assert_game_clean
        strip_file(p, p)
        rename(p)
        assert_game_clean(p)
        print('wrote', p)


if __name__ == '__main__':
    main()
