/* Workbench natural light. The numbers for Forest, Bridge and Day sky are the vehicle viewer's
   (host/public/workbench/gt40.html, added in 62ac1180). Studio is the workbench room light that
   replaced them on this page (82eea5fd) and is unchanged. Sunset and Overcast are that same
   physical sky with the sun moved, so a time of day is a choice again.
   Tone mapping is ACES Filmic on the renderer. envMapIntensity stays 1 (three.js default;
   the vehicle viewer never raised it). No shadow map: the reflections come from the environment. */

export const TONE_MAPPING = 'ACESFilmic';
export const ENV_MAP_INTENSITY = 1;
/* The bridge photo's sun disc peaks near 92000. Capping at the forest photo's peak keeps the
   PMREM finite on a phone GPU; every other pixel in that file is already under this. */
export const HDR_CAP = 80;
export const HDR_MAX_WIDTH = 1024;

/* The workbench as it is today, kept for Studio. */
export const STUDIO = {
  id: 'studio', label: 'Studio', kind: 'studio',
  environment: 'RoomEnvironment', pmremSigma: 0.04,
  background: '#f4f6f9', /* page --view in the light theme; the page colour is read at runtime */
  exposure: 1, backgroundBlurriness: 0,
  hemi: { sky: '#ffffff', ground: '#444444', intensity: 1.1 },
  sun: { color: '#ffffff', intensity: 2.2, position: [5, 8, -6] },
  fill: { color: '#ffffff', intensity: 0.7, position: [-6, 3, 5] },
  ground: { color: '#888888', roughness: 1, opacity: 0.18, radius: 9 },
};

/* Shared by every outdoor preset. Sun colour and the two intensities are the vehicle viewer's. */
export const OUTDOOR = {
  sunColor: '#fff4e6',
  hdriExposure: 0.85, hdriSunIntensity: 2.0,
  skyExposure: 0.5, skySunIntensity: 2.4,
  backgroundBlurriness: 0,
  hemiIntensity: 0, fillIntensity: 0,
  ground: { color: '#8a8780', roughness: 0.92, opacity: 1, radius: 6 },
};

/* Day sky: the vehicle viewer's physical sky, copied number for number. */
/* phi and theta are the arguments of Vector3.setFromSphericalCoords, the same call as gt40.html.
   phi 40° is 40° off vertical (a high sun), theta 140° is the compass direction. */
export const DAY_SKY = {
  turbidity: 4, rayleigh: 1.4, mieCoefficient: 0.004, mieDirectionalG: 0.8,
  phiDeg: 40, thetaDeg: 140,
  envGround: '#8d8a84', envHemiSky: '#ffffff', envHemiGround: '#555555', envHemiIntensity: 1,
};

export const PRESETS = [
  STUDIO,
  { id: 'forest', label: 'Forest slope', kind: 'hdri', file: 'forest_slope_1k', source: 'Poly Haven, CC0', exposure: OUTDOOR.hdriExposure, sunIntensity: OUTDOOR.hdriSunIntensity, sunColor: OUTDOOR.sunColor },
  { id: 'bridge', label: 'Bridge, sunny', kind: 'hdri', file: 'san_giuseppe_bridge_2k', source: 'Poly Haven, CC0', exposure: OUTDOOR.hdriExposure, sunIntensity: OUTDOOR.hdriSunIntensity, sunColor: OUTDOOR.sunColor },
  { id: 'sky', label: 'Day sky', kind: 'sky', sky: DAY_SKY, exposure: OUTDOOR.skyExposure, sunIntensity: OUTDOOR.skySunIntensity, sunColor: OUTDOOR.sunColor },
  { id: 'sunset', label: 'Sunset', kind: 'sky', exposure: 0.32, sunIntensity: 1.6, sunColor: '#ff7722',
    sky: { turbidity: 10, rayleigh: 3, mieCoefficient: 0.012, mieDirectionalG: 0.8, phiDeg: 82, thetaDeg: 320, envGround: '#c47a48', envHemiSky: '#ffb060', envHemiGround: '#6a3030', envHemiIntensity: 0.85 } },
  { id: 'overcast', label: 'Overcast', kind: 'sky', exposure: 0.95, sunIntensity: 0.55, sunColor: '#e8eef5',
    sky: { turbidity: 10, rayleigh: 1.2, mieCoefficient: 0.015, mieDirectionalG: 0.8, phiDeg: 20, thetaDeg: 180, envGround: '#9aa0a4', envHemiSky: '#e6ebf0', envHemiGround: '#8a8d90', envHemiIntensity: 1.4 } },
];

export const presetById = id => PRESETS.find(p => p.id === id) || STUDIO;
