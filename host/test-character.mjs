// Animal characters (mf-character.js): what the server keeps for look.character, and that the Workbench wires it in.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { cleanCharacter, isPlainCharacter, cleanLookDoc } from './public/mf-look.mjs';

test('character look keeps known words, colours and head size only', () => {
  const c = cleanCharacter({ stance: 'up', head: 9, layers: { hat: 'tophat', eyes: 'none', neck: 'Bad Word', 'x y': 'cap' }, colors: { hat: '#AABBCC', neck: 'red' } });
  assert.deepEqual(c, { stance: 'up', head: 1.4, layers: { hat: 'tophat' }, colors: { hat: '#aabbcc' } });
  assert.equal(cleanCharacter({ stance: 'fly' }).stance, 'four');
  assert.equal(cleanCharacter(null), null);
  assert.ok(isPlainCharacter(cleanCharacter({})));
  assert.ok(!isPlainCharacter(cleanCharacter({ layers: { hat: 'cap' } })));
});
test('a saved look carries the character next to paint and outfit, plain characters are dropped', () => {
  const doc = cleanLookDoc({ parts: {}, regions: [], character: { stance: 'up', layers: { neck: 'bowtie' } } });
  assert.deepEqual(doc.character, { stance: 'up', head: 1, layers: { neck: 'bowtie' }, colors: {} });
  assert.equal(cleanLookDoc({ parts: {}, regions: [], character: { stance: 'four' } }).character, undefined);
});
test('Workbench has the Character menu item and runs it around the clips', async () => {
  const h = await readFile(new URL('./public/workbench/index.html', import.meta.url), 'utf8');
  assert.match(h, /id="mfchar-open"/); assert.match(h, /key:'character'/);
  assert.match(h, /charPanel\.before\(\);if\(mixer\)/); assert.match(h, /charPanel\.after\(dt\)/);
  assert.match(h, /charPanel\.attach\(root/); assert.match(h, /charPanel\.detach\(\)/);
  const js = await readFile(new URL('./public/mf-character.js', import.meta.url), 'utf8');
  for (const k of ['tophat', 'cap', 'cowboy', 'party', 'crown', 'glasses', 'shades', 'bowtie', 'scarf', 'backpack']) assert.match(js, new RegExp('\\b' + k + '\\('), k);
});
