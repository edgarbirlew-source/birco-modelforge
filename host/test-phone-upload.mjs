import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { createContext, Script } from 'node:vm';

const html = await readFile(new URL('./public/uploads/index.html', import.meta.url), 'utf8');
const payload = html.slice(html.indexOf('function uploadHeader('), html.indexOf('const kindPick ='));
const page = html.match(/<script>\s*const \$ = id =>[\s\S]*?<\/script>/)?.[0];
assert.ok(page, 'Uploads page script located');
new Script(page.slice('<script>'.length, -'</script>'.length));

const fileOf = name => Object.assign(new Blob([Uint8Array.of(137, 80, 78, 71)], {type:'image/png'}), {name});
function harness({mode = 'ok', store = false, selection = [fileOf('character.png')], buildText = 'Character ' + '×'.repeat(5000)} = {}) {
  const posted = [], diagnostics = [], builds = [];
  const el = {};
  const $ = id => el[id] ??= { style:{}, firstChild:{style:{}}, scrollIntoView() {} };
  $('note').value = buildText;
  $('faces').value = 'custom';
  $('facesN').value = '80000';
  class Xhr {
    constructor() { this.headers = {}; this.upload = {}; }
    open(method, path) { this.method = method; this.path = path; }
    setRequestHeader(key, value) { this.headers[key] = value; }
    send(body) {
      posted.push({method:this.method, path:this.path, headers:this.headers, body});
      if (mode === 'network') { this.status = 0; this.onerror(); return; }
      if (mode === 'timeout') { this.status = 0; this.ontimeout(); return; }
      this.status = 200;
      this.responseText = JSON.stringify(mode === 'missing' ? {ok:true} : {ok:true, name:'saved.png'});
      this.onload();
    }
  }
  const scope = createContext({
    $, Blob, files:selection, ticked:new Set(), uploadBusy:false, WORDS:true, PENDING:null, JUST:null,
    BUILDS:[], lastStatus:new Map(), scrolled:false, isPhoto:x=>/\.png$/.test(x),
    storeOnly:()=>store, label(){}, renderLive(){}, load(){}, loadBuilds(){}, loadBlocked(){},
    window:{}, sessionStorage:{setItem(){}}, XMLHttpRequest:Xhr,
    fetch:async (path, req) => {
      if (path === '/api/client-log') { diagnostics.push(JSON.parse(req.body)); return {ok:true}; }
      assert.equal(path, '/api/builds');
      builds.push(JSON.parse(req.body));
      return {ok:true,json:async()=>({job:{name:'Character',id:'test'}})};
    }
  });
  new Script(payload + '\nthis.header=uploadHeader;').runInContext(scope);
  return {el, posted, diagnostics, builds, run:$('go').onclick, header:scope.header, buildText};
}

test('normal mobile build sends the full instruction only as JSON and preserves PNG bytes and target', async () => {
  const h = harness();
  await h.run();
  assert.equal(h.posted.length, 1);
  assert.equal(h.posted[0].path, '/api/uploads');
  assert.equal(h.posted[0].headers['X-Note'], undefined);
  assert.deepEqual([...new Uint8Array(await h.posted[0].body.arrayBuffer())], [137,80,78,71]);
  assert.deepEqual(h.builds, [{instruction:h.buildText,uploads:['saved.png'],faces:'80000'}]);
});

test('store-only note header is bounded, decodable, and never starts a build', async () => {
  const h = harness({store:true,buildText:'Scene 🤗 ' + 'é'.repeat(4000)});
  await h.run();
  const note = h.posted[0].headers['X-Note'];
  assert.ok(note.length <= 2048);
  assert.ok(decodeURIComponent(note).startsWith('Scene 🤗'));
  assert.doesNotThrow(() => decodeURIComponent(h.header('\ud800', 768)));
  assert.equal(h.builds.length, 0);
});

for (const [mode, words] of [['network',/lost its connection/], ['timeout',/timed out/], ['missing',/did not confirm/]]) {
  test(mode + ' upload failure never falls through to paid words-only generation', async () => {
    const h = harness({mode});
    await h.run();
    assert.equal(h.builds.length, 0);
    assert.match(h.el.msg.textContent, words);
    assert.equal(h.diagnostics[0].step, 'photo-upload');
    assert.doesNotMatch(JSON.stringify(h.diagnostics), /character\.png|Character/);
  });
}

test('a phone file that cannot be read fails before transport and double taps do not duplicate posts', async () => {
  const h = harness({selection:[{name:'denied.png',size:15,type:'image/png',arrayBuffer:async()=>{throw Error('unreadable')}}]});
  await Promise.all([h.run(), h.run()]);
  assert.equal(h.posted.length, 0);
  assert.equal(h.builds.length, 0);
  assert.equal(h.diagnostics.length, 1);
  assert.match(h.el.msg.textContent, /could not read/);
  const good = harness();
  await Promise.all([good.run(),good.run()]);
  assert.equal(good.posted.length,1);
  assert.equal(good.builds.length,1);
});
