// Test helpers shared by the host tests (BIRCO-DESIGN-SPEC-v1 testing rule).
// Labels with "&" are written as "&amp;" in HTML, so tests compare decoded text, never the raw HTML string.
const NAMED = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' };
export function decodeText(html) {
  return String(html)
    .replace(/<[^>]*>/g, '')
    .replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e) => {
      if (e[0] === '#') { const n = e[1].toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10); return Number.isFinite(n) ? String.fromCodePoint(n) : m; }
      return Object.prototype.hasOwnProperty.call(NAMED, e.toLowerCase()) ? NAMED[e.toLowerCase()] : m;
    })
    .replace(/\s+/g, ' ').trim();
}
// Loads a browser script in a sandbox with a stub window/document and returns its window, so tests can read
// what the script exposes without a browser.
export async function loadScript(file) {
  const { readFileSync } = await import('node:fs'); const vm = await import('node:vm');
  const win = {}; const doc = { readyState: 'loading', addEventListener() {} };
  win.window = win; win.document = doc; win.location = { pathname: '/' };
  vm.runInNewContext(readFileSync(file, 'utf8'), win);
  return win;
}
