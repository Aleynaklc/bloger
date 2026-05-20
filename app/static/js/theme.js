// static/js/theme.js
(function () {
  const toggleBtn = document.getElementById('theme-toggle');
  const root = document.documentElement;

  function setTheme(theme) {
    if (theme === 'dark') {
      root.setAttribute('data-theme', 'dark');
      localStorage.setItem('theme', 'dark');
      if (toggleBtn) toggleBtn.textContent = '☀️';
    } else {
      root.removeAttribute('data-theme');
      localStorage.setItem('theme', 'light');
      if (toggleBtn) toggleBtn.textContent = '🌓';
    }
  }

  // On load: apply saved theme
  const saved = localStorage.getItem('theme') || (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  setTheme(saved);

  if (toggleBtn) {
    toggleBtn.addEventListener('click', function () {
      const current = localStorage.getItem('theme') === 'dark' ? 'dark' : 'light';
      setTheme(current === 'dark' ? 'light' : 'dark');
    });
  }
  

})();

