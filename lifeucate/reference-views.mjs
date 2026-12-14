/* Reference-view tools.
   node reference-views.mjs poses
   node reference-views.mjs split <sheet.png> <outDir> [row|grid]
   The four views are front, three-quarter (45°), side and back. */
import fs from 'node:fs';
import path from 'node:path';
import { encodePNG } from './kit/town/png.mjs';
import { VIEW_ORDER, calibrateViews, loadSheetFile, alignViews } from './kit/town/reference/index.mjs';

const [cmd, a, b, layout] = process.argv.slice(2);
if (!cmd || cmd === 'poses') {
  const cams = calibrateViews();
  for (const name of VIEW_ORDER) {
    const c = cams[name];
    console.log([name, 'azimuth ' + c.azimuth, 'elevation ' + c.elevation, 'eye ' + c.eye.map((v) => v.toFixed(2)).join(',')].join('  '));
  }
} else if (cmd === 'split') {
  if (!a || !b) {
    console.error('usage: node reference-views.mjs split <sheet.png> <outDir> [row|grid]');
    process.exit(2);
  }
  const views = alignViews(loadSheetFile(a, layout || 'row'));
  fs.mkdirSync(b, { recursive: true });
  for (const name of VIEW_ORDER) {
    const v = views.views[name];
    const rgb = Buffer.alloc(v.width * v.height * 3);
    for (let i = 0; i < v.width * v.height; i++) {
      rgb[i * 3] = v.rgba[i * 4]; rgb[i * 3 + 1] = v.rgba[i * 4 + 1]; rgb[i * 3 + 2] = v.rgba[i * 4 + 2];
    }
    fs.writeFileSync(path.join(b, name + '.png'), encodePNG(v.width, v.height, rgb));
    console.log(name, v.width + 'x' + v.height);
  }
} else {
  console.error('commands: poses, split');
  process.exit(2);
}
