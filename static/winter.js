(() => {
  const toggle = document.getElementById('winter-toggle');
  if (!toggle) return;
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
