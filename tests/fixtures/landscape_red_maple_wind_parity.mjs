import { WIND_GLSL, deform, windAngles } from '/host/public/flora/engine/wind.mjs';

const directory = new URL('/evidence/landscape/red-maple-prototype-v4/', import.meta.url);
const files = ['tree_red_maple_v1.glb', ...[1, 2, 3].map(lod => 'tree_red_maple_lod' + lod + '_v1.glb')];
const limits = { positionMeters: 5e-5, normalVector: 2e-5 };
const basePoses = [
  { level: 'calm', t: 0, dirDeg: 0 },
  { level: 'breeze', t: .3, dirDeg: 45 },
  { level: 'moderate', t: 1, dirDeg: 90 },
  { level: 'strong', t: 2.5, dirDeg: 180 },
  ...[0, 45, 90, 180, 270].flatMap(dirDeg =>
    [0, .3, 1, 2.5, 7].map(t => ({ level: 'storm', dirDeg, t }))),
];

const gl = document.querySelector('canvas').getContext('webgl2');
if (!gl) throw new Error('WebGL2 unavailable');

function shader(type, source) {
  const object = gl.createShader(type);
  gl.shaderSource(object, source);
  gl.compileShader(object);
  if (!gl.getShaderParameter(object, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(object));
  return object;
}

const program = gl.createProgram();
gl.attachShader(program, shader(gl.VERTEX_SHADER, `#version 300 es
precision highp float;
#define attribute in
in vec3 position;
in vec3 normal;
out vec3 movedPosition;
out vec3 movedNormal;
${WIND_GLSL.header}
void main() {
    ${WIND_GLSL.normal}
    ${WIND_GLSL.begin}
    movedPosition = transformed;
    movedNormal = objectNormal;
    gl_Position = vec4(0., 0., 0., 1.);
}
`));
gl.attachShader(program, shader(gl.FRAGMENT_SHADER, '#version 300 es\nprecision highp float;\nout vec4 outColor;\nvoid main() { outColor = vec4(1.); }'));
gl.transformFeedbackVaryings(program, ['movedPosition', 'movedNormal'], gl.SEPARATE_ATTRIBS);
gl.linkProgram(program);
if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
gl.useProgram(program);

const uniform = Object.fromEntries(
  ['uT', 'uLevel', 'uGust', 'uDir', 'uOrigin', 'uHeight', 'uContact[0]'].map(name =>
    [name, gl.getUniformLocation(program, name)]),
);

async function load(file) {
  const response = await fetch(new URL(file, directory));
  if (!response.ok) throw new Error('Could not load ' + file);
  const data = await response.arrayBuffer();
  const view = new DataView(data);
  const jsonLength = view.getUint32(12, true);
  const gltf = JSON.parse(new TextDecoder().decode(data.slice(20, 20 + jsonLength)));
  function accessor(index) {
    const a = gltf.accessors[index];
    const v = gltf.bufferViews[a.bufferView];
    const width = { VEC3: 3, VEC4: 4 }[a.type];
    if (a.componentType !== 5126 || v.byteStride || !width) throw new Error('Unsupported accessor');
    return new Float32Array(data, 28 + jsonLength + (v.byteOffset || 0) + (a.byteOffset || 0), a.count * width);
  }
  return {
    height: gltf.nodes[gltf.scenes[gltf.scene].nodes[0]].extras.height_m,
    parts: gltf.meshes.flatMap(mesh => mesh.primitives.map(({attributes: a}) => ({
      name: mesh.name, positions: accessor(a.POSITION), normals: accessor(a.NORMAL),
      windA: accessor(a._WIND_A), windB: accessor(a._WIND_B), windC: accessor(a._WIND_C),
      tangents: a.TANGENT === undefined ? null : accessor(a.TANGENT),
    }))),
  };
}

function contactPose(part) {
  const first = part.windC.findIndex((value, i) => i % 4 === 0 && value >= 1);
  if (first < 0) return null;
  const x = part.windA[first], z = part.windA[first + 2];
  return { level: 'storm', t: 2.1, dirDeg: 35, origin: [7.5, -4.5], contacts: [
    { x, z, r: .8, push: .25 },
    { x: x + .4, z: z - .2, r: 1.1, push: .35 },
    { x: x - .2, z: z + .5, r: .9, push: .65 },
    { x: x - .4, z: z - .5, r: 1.5, push: .15 },
  ] };
}

function setPose(w) {
  const { L, dir } = windAngles(w);
  gl.uniform1f(uniform.uT, w.t);
  gl.uniform4f(uniform.uLevel, L.trunk_deg, L.branch_deg, L.leaf_deg, L.freq);
  gl.uniform1f(uniform.uGust, L.gust);
  gl.uniform2f(uniform.uDir, dir[0], dir[2]);
  gl.uniform2f(uniform.uOrigin, ...(w.origin || [0, 0]));
  gl.uniform1f(uniform.uHeight, w.height);
  const contacts = new Float32Array(16);
  for (const [i, c] of (w.contacts || []).entries()) contacts.set([c.x, c.z, c.r, c.push], i * 4);
  gl.uniform4fv(uniform['uContact[0]'], contacts);
}

function testPart(part, height) {
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  const inputs = [];
  for (const [name, width, data] of [
    ['position', 3, part.positions], ['normal', 3, part.normals],
    ...['windA', 'windB', 'windC'].map(name => [name, 4, part[name]]),
  ]) {
    const buffer = gl.createBuffer();
    inputs.push(buffer);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    const attribute = gl.getAttribLocation(program, name);
    gl.enableVertexAttribArray(attribute);
    gl.vertexAttribPointer(attribute, width, gl.FLOAT, false, 0, 0);
  }

  const feedback = gl.createTransformFeedback();
  gl.bindTransformFeedback(gl.TRANSFORM_FEEDBACK, feedback);
  const outputs = [0, 1].map(index => {
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.TRANSFORM_FEEDBACK_BUFFER, buffer);
    gl.bufferData(gl.TRANSFORM_FEEDBACK_BUFFER, part.positions.byteLength, gl.STREAM_READ);
    gl.bindBufferBase(gl.TRANSFORM_FEEDBACK_BUFFER, index, buffer);
    return buffer;
  });
  const poses = [...basePoses];
  const contact = contactPose(part);
  if (contact) poses.push({ ...contact, contacts: [] }, contact);
  if (contact) {
    const { x, z } = contact.contacts[0];
    poses.push({ ...contact, contacts: Array.from({ length: 4 }, () => ({ x, z, r: 4, push: 1 })) });
  }
  const perPose = [];
  let maxPositionErrorM = 0, maxNormalError = 0, maxTangentDrift = 0;
  const movedPosition = new Float32Array(part.positions.length);
  const movedNormal = new Float32Array(part.normals.length);
  const cpuNormal = new Float32Array(part.normals.length);
  for (const pose of poses) {
    let posePositionError = 0, poseNormalError = 0, worstPositionVertex = -1, worstNormalVertex = -1;
    const w = { ...pose, height };
    setPose(w);
    gl.enable(gl.RASTERIZER_DISCARD);
    gl.beginTransformFeedback(gl.POINTS);
    gl.drawArrays(gl.POINTS, 0, part.positions.length / 3);
    gl.endTransformFeedback();
    gl.disable(gl.RASTERIZER_DISCARD);
    gl.bindTransformFeedback(gl.TRANSFORM_FEEDBACK, null);
    for (const [index, values] of [movedPosition, movedNormal].entries()) {
      gl.bindBuffer(gl.TRANSFORM_FEEDBACK_BUFFER, outputs[index]);
      gl.getBufferSubData(gl.TRANSFORM_FEEDBACK_BUFFER, 0, values);
    }
    gl.bindTransformFeedback(gl.TRANSFORM_FEEDBACK, feedback);
    if (gl.getError() !== gl.NO_ERROR) throw new Error('WebGL error while capturing ' + part.name);

    const cpuPosition = deform(part, w, undefined, cpuNormal);
    for (let i = 0; i < movedPosition.length; i += 3) {
      const deltaP = Math.hypot(...[0, 1, 2].map(k => movedPosition[i + k] - cpuPosition[i + k]));
      const deltaN = Math.hypot(...[0, 1, 2].map(k => movedNormal[i + k] - cpuNormal[i + k]));
      if (!Number.isFinite(deltaP + deltaN)) throw new Error('Nonfinite GPU result in ' + part.name);
      maxPositionErrorM = Math.max(maxPositionErrorM, deltaP);
      maxNormalError = Math.max(maxNormalError, deltaN);
      if (deltaP > posePositionError) {
        posePositionError = deltaP;
        worstPositionVertex = i / 3;
      }
      if (deltaN > poseNormalError) {
        poseNormalError = deltaN;
        worstNormalVertex = i / 3;
      }
      if (part.tangents) {
        const j = 4 * i / 3;
        const dot = part.tangents[j] * movedNormal[i] + part.tangents[j + 1] * movedNormal[i + 1] + part.tangents[j + 2] * movedNormal[i + 2];
        maxTangentDrift = Math.max(maxTangentDrift, Math.abs(dot));
      }
    }
    perPose.push({ level: pose.level, t: pose.t, dirDeg: pose.dirDeg, origin: pose.origin || [0, 0],
      contacts: (pose.contacts || []).length, positionErrorM: posePositionError, normalError: poseNormalError,
      worstPositionVertex, worstNormalVertex });
  }

  gl.bindTransformFeedback(gl.TRANSFORM_FEEDBACK, null);
  for (const buffer of [...inputs, ...outputs]) gl.deleteBuffer(buffer);
  gl.deleteTransformFeedback(feedback);
  gl.deleteVertexArray(vao);
  return { mesh: part.name, vertices: part.positions.length / 3, poses: poses.length,
    maxPositionErrorM, maxNormalError, maxDotOfRestTangentWithBentNormal: part.tangents ? maxTangentDrift : null, perPose,
    pass: maxPositionErrorM <= limits.positionMeters && maxNormalError <= limits.normalVector };
}

try {
  const parts = [];
  for (const file of files) {
    const loaded = await load(file);
    for (const part of loaded.parts) parts.push({ file, ...testPart(part, loaded.height) });
  }
  const debug = gl.getExtension('WEBGL_debug_renderer_info');
  window.result = { mode: 'WebGL2 transform feedback, exact WIND_GLSL header and Three.js snippets',
    renderer: debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
    version: gl.getParameter(gl.VERSION), limits, parts, pass: parts.every(part => part.pass) };
} catch (error) {
  window.result = { pass: false, error: error.stack };
}
