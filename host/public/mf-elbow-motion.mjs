// Read-only prerequisite to strain metrics. A signed runner hashes the actual
// imported bytes, selects reviewed anchors from the original topology, and
// samples the renderer's joints and skinned positions in the same coordinates.
const isHash = /^[0-9a-f]{64}$/;
const vector = v => v?.length === 3 && Array.from(v).every(Number.isFinite);
const sub = (a,b) => Array.from(a,(v,i)=>v-b[i]);
const length = v => Math.hypot(...v);
const limit = (v,lo,hi) => Number.isFinite(v) && v>=lo && v<=hi;
const p95 = v => v.sort((a,b)=>a-b)[Math.ceil(v.length*.95)-1];
function check(ok, reason) { if (!ok) throw new TypeError('Elbow motion: '+reason); }

export function verifyElbowMotion({expectedSha256,actualSha256, anchors, vertexCount,
  readJoints, readSkinned, predictFromSegment, requestedDegrees, angleToleranceDegrees, maxRelativeError}) {
  check(isHash.test(expectedSha256||'') && expectedSha256===actualSha256,'export changed');
  check(Number.isSafeInteger(vertexCount)&&vertexCount>0,'invalid vertex count');
  check(limit(requestedDegrees,0,180) && limit(angleToleranceDegrees,0,15) &&
    limit(maxRelativeError,0,.25),'invalid measurement bounds');
  const joints=readJoints();
  check(Array.isArray(joints)&&joints.length===3&&joints.every(vector),'invalid joints');
  const [shoulder,elbow,wrist]=joints;
  const upper=sub(elbow,shoulder), lower=sub(wrist,elbow);
  const lengths=[length(upper),length(lower)];
  check(lengths.every(n=>Number.isFinite(n)&&n>1e-8),'degenerate limb');
  const cosine=upper.reduce((s,x,i)=>s+x/lengths[0]*(lower[i]/lengths[1]),0);
  // A straight arm is 0 degrees, not the interior joint angle (180).
  const observedDegrees=Math.acos(Math.max(-1,Math.min(1,cosine)))*180/Math.PI;
  const used=new Set();
  const attachment={};
  for(const [i,segment] of ['proximal','distal'].entries()){
    const ids=anchors?.[segment];
    check(Array.isArray(ids)&&ids.length>=4&&ids.length<=128,'missing reviewed '+segment+' anchors');
    const errors=ids.map(id=>{
      check(Number.isSafeInteger(id)&&id>=0&&id<vertexCount&&!used.has(id),'invalid or repeated anchor');
      used.add(id);
      const actual=readSkinned(id), expected=predictFromSegment(segment,id);
      check(vector(actual)&&vector(expected),'invalid anchor position');
      const error=length(sub(actual,expected))/lengths[i];
      check(Number.isFinite(error),'unbounded attachment error');
      return error;
    });
    attachment[segment]={samples:errors.length,relativeP95:p95(errors),relativeMax:Math.max(...errors)};
  }
  const bendObserved=Math.abs(observedDegrees-requestedDegrees)<=angleToleranceDegrees;
  const skinAttached=Object.values(attachment).every(a=>a.relativeMax<=maxRelativeError);
  return {requestedDegrees,observedDegrees,bendObserved,skinAttached,attachment,
    strainEvidenceEligible:bendObserved&&skinAttached};
}
