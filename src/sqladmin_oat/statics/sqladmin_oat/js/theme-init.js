// Runs before the page is drawn: language, colour scheme and state of the sidebar.
(() => {
  const root = document.documentElement;
  const { lang, colorScheme } = document.currentScript.dataset;
  const prefersDark = matchMedia('(prefers-color-scheme: dark)');
  const read = (key) => {
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  };

  const apply = () => {
    const choice = colorScheme === 'auto' ? read('sqladmin-theme.color-scheme') || 'auto' : colorScheme;
    const dark = choice === 'dark' || (choice !== 'light' && prefersDark.matches);
    root.dataset.theme = choice;
    root.classList.toggle('dark', dark);
    // For stylesheets that are written for Bootstrap
    root.dataset.bsTheme = dark ? 'dark' : 'light';
  };

  root.lang = lang;
  apply();
  prefersDark.addEventListener('change', apply);
  addEventListener('storage', (event) => {
    if (event.key === 'sqladmin-theme.color-scheme') apply();
  });
  addEventListener('sqladmin-theme:color-scheme', (event) => {
    try {
      localStorage.setItem('sqladmin-theme.color-scheme', event.detail);
    } catch {
      // Private windows may refuse; the choice then lasts until the next page.
    }
    apply();
  });

  if (read('sqladmin-theme.sidebar') === 'closed') root.dataset.sidebar = 'closed';
})();
