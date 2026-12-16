// Convert authored part nodes to the embedded layer-option shape the Workbench registers.
// Keep original node indices and identity transforms, joints and skin weights untouched.
const LABELS = Object.freeze({body:'Body', hands:'Hands', hair:'Hair', top:'Top', bottoms:'Bottoms', shoes:'Shoes', acc:'Accessories'});
export function embeddedLayerRoots(nodes, meshRoots) {
  const result=[], groupByLayer=new Map();
  for (const i of meshRoots) {
    const part=nodes[i], layer=part?.extras?.mf_layer;
    if (!Object.hasOwn(LABELS,layer)) {result.push(i);continue;}
    let group=groupByLayer.get(layer);
    if (!group) {
      group={name:'outfit_as_modelled_'+layer,children:[],extras:{mf_layer:layer,mf_option:'authored',mf_label:LABELS[layer]+' as modelled',mf_default:true}};
      groupByLayer.set(layer,group);result.push(nodes.length);nodes.push(group);
    }
    group.children.push(i);
  }
  return result;
}
