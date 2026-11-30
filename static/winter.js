(() => {
  const toggle = document.getElementById('winter-toggle');
  if (!toggle) return;
  // Randomize once per page load; CSS handles all subsequent motion.
  const between = (min, max) => min + Math.random() * (max - min);
  document.querySelectorAll('.winter-snow').forEach(flake => {
    const duration = between(18, 34);
    const properties = {
      '--snow-left': `${between(2, 98)}%`,
      '--snow-size': `${between(11, 20)}px`,
      '--snow-duration': `${duration}s`,
      '--snow-delay': `${-between(0, duration)}s`,
      '--snow-opacity': between(0.4, 0.75),
      '--snow-sway': `${between(-30, 30)}px`,
      '--snow-drift': `${between(-60, 60)}px`,
    };
    Object.entries(properties).forEach(([key, value]) => flake.style.setProperty(key, value));
  });
  const key = 'acr-winter-effects';
  let enabled = true;
  try { enabled = localStorage.getItem(key) !== 'off'; } catch (_) {}
  function render() {
    document.documentElement.classList.toggle('winter-enabled', enabled);
    toggle.setAttribute('aria-pressed', String(enabled));
    toggle.querySelector('span').textContent = `Winter effects: ${enabled ? 'on' : 'off'}`;
  }
  function pauseWhenHidden() {
    document.documentElement.classList.toggle('winter-paused', document.hidden);
  }
  toggle.addEventListener('click', () => {
    enabled = !enabled;
    try { localStorage.setItem(key, enabled ? 'on' : 'off'); } catch (_) {}
    render();
  });
  document.addEventListener('visibilitychange', pauseWhenHidden);
  render();
  pauseWhenHidden();
  toggle.hidden = false;
})();
