import json,collections,re
d=json.load(open('audit_counts.json' if __import__('os').path.exists('audit_counts.json') else 'counts.json'))
F=[('Broadleaf trees',r'flora\.tree|forest\.broadleaf'),('Conifers',r'flora\.conifer|forest\.pine'),('Shrubs, grass, flowers',r'flora\.(shrub|tuft)|alpine\.flowers|badlands\.brush|cosmic\.shrub'),
('Cacti and desert plants',r'cactus\.'),('Jungle plants',r'jungle\.(palm|rootTree|undergrowth|fern|broadleaf|tube|clump)'),('Swamp plants',r'bayou\.(cypress|palmetto|cattails|reeds|pads)'),
('Rocks and boulders',r'flora\.boulder|jungle\.(boulder|rock)|volcano\.boulder|alpine\.boulder|rift\.snowRock|rift\.snowbank'),
('Mountains, mesas, cliffs',r'forest\.mountain|desert\.mesa|volcano\.(spire|volcano)|jungle\.karst|tour_track\.peak|ruins\.stack|alpine\.cliff|cavern\.(pillar|fallCliff)|cosmic\.spire|skyisles\.(farIsland|island)'),
('Farm and ranch',r'heartland\.(field|silo|barn|bale|cow|windpump|turbine|elevator|waterTower)|alpine\.hayHut'),
('Fences, poles, wires',r'heartland\.(fence|wires|pole)|badlands\.chainFence'),
('Barriers and rails',r'forest\.barrierSeg|volcano\.rail|alpine\.wall|badlands\.hazardRow|jungle\.curbWall|neon\.sidewalk'),
('Houses and small buildings',r'roadtrip\.(house|cabin)|waterworld\.adobe|alpine\.(chalet|church)|bayou\.shack|rift\.polarHut|heartland\.(store|gasStation)|cavern\.mineCamp|volcano\.outpost'),
('Service stations',r'station\.buildStation'),
('Race venue',r'forest\.grandstand|circuitdress|derbydress'),
('Bridges, overpasses, rail',r'roadtrip\.(overpass|railway)|volcano\.(viaduct|lavaBridge)|rift\.trussBridge|heartland\.coveredBridge|bayou\.liftBridge|badlands\.trestle'),
('City towers and street props',r'neon\.'),
('Junk and industrial',r'badlands\.(tyres|carHulk|barrel|container|scrapPile|lattice|excavator)'),
('Animals',r'heartland\.cow|bayou\.(gator|egret)'),
]
def fam(k):
  for n,p in F:
    if re.match(p,k): return n
  return 'Themed world kit'
out={};tot=collections.defaultdict(lambda:[0,0,0])
for id,r in d.items():
  c=collections.defaultdict(lambda:[0,0])
  for k,(n,t) in r['calls'].items():
    if t==0: continue
    f=fam(k);c[f][0]+=n;c[f][1]+=t
  for p,n in r['props'].items(): c['GLB props (already real models)'][0]+=n
  out[id]=dict(c)
  for f,(n,t) in c.items(): tot[f][0]+=n;tot[f][1]+=t;tot[f][2]+=1
json.dump(out,open('fam.json','w'),indent=1)
for f,v in sorted(tot.items(),key=lambda x:-x[1][1]): print(f'{f:32s} pieces {v[0]:7d}  tris {v[1]/1e6:6.2f}M  maps {v[2]}  avg tris/piece {v[1]/max(v[0],1):.0f}')
