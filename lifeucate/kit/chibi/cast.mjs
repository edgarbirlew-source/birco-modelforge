/* Cast and compose: the hero and six outfit and hair variants, built from swappable parts on one skeleton and one atlas.
   compose(spec) returns the skinned Mesh (one draw call) plus the part list used. */
import * as THREE from 'three';
import { Mesh, V } from './mesh.mjs';
import { buildHead } from './head.mjs';
import { HAIR, HEADWEAR, FACIAL } from './hair.mjs';
import { buildHand, buildShoe, mirrorX, shoeDefs } from './extremities.mjs';
import { buildBody, EXTRAS } from './body.mjs';
import { ARM, LEG, HEAD_C, bonePos } from './rig.mjs';
import { buildHeroBody, buildChunkyShoe } from './hero.mjs';
const hairCellOf = (s) => s.hair.color;
export const headMatrix = (hs) => new THREE.Matrix4().makeTranslation(0, 1.05, 0).multiply(new THREE.Matrix4().makeScale(hs, hs, hs)).multiply(new THREE.Matrix4().makeTranslation(0, HEAD_C, 0));
export const handMatrix = (side) => { const s = side === 'l' ? 1 : -1, wr = bonePos('hand_' + side), foD = V(ARM.fo.x * s, ARM.fo.y, ARM.fo.z); return new THREE.Matrix4().compose(wr, new THREE.Quaternion().setFromUnitVectors(V(0, -1, 0), foD), V(1.4, 1.4, 1.4)); };
export function partsOf(spec) {
  const out = []; const hc = spec.hair && spec.hair.style !== 'none' ? HAIR[spec.hair.style](spec.hair.color, Object.assign({ lod: spec.lod }, spec.hair)) : null;
  if (hc) out.push({ slot: 'hair', id: spec.hair.style, mesh: hc, bone: 'head', frame: 'head' });
  if (spec.headwear) out.push({ slot: 'head', id: spec.headwear.style, mesh: HEADWEAR[spec.headwear.style](spec.headwear.color, spec.headwear.color2), bone: 'head', frame: 'head' });
  if (spec.facial) out.push({ slot: 'facial', id: spec.facial.style, mesh: FACIAL[spec.facial.style](spec.facial.color), bone: 'head', frame: 'head' });
  return out;
}
export function compose(spec) {
  const M = new Mesh(), hm = headMatrix(spec.headS || 1), skin = 'skin' + spec.skin;
  if (!spec.browCell) spec.browCell = spec.hair && spec.hair.color || 'hair_darkbrown';
  if (spec.hero) M.add(buildHeroBody(spec, { lod: spec.lod })); else M.add(buildBody(spec));
  const ob = { color: null, b: spec.build || 1, grow: spec.outfit.top.grow || 0, skin, wide: spec.outfit.bottom.wide };
  (spec.hero ? [] : (spec.outfit.extras || [])).forEach((e) => { const [name, color, opt] = Array.isArray(e) ? e : [e, null]; const x = new Mesh(); EXTRAS[name](x, Object.assign({}, ob, { color: color || spec.outfit.top.color }, opt || {})); M.add(x); });
  M.add(buildHead(spec, 'head'), hm, 'head');
  const parts = partsOf(spec); parts.forEach((p) => M.add(p.mesh, hm, 'head'));
  const handM = buildHand({ cell: skin });
  M.add(handM, handMatrix('l'), 'hand_l'); M.add(mirrorX(handM), handMatrix('r'), 'hand_r');
  if (spec.hero) { const shoe = buildChunkyShoe({ upper: 'green', sole: 'sole', accent: 'cream' }, spec.lod); const sm4 = (x) => new THREE.Matrix4().makeTranslation(x, 0, 0).multiply(new THREE.Matrix4().makeScale(1.16, 1.2, 1.24)); M.add(shoe, sm4(0.098), 'foot_l'); M.add(mirrorX(shoe), sm4(-0.098), 'foot_r'); } else { const [style, cols] = shoeDefs[spec.outfit.shoes]; const shoe = buildShoe(style, cols);
  const sm4 = (x) => new THREE.Matrix4().makeTranslation(x, 0, 0).multiply(new THREE.Matrix4().makeScale(1.42, 1.38, 1.5)); M.add(shoe, sm4(LEG.x), 'foot_l'); M.add(mirrorX(shoe), sm4(-LEG.x), 'foot_r'); }
  return { mesh: M, parts };
}
export const HERO = { id: 'milo', name: 'Milo (hero)', role: 'hero', skin: 2, eyes: 'brown', mouth: 'smile', smirk: 0.8, scale: 1.0, headS: 0.97, build: 1.14, hair: { style: 'curly_short', color: 'hair_darkbrown' },
  outfit: { top: { color: 'green', cuff: 'green_dark', hem: 'green_dark', grow: 0.1, sleeveGrow: 0.12, sleeve: 1 }, bottom: { color: 'denim', cuff: 'denim_light', wide: 1.2, sock: 'white' }, shoes: 'sneaker_green', extras: ['hood', 'pocket', 'drawstrings'] } };
export const VARIANTS = [
  { id: 'imani', name: 'Imani (track set, braids)', role: 'student', skin: 8, eyes: 'brown', mouth: 'smile', scale: 0.99, headS: 0.97, build: 1.0, hair: { style: 'braids_long', color: 'hair_black', bead: 'gold' },
    outfit: { top: { color: 'purple', cuff: 'purple_dark', hem: 'purple_dark', collar: 'purple_dark', grow: 0.06, sleeveGrow: 0.08, sleeve: 1, stripe: { color: 'white', arm: true, torso: true } }, bottom: { color: 'purple', stripe: 'white', wide: 1.12, cuff: 'purple_dark', sock: 'white' }, shoes: 'sneaker_white', extras: [] } },
  { id: 'teo', name: 'Teo (varsity jacket)', role: 'student', skin: 9, eyes: 'brown', mouth: 'smile', scale: 1.0, headS: 0.95, build: 1.22, hair: { style: 'curly_big', color: 'hair_black' },
    outfit: { top: { color: 'purple', sleeveColor: 'cream', cuff: 'purple_dark', hem: 'purple_dark', collar: 'purple_dark', grow: 0.1, sleeveGrow: 0.14, sleeve: 1 }, bottom: { color: 'charcoal', long: false, hemY: 0.4, wide: 1.2, sock: 'white' }, shoes: 'sneaker_purple', extras: [['vneck', null, { skin: 'cream' }]] } },
  { id: 'amira', name: 'Amira (hijab, floral tunic)', role: 'student', skin: 1, eyes: 'hazel', mouth: 'smile', scale: 0.99, headS: 0.97, build: 1.0, hair: { style: 'none', color: 'hair_black' }, browCell: 'hair_darkbrown', headwear: { style: 'hijab', color: 'rose', color2: 'rose_dark' },
    outfit: { top: { color: 'cream', tile: 'floral_cream', rep: 1, armRep: 1, cuff: 'orange', hem: 'orange', grow: 0.08, sleeveGrow: 0.1, sleeve: 1 }, bottom: { color: 'denim_light', wide: 1.1, cuff: 'denim', sock: 'white' }, shoes: 'sneaker_white', extras: [['tunic', 'cream', { tile: 'floral_cream', hem: 'orange' }]] } },
  { id: 'mei', name: 'Mei (nurse scrubs)', role: 'nurse', skin: 1, eyes: 'brown', mouth: 'grin', scale: 1.07, headS: 0.92, build: 0.92, hair: { style: 'bun', color: 'hair_black' },
    outfit: { top: { color: 'scrub', cuff: 'scrub_dark', hem: 'scrub_dark', grow: 0.06, sleeveGrow: 0.08, sleeve: 0.42 }, bottom: { color: 'scrub', wide: 1.1, cuff: 'scrub_dark', sock: 'white' }, shoes: 'sneaker_white', extras: [['vneck', null, { skin: 'skin1' }], 'stethoscope'] } },
  { id: 'rosa', name: 'Rosa (site lead, hard hat)', role: 'builder', skin: 5, eyes: 'brown', mouth: 'grin', scale: 1.07, headS: 0.92, build: 1.0, hair: { style: 'curly_long', color: 'hair_black', drop: 1 }, headwear: { style: 'hardhat', color: 'hat_yellow', color2: 'hat_yellow_dark' },
    outfit: { top: { color: 'grey', cuff: 'charcoal', hem: 'charcoal', grow: 0.04, sleeveGrow: 0.1, sleeve: 0.5 }, bottom: { color: 'khaki', wide: 1.18, cuff: 'khaki_dark', sock: 'white' }, shoes: 'boot_tan', extras: [['vest', 'hivis'], ['belt', 'leather'], 'tool_pouch', ['cargo_pocket', 'khaki_dark', { wide: 1.18 }]] } },
  { id: 'marcus', name: 'Marcus (gardener, straw hat)', role: 'gardener', skin: 10, eyes: 'brown', mouth: 'smile', scale: 1.09, headS: 0.92, build: 1.3, hair: { style: 'buzz', color: 'hair_black' }, facial: { style: 'beard', color: 'hair_black' }, headwear: { style: 'straw', color: 'straw', color2: 'leather_dark' },
    outfit: { top: { color: 'red', tile: 'plaid_red', rep: 1, armRep: 1, cuff: 'red_dark', grow: 0.08, sleeveGrow: 0.1, sleeve: 0.9 }, bottom: { color: 'denim', wide: 1.2, cuff: 'denim_light', sock: 'white' }, shoes: 'boot_brown', extras: [['bib', 'denim']] } },
];
export const HERO2 = Object.assign({}, HERO, { id: 'milo', name: 'Milo (hero v2, painted)', hero: true, skin: 3, headS: 0.72, mouth: 'smile', armLen: [0.17, 0.15], hair: { style: 'hero_wavy', color: 'hair_darkbrown' } });
export const CAST = [HERO, ...VARIANTS];
