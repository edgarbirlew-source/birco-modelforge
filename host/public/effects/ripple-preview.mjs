const byId = id => document.getElementById(id);
const base = '/effects/water_ripple_v1/';
const canvas = byId('ripple');
const drawing = canvas.getContext('2d');
const play = byId('effect-play');
const frameSlider = byId('effect-frame');
const loop = byId('effect-loop');
const speed = byId('effect-speed');
const intensity = byId('effect-intensity');
const scale = byId('effect-scale');
const color = byId('effect-color');
const status = byId('effect-status');

try {
  const response = await fetch(base + 'manifest.json');
  if (!response.ok) throw new Error('Could not load effect metadata.');
  const effect = await response.json();
  const tier = matchMedia('(max-width: 520px)').matches ? effect.tiers.mobile : effect.tiers.desktop;
  const atlas = document.createElement('img');
  atlas.src = base + encodeURIComponent(tier.file);
  await atlas.decode();
  const framePixels = tier.frame_pixels;
  let elapsedFrames = Number(frameSlider.value);
  let playing = false;
  let lastTime = null;
  let animationFrame = 0;

  function draw() {
    const frame = Math.floor(elapsedFrames);
    frameSlider.value = frame;
    const size = canvas.width * Number(scale.value);
    const start = (canvas.width - size) / 2;
    drawing.clearRect(0, 0, canvas.width, canvas.height);
    drawing.globalAlpha = Number(intensity.value);
    drawing.drawImage(
      atlas, (frame % effect.columns) * framePixels, Math.floor(frame / effect.columns) * framePixels,
      framePixels, framePixels, start, start, size, size,
    );
    drawing.globalCompositeOperation = 'source-atop';
    drawing.globalAlpha = .22;
    drawing.fillStyle = color.value;
    drawing.fillRect(0, 0, canvas.width, canvas.height);
    drawing.globalCompositeOperation = 'source-over';
    drawing.globalAlpha = 1;
  }

  function stop() {
    playing = false;
    lastTime = null;
    cancelAnimationFrame(animationFrame);
    play.textContent = 'Play';
  }

  function tick(time) {
    if (!playing) return;
    if (lastTime !== null) elapsedFrames += Math.min(250, time - lastTime) * effect.fps * Number(speed.value) / 1000;
    lastTime = time;
    if (elapsedFrames >= effect.frames) {
      if (loop.checked) elapsedFrames %= effect.frames;
      else {
        elapsedFrames = effect.frames - 1;
        stop();
      }
    }
    draw();
    if (playing) animationFrame = requestAnimationFrame(tick);
  }

  play.onclick = () => {
    if (playing) {
      stop();
      return;
    }
    if (elapsedFrames >= effect.frames - 1) elapsedFrames = 0;
    playing = true;
    play.textContent = 'Pause';
    animationFrame = requestAnimationFrame(tick);
  };
  frameSlider.max = effect.frames - 1;
  frameSlider.oninput = () => {
    stop();
    elapsedFrames = Number(frameSlider.value);
    draw();
  };
  intensity.oninput = scale.oninput = color.oninput = draw;
  byId('effect-bg').onchange = event => { canvas.style.background = event.target.value; };
  byId('effect-controls').disabled = false;
  status.textContent = 'Unreviewed candidate · baked transparent flipbook';
  draw();
} catch {
  status.textContent = 'Could not load the water impact ripple.';
}
