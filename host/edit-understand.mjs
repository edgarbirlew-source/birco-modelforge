/* Edit with instructions, understood by Claude (2026-11-28, Edgar: "The API needs to be used right here as well so
   that I understand what I'm saying"). The word reader in edit-plan.mjs runs first. When it leaves part of the request
   undone, Claude reads the owner's words with this model's part list (and what was circled) and rewrites them into
   plain commands the word reader runs, naming parts exactly. When the ask needs something no in-app edit can do,
   Claude says so and writes a short brief for a rebuild. Server side only: the key stays in the environment, is never
   logged and never reaches the browser. Without a key (or if the call fails) the word reader's answer stands. */
import { client } from './builds.mjs';
import { bbox } from './edit-engine.mjs';

const SCHEMA = { type: 'object', additionalProperties: false, required: ['understood', 'commands', 'rebuild_needed', 'rebuild_brief'], properties: {
  understood: { type: 'string', description: 'One plain sentence: what the owner wants, naming the parts in everyday words.' },
  commands: { type: 'array', items: { type: 'string' }, description: 'Plain commands the editor can run, one change each, using exact part names from the list. Empty if none apply.' },
  rebuild_needed: { type: 'boolean', description: 'True only when part of the ask cannot be done with these commands at all.' },
  rebuild_brief: { type: 'string', description: 'If rebuild_needed: what a rebuild must add or change, in two or three sentences. Otherwise empty.' },
} };

const COMMANDS = [
  'add more detail to <part>   (splits every triangle into four: smoother curves, finer mesh; "add a lot more detail to <part>" does it twice)',
  'make <part> 10% bigger | wider | narrower | taller | shorter | longer   (also "5 cm wider", "2 inches taller")',
  'move <part> up | down | forward | back | left | right 3 cm',
  'smooth <part>   ("smooth <part> a lot" / "slightly")',
  'round the top edges of <part> | taper the sides of <part> | slope the back of <part> | slope the windshield | chop the roof 5 cm',
  'blend <part> into <part> | attach <part> | square up <part> | close the open seam',
  'paint <part> red | #1a3c6e',
  'make <part> chrome | matte | glossy | brushed metal | rubber | see-through | darker',
  'remove <part>',
  'keep <part>   (lock it so nothing else changes it)',
];

const SYSTEM = 'You turn the owner\'s everyday words into edits for ModelForge, a 3D model editor for a racing game\'s cars and scenery. ' +
  'The editor only understands the commands listed below. Rewrite the whole request (including any parts the plain word reader already handled) as those commands, ' +
  'naming parts exactly as they appear in the part list. Work out which parts the owner means from their words, the part names and sizes, and what they circled. ' +
  'Plural words mean every matching part ("the cacti" = every cactus plant). ' +
  'When parts come in game versions (names with lod0, lod1, lod2), detail and shape changes go on the lod0 detail versions only, unless the owner names the game versions. ' +
  'Vague asks map to the nearest real change: "more detail", "looks low-poly", "too simple", "less computer generated" = add more detail; "lumpy", "wavy" = smooth; "too small" = bigger; "too shiny" = matte. ' +
  'If the ask needs something these commands cannot make (new shapes such as spines, flowers, ribs, extra parts, a different design, or a better match to photos), ' +
  'still give the commands that help, set rebuild_needed and write a short brief of what the rebuild must add. Never invent part names. Never give a command the editor does not list.';

export function partList(doc, max = 250) {
  const live = doc.parts.filter(p => !p.removed);
  const rows = live.slice(0, max).map(p => { const b = bbox([p]), tris = p.prims.reduce((n, q) => n + q.idx.length / 3, 0), mat = doc.json.materials?.[p.prims[0]?.material]?.name;
    return `${p.name}: ${b.size.map(v => v.toFixed(2)).join(' x ')} m, ${tris} triangles${mat ? ', material ' + mat : ''}`; });
  if (live.length > max) rows.push(`(${live.length - max} more parts not listed)`);
  return rows.join('\n');
}

/* Returns { understood, commands, rebuild: brief|null, by: 'Claude' } or null when Claude is not available. */
export async function understandEdit({ text, doc, title, circled = [], notDone = [] }) {
  const c = await client().catch(() => null); if (!c) return null;
  try {
    const user = `Model: ${title || 'this model'}\nParts (name: width x height x length, triangles, material):\n${partList(doc)}\n` +
      (circled.length ? `The owner circled: ${circled.join(', ')}\n` : '') +
      (notDone.length ? `The plain word reader could not do: ${notDone.map(d => `"${d.text}" (${d.reason})`).join('; ')}\n` : '') +
      `\nCommands the editor understands:\n${COMMANDS.map(s => '- ' + s).join('\n')}\n\nThe owner typed: "${text}"`;
    const r = await c.beta.messages.create({
      model: 'claude-opus-5-5', max_tokens: 3000, betas: ['server-side-fallback-2026-07-01'], fallbacks: 'default',
      output_config: { effort: 'low', format: { type: 'json_schema', schema: SCHEMA } },
      system: SYSTEM, messages: [{ role: 'user', content: user }],
    });
    if (r.stop_reason === 'refusal') throw new Error('declined');
    const o = JSON.parse(r.content.find(b => b.type === 'text').text);
    const commands = (Array.isArray(o.commands) ? o.commands : []).map(s => String(s).replace(/\s+/g, ' ').trim().slice(0, 300)).filter(Boolean).slice(0, 12);
    return { understood: String(o.understood || '').slice(0, 300), commands, rebuild: o.rebuild_needed ? String(o.rebuild_brief || '').slice(0, 600) || 'A rebuild is needed for what the editor cannot change.' : null, by: 'Claude' };
  } catch (e) { console.log('mf-edit understand fell back to the word reader: ' + String(e?.status || e?.name || 'error')); return null; }
}
