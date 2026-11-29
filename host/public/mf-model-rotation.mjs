export function modelRotation(panel, onRotate) {
  const sliders = [...panel.querySelectorAll('input[type="range"]')];
  const readouts = [...panel.querySelectorAll('output')];
  let model = null;

  function update(interactive) {
    if (!model) return;
    const degrees = sliders.map(slider => slider.valueAsNumber);
    model.rotation.set(...degrees.map(degree => degree * Math.PI / 180));
    sliders.forEach((slider, index) => {
      const text = degrees[index] + '°';
      slider.setAttribute('aria-valuetext', text);
      readouts[index].value = text;
    });
    onRotate(degrees, interactive);
  }

  panel.addEventListener('input', () => update(true));
  return {
    setModel(next) {
      model = next;
      panel.hidden = !next;
      sliders.forEach(slider => { slider.value = '0'; });
      update(false);
    },
  };
}
