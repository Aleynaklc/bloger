(function () {
  const toggleBtn = document.getElementById('theme-toggle');
  const root = document.documentElement;
  const metaTheme = document.querySelector('meta[name="theme-color"]');

  function setTheme(theme) {
    if (theme === 'dark') {
      root.setAttribute('data-theme', 'dark');
      localStorage.setItem('theme', 'dark');
      if (toggleBtn) toggleBtn.textContent = '☀️';
      if (metaTheme) metaTheme.setAttribute('content', '#0f172a');
    } else {
      root.removeAttribute('data-theme');
      localStorage.setItem('theme', 'light');
      if (toggleBtn) toggleBtn.textContent = '🌓';
      if (metaTheme) metaTheme.setAttribute('content', '#4f46e5');
    }
  }

  const prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  const saved = localStorage.getItem('theme') || (prefersDark ? 'dark' : 'light');
  setTheme(saved);

  if (toggleBtn) {
    toggleBtn.addEventListener('click', function () {
      const current = localStorage.getItem('theme') === 'dark' ? 'dark' : 'light';
      setTheme(current === 'dark' ? 'light' : 'dark');
    });
  }
})();
