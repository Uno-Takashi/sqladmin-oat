// The parts of the shell that Tabler's script does not know: sidebar, menu, colour scheme, password field,
// pages of a list.
(() => {
  const root = document.documentElement;

  const store = (key, value) => {
    try {
      localStorage.setItem(key, value);
    } catch {
      // Then the state lasts until the next page.
    }
  };
  // Now, and when the browser goes back to a page that it has kept
  const onShow = (action) => {
    action();
    addEventListener('pageshow', (event) => event.persisted && action());
  };

  // On a wide window the sidebar stands beside the page and can be closed. On a phone it opens over the page.
  const setUpSidebar = (toggle, sidebar) => {
    const layout = sidebar.parentElement;
    const narrow = matchMedia('(width <= 768px)');
    // In Oat's "always" layout the attribute opens the sidebar on a phone and closes it on a wide window.
    const isOpen = () => layout.hasAttribute('data-sidebar-open') === narrow.matches;
    const show = (open) => {
      layout.toggleAttribute('data-sidebar-open', open === narrow.matches);
      toggle.setAttribute('aria-expanded', open);
      document.getElementById('content').inert = narrow.matches && open;
    };
    const reset = () => show(!narrow.matches && root.dataset.sidebar !== 'closed');
    const closeDrawer = (returnFocus = true) => {
      if (!narrow.matches || !isOpen()) return;
      show(false);
      if (returnFocus) toggle.focus();
    };

    onShow(reset);
    requestAnimationFrame(() => root.setAttribute('data-ready', ''));
    narrow.addEventListener('change', reset);
    toggle.addEventListener('click', () => {
      show(!isOpen());
      if (narrow.matches) {
        if (isOpen()) sidebar.querySelector('a, summary')?.focus();
        return;
      }
      root.dataset.sidebar = isOpen() ? 'open' : 'closed';
      store('sqladmin-theme.sidebar', root.dataset.sidebar);
    });
    document.addEventListener('click', ({ target }) => {
      if (target.closest('#sidebar a') || !target.closest('#sidebar, [data-sidebar-toggle]')) closeDrawer();
    });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') closeDrawer();
    });
    // Tab goes on after the last entry. What has the focus must not be behind the drawer.
    document.addEventListener('focusin', ({ target }) => {
      if (!target.closest('#sidebar, [data-sidebar-toggle]')) closeDrawer(false);
    });
  };

  // The open categories, in the place where the script of sqladmin keeps them for its own menu
  const setUpMenu = (menu) => {
    const key = `sqladmin:menu:${menu.dataset.menu}`;
    const categories = [...menu.querySelectorAll('[data-menu-category]')];
    const current = categories.filter((category) => category.open);
    const remembered = () => {
      try {
        const names = JSON.parse(localStorage.getItem(key));
        return Array.isArray(names) ? names : [];
      } catch {
        return [];
      }
    };

    onShow(() => {
      const names = remembered();
      for (const category of categories) {
        category.open = current.includes(category) || names.includes(category.dataset.menuCategory);
      }
    });
    for (const category of categories) {
      const name = category.dataset.menuCategory;
      category.querySelector('summary').addEventListener('click', () => {
        const others = remembered().filter((other) => other !== name);
        // The click comes before the change.
        store(key, JSON.stringify(category.open ? others : [...others, name]));
      });
    }
  };

  const setUpColourScheme = (choices) => {
    const mark = () => {
      for (const choice of choices) {
        choice.setAttribute('aria-pressed', choice.dataset.themeChoice === root.dataset.theme);
      }
    };

    mark();
    new MutationObserver(mark).observe(root, { attributeFilter: ['data-theme'] });
    for (const choice of choices) {
      choice.addEventListener('click', () => {
        dispatchEvent(new CustomEvent('sqladmin-theme:color-scheme', { detail: choice.dataset.themeChoice }));
      });
    }
  };

  const setUpPassword = (button) => {
    button.addEventListener('click', () => {
      const input = document.getElementById(button.getAttribute('aria-controls'));
      const show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      button.setAttribute('aria-pressed', show);
    });
  };

  const toggle = document.querySelector('[data-sidebar-toggle]');
  const sidebar = document.getElementById('sidebar');
  const menu = document.querySelector('[data-menu]');
  if (toggle && sidebar) setUpSidebar(toggle, sidebar);
  if (menu) setUpMenu(menu);
  setUpColourScheme(document.querySelectorAll('[data-theme-choice]'));
  document.querySelectorAll('[data-password-toggle]').forEach(setUpPassword);
  // "prev" on the first page and "next" on the last one
  for (const link of document.querySelectorAll('.page-item.disabled > .page-link')) {
    link.setAttribute('aria-disabled', 'true');
  }
})();

// The text in TinyMCE is a page of its own, out of reach of the stylesheets: it gets the colours of its frame.
addEventListener('DOMContentLoaded', () => {
  if (!window.tinymce) return;
  const paint = (editor) => {
    // A new element has the new colours at once. The frame itself may still be in a transition.
    const area = editor.getContainer().querySelector('.tox-edit-area');
    const sample = area.cloneNode();
    area.after(sample);
    const { color, backgroundColor } = getComputedStyle(sample);
    Object.assign(editor.getBody().style, { color, backgroundColor });
    editor.getDoc().documentElement.style.colorScheme = document.documentElement.dataset.bsTheme;
    sample.remove();
  };
  const watch = (editor) => (editor.initialized ? paint(editor) : editor.on('init', () => paint(editor)));
  tinymce.get().forEach(watch);
  tinymce.on('AddEditor', ({ editor }) => watch(editor));
  const repaint = () => tinymce.get().filter((editor) => editor.initialized).forEach(paint);
  new MutationObserver(repaint).observe(document.documentElement, { attributeFilter: ['data-bs-theme'] });
});
