// Read-only pose diagnostics for an exact, reviewed export. No parts are inferred,
// no weights are changed, and a metrics pass is never an approval.
const hash = /^[0-9a-f]{64}$/;
const maxTriangles = 5000;
const finite3 = v => v?.length === 3 && Array.from(v).every(Number.isFinite);
const sub = (a,b) => a.map((n,i) => n-b[i]);
const norm = a => Math.hypot(...a);
const area = (a,b,c) => {
  const [x,y,z] = sub(b,a), [u,v,w] = sub(c,a);
  return Math.hypot(y*w-z*v,z*u-x*w,x*v-y*u);
};
const percentile = (values,p) => values.slice().sort((a,b)=>a-b)[Math.round((values.length-1)*p)];
function requireThat(ok, why) { if (!ok) throw new TypeError('Elbow audit: '+why); }

// The trusted runner must hash the bytes it actually imports, not trust a client field.
// readIndex/vertex are local adapters to the renderer's indexed skinned mesh.
// elbowFaces contains reviewed triangle offsets, never selected from the observed deformation.
export function measureElbow({ expectedSha256, actualSha256, elbowFaces, indexCount,
  readIndex, readRest, poses, referenceLength }) {
  requireThat(hash.test(expectedSha256||'') && expectedSha256 === actualSha256, 'export changed');
  requireThat(Number.isSafeInteger(indexCount) && indexCount>0 && indexCount%3===0, 'indexed triangles required');
  requireThat(Number.isFinite(referenceLength)&&referenceLength>0, 'invalid reference length');
  requireThat(Array.isArray(elbowFaces) && elbowFaces.length>=24 && elbowFaces.length<=maxTriangles &&
    new Set(elbowFaces).size===elbowFaces.length && elbowFaces.every(f=>Number.isSafeInteger(f)&&f>=0&&f<indexCount/3),
    'missing or invalid reviewed elbow patch');
  requireThat(Array.isArray(poses)&&poses.length>=1&&poses.length<=64, 'pose count out of range');

  const rest = new Map(), edges = new Map(), tris = [];
  const edgeFloor = referenceLength * 1e-5;
  const areaFloor = referenceLength ** 2 * 1e-9;
  for (const f of elbowFaces) {
    const ids = [0,1,2].map(i=>readIndex(f*3+i));
    requireThat(ids.every(i=>Number.isSafeInteger(i)&&i>=0), 'invalid vertex index');
    for(const id of ids) if(!rest.has(id)) {
      const p=readRest(id); requireThat(finite3(p),'invalid rest vertex'); rest.set(id,Array.from(p));
    }
    const [a,b,c]=ids.map(i=>rest.get(i)), A=area(a,b,c);
    if (A>areaFloor) tris.push([ids,A]);
    for (const [i,j] of [[0,1],[0,2],[1,2]]) {
      const [lo,hi]=[ids[i],ids[j]].sort((x,y)=>x-y), key=lo+':'+hi;
      if (edges.has(key)) continue;
      const length=norm(sub(rest.get(lo),rest.get(hi)));
      if(length>edgeFloor) edges.set(key,[lo,hi,length]);
    }
  }
  requireThat(tris.length>=24 && tris.length>=elbowFaces.length*.9 && edges.size>=24,
    'patch is too small or has degenerate rest geometry');
  return poses.map(pose=>{
    requireThat(typeof pose.label==='string' && pose.label.length>0 && pose.label.length<=48 &&
      typeof pose.sample==='function', 'invalid pose');
    pose.prepare?.();
    const out=new Map();
    for (const i of rest.keys()) {
      const p=pose.sample(i); requireThat(finite3(p),'invalid deformed vertex'); out.set(i,Array.from(p));
    }
    const ratios=[...edges.values()].map(([a,b,l])=>norm(sub(out.get(a),out.get(b)))/l);
    const areas=tris.map(([ids,a])=>area(...ids.map(i=>out.get(i)))/a);
    requireThat(ratios.every(Number.isFinite)&&areas.every(Number.isFinite),'unbounded deformed metrics');
    return {pose:pose.label, triangles:tris.length, edges:edges.size,
      edgeP05:percentile(ratios,.05), edgeP95:percentile(ratios,.95),
      areaP05:percentile(areas,.05), areaP95:percentile(areas,.95),
      areaBelowQuarter:areas.filter(a=>a<.25).length};
  });
}
