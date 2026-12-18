import assert from 'node:assert/strict';
import {test} from 'node:test';
import sharp from 'sharp';
import {sheetFigures} from './sheet_figures.mjs';
import {chooseSheetViews, prepareTurnaroundViews, sheetIntakeRoute, sheetVisionClient, configuredTurnaroundClient} from './turnaround_preprocessor.mjs';

// A made-up turnaround sheet: transparent background with a soft glow, a title pill, a height
// ruler, and four poses of one figure, each with a cyan caption pill touching the head.
const W = 1200, H = 900;
const person = (x, y, s, facing) => {
  const nose = facing === 'left' ? -1 : facing === 'right' ? 1 : 0;
  return `<g fill="#3a5f9e">
    <ellipse cx="${x + nose * 6 * s}" cy="${y + 30 * s}" rx="${22 * s}" ry="${26 * s}"/>
    <rect x="${x - 10 * s}" y="${y + 48 * s}" width="${20 * s}" height="${16 * s}"/>
    <rect x="${x - 30 * s}" y="${y + 58 * s}" width="${60 * s}" height="${120 * s}" rx="${12 * s}"/>
    <rect x="${x - 26 * s}" y="${y + 172 * s}" width="${22 * s}" height="${150 * s}" rx="${8 * s}"/>
    <rect x="${x + 4 * s}" y="${y + 172 * s}" width="${22 * s}" height="${150 * s}" rx="${8 * s}"/>
    <rect x="${x - 44 * s}" y="${y + 64 * s}" width="${16 * s}" height="${110 * s}" rx="${7 * s}"/>
    <rect x="${x + 28 * s}" y="${y + 64 * s}" width="${16 * s}" height="${110 * s}" rx="${7 * s}"/></g>
    <rect x="${x - 55}" y="${y - 30}" width="110" height="34" rx="17" fill="#00e5ff"/>`;
};
async function syntheticSheet() {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">
    <defs><radialGradient id="g"><stop offset="0" stop-color="#ff8a00" stop-opacity="0.35"/><stop offset="1" stop-color="#ff8a00" stop-opacity="0"/></radialGradient></defs>
    <rect width="${W}" height="${H}" fill="url(#g)"/>
    <rect x="420" y="20" width="360" height="44" rx="22" fill="#00e5ff"/>
    <rect x="40" y="140" width="6" height="680" fill="#888"/>
    ${person(220, 160, 2, 'front')}${person(480, 160, 2, 'left')}${person(740, 160, 2, 'right')}${person(1000, 160, 2, 'back')}
  </svg>`;
  return sharp(Buffer.from(svg)).png().toBuffer();
}
const cyanPixels = async jpeg => {
  const {data, info} = await sharp(jpeg).raw().toBuffer({resolveWithObject: true});
  let n = 0;
  for (let i = 0; i < data.length; i += info.channels) if (data[i] < 90 && data[i + 1] > 170 && data[i + 2] > 200) n++;
  return n;
};
const visionReturning = (content, seen = []) => ({chat: {completions: {create: async body => {
  seen.push(body);
  return {choices: [{finish_reason: 'stop', message: {content: JSON.stringify(typeof content === 'function' ? content(body) : content)}}]};
}}}});

test('sheet splitter finds each standing figure and cuts the caption pills off', async () => {
  const found = await sheetFigures(await syntheticSheet());
  assert.equal(found.figures.length, 4);
  const xs = found.figures.map(f => f.left + f.width / 2);
  assert.deepEqual([...xs].sort((a, b) => a - b), xs, 'figures are ordered left to right');
  for (let i = 0; i < 4; i++) {
    const jpeg = await found.crop(i);
    const meta = await sharp(jpeg).metadata();
    assert.equal(meta.format, 'jpeg');
    assert.ok(meta.height > meta.width, 'a standing figure crop is taller than it is wide');
    assert.equal(await cyanPixels(jpeg), 0, `crop ${i + 1} still shows a caption pill`);
  }
});

test('labelled sheet becomes front, left, right and back views from the numbered boxes', async () => {
  const seen = [];
  const labels = {layout: 'sheet', figures: [
    {n: 1, view: 'front', complete: true}, {n: 2, view: 'left', complete: true},
    {n: 3, view: 'right', complete: true}, {n: 4, view: 'back', complete: true}]};
  const r = await prepareTurnaroundViews(await syntheticSheet(), visionReturning(labels, seen));
  assert.equal(r.layout, 'sheet');
  assert.deepEqual(r.views.map(v => v.view), ['front', 'left', 'right', 'back']);
  for (const v of r.views) assert.equal(await cyanPixels(v.bytes), 0);
  assert.equal(seen.length, 1, 'one vision call per parse');
  assert.equal(seen[0].model, 'gpt-4o-mini');
  assert.match(seen[0].messages[0].content[0].text, /Numbered boxes/);
});

test('reviewer feedback drops a rejected side view and a sheet with no front is not used', async () => {
  const labels = {layout: 'sheet', figures: [
    {n: 1, view: 'front', complete: true}, {n: 2, view: 'left', complete: true},
    {n: 3, view: 'right', complete: false}, {n: 4, view: 'back', complete: true}]};
  const r = await prepareTurnaroundViews(await syntheticSheet(), visionReturning(labels), 'The left view is cropped.');
  assert.deepEqual(r.views.map(v => v.view), ['front', 'back']);
  const noFront = {layout: 'sheet', figures: [{n: 2, view: 'left', complete: true}, {n: 4, view: 'back', complete: true}]};
  let calls = 0;
  const vision = visionReturning(body => (calls++ === 0 ? noFront : {layout: 'unknown', panels: []}));
  assert.equal(await prepareTurnaroundViews(await syntheticSheet(), vision), null);
});

test('chooseSheetViews keeps the biggest complete figure per view and skips other angles', () => {
  const boxes = [{width: 300, height: 600}, {width: 100, height: 200}, {width: 120, height: 240}, {width: 90, height: 200}];
  const picked = chooseSheetViews([
    {n: 2, view: 'front', complete: true}, {n: 1, view: 'front', complete: true},
    {n: 3, view: 'other', complete: true}, {n: 4, view: 'back', complete: true}, {n: 9, view: 'left', complete: true}], boxes);
  assert.deepEqual(picked.map(p => [p.view, p.index]), [['front', 0], ['back', 3]]);
  const retry = chooseSheetViews([{n: 2, view: 'front', complete: true}, {n: 1, view: 'front', complete: true}], boxes, 'front is blurry');
  assert.deepEqual(retry.map(p => p.index), [1]);
});

test('a single photo is not split', async () => {
  const one = await sharp({create: {width: 400, height: 800, channels: 3, background: '#ffffff'}})
    .composite([{input: Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" width="400" height="800"><rect x="150" y="100" width="100" height="600" fill="#334"/></svg>')}])
    .png().toBuffer();
  let calls = 0;
  const vision = {chat: {completions: {create: async () => { calls++; return {choices: [{finish_reason: 'stop', message: {content: '{"layout":"single","panels":[]}'}}]}; }}}};
  const r = await prepareTurnaroundViews(one, vision);
  assert.ok(!r || r.layout === 'single');
  assert.ok(!r || !r.views?.length);
  assert.ok(calls <= 1);
});

test('build route: sheets go to the multi-view reviewers, single photos stay as they were', () => {
  const view = name => ({view: name, bytes: Buffer.from(name)});
  assert.deepEqual(sheetIntakeRoute({layout: 'sheet', views: [view('front'), view('back')]}, 'make my guy'), {useSheet: true, sheetFront: null});
  const front = sheetIntakeRoute({layout: 'sheet', views: [view('front')]}, 'this sheet gives full perspective views');
  assert.equal(front.useSheet, false); assert.equal(String(front.sheetFront), 'front');
  assert.deepEqual(sheetIntakeRoute(null, 'one character please'), {useSheet: false, sheetFront: null});
  assert.equal(sheetIntakeRoute(null, 'use the turnaround sheet').useSheet, true);
  assert.equal(sheetIntakeRoute(null, 'all the views').useSheet, true);
  assert.equal(sheetIntakeRoute(null, 'hi', [{views: [1]}]).useSheet, true);
});

test('sheet reader is on with an OpenAI key and can be switched off; the old crop path stays opt-in', async () => {
  const saved = {key: process.env.OPENAI_API_KEY, flag: process.env.MF_TURNAROUND_VISION};
  try {
    process.env.OPENAI_API_KEY = 'test-only';
    delete process.env.MF_TURNAROUND_VISION;
    assert.ok(await sheetVisionClient());
    assert.equal(await configuredTurnaroundClient(), null);
    process.env.MF_TURNAROUND_VISION = '0';
    assert.equal(await sheetVisionClient(), null);
    delete process.env.OPENAI_API_KEY;
    delete process.env.MF_TURNAROUND_VISION;
    assert.equal(await sheetVisionClient(), null);
  } finally {
    if (saved.key === undefined) delete process.env.OPENAI_API_KEY; else process.env.OPENAI_API_KEY = saved.key;
    if (saved.flag === undefined) delete process.env.MF_TURNAROUND_VISION; else process.env.MF_TURNAROUND_VISION = saved.flag;
  }
});
