// Checks every page script in host/public for names that are used but never declared
// (the 2026-11-23 Models page break: `const ctl` sat inside a comment, the script stopped,
// and the library never loaded). Uses ESLint's no-undef with browser globals.
// Run: node tools/pages_script_check.mjs   (needs eslint: npm i --no-save eslint@9 globals)
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { createRequire } from 'node:module';
const ROOT = new URL('../host/public/', import.meta.url).pathname;
const req = createRequire(import.meta.url);
let Linter;
for (const p of ['eslint', '/opt/node-tools/node_modules/eslint']) { try { ({ Linter } = req(p)); break; } catch {} }
if (!Linter) { console.error('BLOCKING: eslint is not installed (npm i --no-save eslint@9)'); process.exit(2); }
const BROWSER = ('window document navigator location console fetch URL URLSearchParams Blob File FileReader FormData Image ImageData Option HTMLElement ' +
  'HTMLCanvasElement Event CustomEvent KeyboardEvent MouseEvent PointerEvent TouchEvent ResizeObserver IntersectionObserver MutationObserver ' +
  'requestAnimationFrame cancelAnimationFrame setTimeout clearTimeout setInterval clearInterval queueMicrotask matchMedia getComputedStyle ' +
  'devicePixelRatio innerWidth innerHeight screen history localStorage sessionStorage indexedDB caches self alert confirm prompt open close ' +
  'performance crypto atob btoa TextEncoder TextDecoder AbortController createImageBitmap OffscreenCanvas WebGLRenderingContext WebGL2RenderingContext ' +
  'Worker structuredClone DOMParser XMLHttpRequest Headers Request Response WebSocket Notification visualViewport scrollTo scrollY scrollX ' +
  'addEventListener removeEventListener dispatchEvent CSS Intl getSelection navigation clients registration skipWaiting').split(' ');
const globals = Object.fromEntries(BROWSER.map(g => [g, 'readonly']));
const linter = new Linter();
const cfg = mod => [{ languageOptions: { ecmaVersion: 'latest', sourceType: mod ? 'module' : 'script', globals }, rules: { 'no-undef': 'error' } }];
const files = []; (function walk(d) { for (const f of readdirSync(d)) { const p = join(d, f); if (f === 'vendor') continue; if (statSync(p).isDirectory()) walk(p); else if (/\.(html|js|mjs)$/.test(f)) files.push(p); } })(ROOT);
let bad = 0, n = 0;
for (const f of files) {
  const src = readFileSync(f, 'utf8'), rel = relative(ROOT, f);
  const parts = [];
  if (f.endsWith('.html')) { const re = /<script(\s[^>]*)?>([\s\S]*?)<\/script>/g; let m; while ((m = re.exec(src))) { const a = m[1] || ''; if (/\bsrc=/.test(a) || /type="(importmap|application\/(ld\+)?json)"/.test(a)) continue; parts.push({ code: m[2], mod: /type="module"/.test(a), line: src.slice(0, m.index).split('\n').length - 1 }); } }
  else parts.push({ code: src, mod: f.endsWith('.mjs') || /^\s*(import|export)\s/m.test(src), line: 0 });
  for (const p of parts) { n++;
    for (const e of linter.verify(p.code, cfg(p.mod))) { bad++; console.log(`BLOCKING ${rel}:${e.line + p.line}  ${e.message}`); }
  }
}
console.log(`${n} page scripts checked, ${bad} blocking`);
process.exit(bad ? 1 : 0);
