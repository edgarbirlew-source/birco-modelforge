// ModelForge standalone web app server (Railway). Node standard library only.
// Serves public/ behind a single owner password (MF_PASSWORD). Fails closed when no password is set.
import http from 'node:http';
import { createHmac, timingSafeEqual } from 'node:crypto';
import { readFile, stat } from 'node:fs/promises';
import { join, normalize, extname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), 'public');
const PORT = +process.env.PORT || 8080;
const PASSWORD = process.env.MF_PASSWORD || '';
const SECRET = process.env.MF_SECRET || PASSWORD; // rotate MF_SECRET (or the password) to sign everyone out
const COOKIE = 'mf_session';
const MAX_AGE = 60 * 60 * 24 * 180; // 180 days, so the homescreen app stays signed in
const PUBLIC = new Set(['/login', '/healthz', '/manifest.webmanifest', '/sw.js', '/favicon.ico']);
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.webmanifest': 'application/manifest+json',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.glb': 'model/gltf-binary', '.css': 'text/css' };

const sign = v => createHmac('sha256', SECRET).update(v).digest('base64url');
const token = () => { const exp = Math.floor(Date.now() / 1000) + MAX_AGE; return `${exp}.${sign(String(exp))}`; };
const same = (a, b) => { const x = Buffer.from(a), y = Buffer.from(b); return x.length === y.length && timingSafeEqual(x, y); };
function authed(req) {
  const m = (req.headers.cookie || '').match(/(?:^|;\s*)mf_session=([^;]+)/); if (!m) return false;
  const [exp, sig] = m[1].split('.'); return !!sig && +exp > Date.now() / 1000 && same(sig, sign(exp));
}
const fails = new Map(); // ip -> [count, firstAt]; 10 wrong passwords per 15 minutes
function limited(ip) { const f = fails.get(ip); if (!f) return false; if (Date.now() - f[1] > 9e5) { fails.delete(ip); return false; } return f[0] >= 10; }
const security = { 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', 'X-Frame-Options': 'DENY' };

const loginPage = msg => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ModelForge</title><link rel="manifest" href="/manifest.webmanifest"><link rel="apple-touch-icon" href="/icons/apple-touch-icon.png"><meta name="theme-color" content="#15171a">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="ModelForge">
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#15171a;color:#e9e7e2;font:16px system-ui,sans-serif}
form{width:min(320px,calc(100vw - 32px));display:flex;flex-direction:column;gap:12px;text-align:center}img{width:96px;height:96px;border-radius:22px;margin:0 auto}
input,button{font:inherit;padding:12px;border-radius:10px;border:1px solid #33373d;background:#1d2024;color:inherit}button{background:#f97316;border-color:#f97316;color:#1a0d03;font-weight:600}
p{margin:0;color:#f0645a;min-height:1.2em}</style></head><body><form method="post" action="/login"><img src="/icons/icon-192.png" alt=""><h1 style="margin:0;font-size:22px">ModelForge</h1>
<input type="password" name="password" placeholder="Password" autocomplete="current-password" autofocus required><button>Sign in</button><p>${msg}</p></form></body></html>`;

function send(res, code, body, headers = {}) { res.writeHead(code, { ...security, ...headers }); res.end(body); }

async function serveFile(req, res, path) {
  if (path.endsWith('/')) path += 'index.html';
  const file = normalize(join(ROOT, decodeURIComponent(path)));
  if (!file.startsWith(ROOT + '/')) return send(res, 404, 'Not found');
  try {
    const st = await stat(file); if (!st.isFile()) return send(res, 404, 'Not found');
    const ext = extname(file), cache = ext === '.html' || path === '/sw.js' || ext === '.webmanifest' ? 'no-cache' : 'private, max-age=86400';
    send(res, 200, req.method === 'HEAD' ? undefined : await readFile(file), { 'Content-Type': TYPES[ext] || 'application/octet-stream', 'Content-Length': st.size, 'Cache-Control': cache });
  } catch { send(res, 404, 'Not found'); }
}

http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x'), path = url.pathname;
  if (path === '/healthz') return send(res, 200, 'ok');
  if (!PASSWORD) return send(res, 503, 'ModelForge is not configured yet (MF_PASSWORD missing).');
  if (path === '/login' && req.method === 'POST') {
    const ip = (req.headers['x-forwarded-for'] || req.socket.remoteAddress || '').split(',')[0].trim();
    if (limited(ip)) return send(res, 429, loginPage('Too many tries. Wait 15 minutes.'), { 'Content-Type': 'text/html; charset=utf-8' });
    let body = ''; for await (const c of req) { body += c; if (body.length > 4096) return send(res, 413, 'Too large'); }
    const pw = new URLSearchParams(body).get('password') || '';
    if (same(sign('pw:' + pw), sign('pw:' + PASSWORD))) {
      fails.delete(ip);
      return send(res, 303, '', { Location: '/', 'Set-Cookie': `${COOKIE}=${token()}; Path=/; Max-Age=${MAX_AGE}; HttpOnly; Secure; SameSite=Lax` });
    }
    const f = fails.get(ip) || [0, Date.now()]; f[0]++; fails.set(ip, f);
    return send(res, 401, loginPage('Wrong password.'), { 'Content-Type': 'text/html; charset=utf-8' });
  }
  if (path === '/login') return send(res, 200, loginPage(''), { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-cache' });
  if (path === '/logout') return send(res, 303, '', { Location: '/login', 'Set-Cookie': `${COOKIE}=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax` });
  if (req.method !== 'GET' && req.method !== 'HEAD') return send(res, 405, 'Method not allowed');
  if (!PUBLIC.has(path) && !path.startsWith('/icons/') && !authed(req)) return send(res, 303, '', { Location: '/login' });
  if (path === '/favicon.ico') return serveFile(req, res, '/icons/icon-192.png');
  if (path === '/' || path === '/index.html') return send(res, 302, '', { Location: '/workbench/' }); // open on the latest truck
  return serveFile(req, res, path);
}).listen(PORT, () => console.log(`ModelForge listening on ${PORT}`));
