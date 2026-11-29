// Uses the checked-in red maple prototype and vendored Three.js. Install Playwright
// and its Chromium, or set MODELFORGE_CHROMIUM to an existing Chromium executable.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { chromium } from 'playwright';

const vendor = '/host/public/vendor/three';
const engine = '/host/public/flora/engine/wind.mjs';
const assets = '/evidence/landscape/red-maple-prototype-v4';
const master = assets + '/tree_red_maple_v1.glb';
const paths = [engine, master, vendor + '/build/three.module.js',
  vendor + '/addons/loaders/GLTFLoader.js', vendor + '/addons/utils/BufferGeometryUtils.js'];
const fixtures = new Map(await Promise.all(paths.map(async path =>
  [path, await readFile(new URL('..' + path, import.meta.url))])));
fixtures.set('/', `<!doctype html><html lang="en"><meta charset="utf-8">
<script type="importmap">{"imports":{"three":"${vendor}/build/three.module.js"}}</script>
<body></body></html>`);
const server = createServer((request, response) => {
  const body = fixtures.get(request.url);
  if (body === undefined) return response.writeHead(404).end();
  const type = request.url === '/' ? 'text/html' : request.url === master ? 'model/gltf-binary' : 'text/javascript';
  return response.writeHead(200, { 'content-type': type }).end(body);
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));

let browser;
try {
  browser = await chromium.launch({
    executablePath: process.env.MODELFORGE_CHROMIUM,
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
  });
  const page = await browser.newPage();
  await page.goto('http://127.0.0.1:' + server.address().port);
  const result = await page.evaluate(async ({ vendor, engine, master }) => {
    const THREE = await import('three');
    const { GLTFLoader } = await import(vendor + '/addons/loaders/GLTFLoader.js');
    const { WIND_GLSL, windAngles } = await import(engine);
    const tree = (await new GLTFLoader().loadAsync(master)).scene;
    const height = tree.children[0].userData.height_m;
    const renderer = new THREE.WebGLRenderer({ preserveDrawingBuffer: true });
    renderer.setSize(240, 240);
    const errors = [];
    renderer.debug.onShaderError = (gl, program, vertex, fragment) => {
      errors.push([gl.getProgramInfoLog(program), gl.getShaderInfoLog(vertex), gl.getShaderInfoLog(fragment)].join('\n'));
    };
    const scene = new THREE.Scene();
    scene.add(tree, new THREE.HemisphereLight(0xf2f9ff, 0x72806c, 2));
    const camera = new THREE.PerspectiveCamera(52, 1, .01, 100);
    camera.position.set(10, 10, 25);
    camera.lookAt(0, 10, 0);
    const w = { level: 'storm', t: 2.5, dirDeg: 90 };
    const { L, dir } = windAngles(w);
    let compiled = 0;
    tree.traverse(mesh => {
      if (!mesh.isMesh) return;
      if (!mesh.geometry.getAttribute('tangent') || !mesh.material.normalMap) {
        throw new Error(mesh.name + ' did not exercise the tangent-space shader');
      }
      for (const channel of ['A', 'B', 'C']) {
        const attribute = mesh.geometry.getAttribute('_wind_' + channel.toLowerCase());
        if (!attribute) throw new Error(mesh.name + ' has no wind attribute ' + channel);
        mesh.geometry.setAttribute('wind' + channel, attribute);
      }
      mesh.material.onBeforeCompile = shader => {
        Object.assign(shader.uniforms, {
          uT: { value: w.t },
          uLevel: { value: new THREE.Vector4(L.trunk_deg, L.branch_deg, L.leaf_deg, L.freq) },
          uGust: { value: L.gust },
          uDir: { value: new THREE.Vector2(dir[0], dir[2]) },
          uOrigin: { value: new THREE.Vector2() },
          uHeight: { value: height },
          uContact: { value: Array.from({ length: 4 }, () => new THREE.Vector4()) },
        });
        shader.vertexShader = WIND_GLSL.header + shader.vertexShader
          .replace('#include <beginnormal_vertex>', WIND_GLSL.normal)
          .replace('#include <begin_vertex>', WIND_GLSL.begin);
        compiled++;
      };
    });
    renderer.render(scene, camera);
    const gl = renderer.getContext();
    const pixels = new Uint8Array(240 * 240 * 4);
    gl.readPixels(0, 0, 240, 240, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    let colored = 0;
    for (let i = 0; i < pixels.length; i += 4) if (pixels[i] + pixels[i + 1] + pixels[i + 2] > 10) colored++;
    return { compiled, errors, colored, triangles: renderer.info.render.triangles };
  }, { vendor, engine, master });
  assert.equal(result.compiled, 2, 'compiled bark and leaves');
  assert.deepEqual(result.errors, [], 'wind shader compiles with glTF tangents');
  assert.equal(result.triangles, 30_784, 'drew the exact red maple master');
  assert.ok(result.colored > 1000, 'rendered red maple pixels');
  console.log(JSON.stringify(result));
} finally {
  await browser?.close();
  server.close();
}
