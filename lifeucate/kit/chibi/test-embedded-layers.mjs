import assert from 'node:assert/strict';
import test from 'node:test';
import { embeddedLayerRoots } from './embedded-layers.mjs';

test('groups distinct authored hair pieces as one usable Workbench option', () => {
  const nodes=[{name:'headBone'},{name:'hair_front',mesh:0,skin:0,extras:{mf_layer:'hair',mf_part:'hair_front'}},
    {name:'face',mesh:1,skin:0,extras:{mf_layer:'body',mf_part:'face'}},
    {name:'hair_rear',mesh:2,skin:0,extras:{mf_layer:'hair',mf_part:'hair_rear'}},
    {name:'other',mesh:3,extras:{mf_layer:'unknown'}}];
  const original=structuredClone(nodes);
  const roots=embeddedLayerRoots(nodes,[1,2,3,4]);
  assert.deepEqual(roots,[5,6,4]);
  assert.deepEqual(nodes.slice(0,5),original);
  const runtimeOptions=roots.map(i=>nodes[i]).filter(n=>n.extras?.mf_layer&&n.extras?.mf_option);
  assert.deepEqual(runtimeOptions.map(n=>[n.extras.mf_layer,n.extras.mf_option,n.children]),[['hair','authored',[1,3]],['body','authored',[2]]]);
  assert.equal(new Set(runtimeOptions.flatMap(n=>n.children)).size,3);
  assert.deepEqual(embeddedLayerRoots(nodes,[]),[]);
});
