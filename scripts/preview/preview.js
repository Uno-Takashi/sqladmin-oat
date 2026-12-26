// Makes static pages of the admin usable: answers what sqladmin's scripts ask the server.
// Loaded in the head, before the scripts of the page start.
(() => {
  const MISSING = '#static-preview';
  const TEXTS = {
    en: ['Static preview', 'This needs a server. It is not part of the preview.'],
    az: ['Statik önizləmə', 'Bunun üçün server lazımdır. Önizləməyə daxil deyil.'],
    de: ['Statische Vorschau', 'Dafür ist ein Server nötig. Es gehört nicht zur Vorschau.'],
    fr: ['Aperçu statique', 'Ceci nécessite un serveur et ne fait pas partie de l’aperçu.'],
    ja: ['静的プレビュー', 'この操作にはサーバーが必要です。プレビューには含まれていません。'],
    ru: ['Статический просмотр', 'Для этого нужен сервер. В просмотр это не входит.'],
    tr: ['Statik önizleme', 'Bunun için bir sunucu gerekir. Önizlemeye dahil değildir.'],
  };
  // The folder of this language, such as `/de/`
  const folder = new URL('.', document.querySelector('script[src$="answers.js"]').src);
  const [title, missing] = TEXTS[folder.pathname.split('/').at(-2)] ?? TEXTS.en;

  let bar;
  let status;
  let timer;
  const explain = () => {
    status.textContent = missing;
    clearTimeout(timer);
    timer = setTimeout(() => (status.textContent = ''), 4000);
  };
  document.addEventListener('DOMContentLoaded', () => {
    bar = document.createElement('aside');
    // In the top layer, above dialogs
    bar.popover = 'manual';
    bar.className = 'preview-bar';
    bar.ariaLabel = title;
    status = document.createElement('span');
    status.role = 'status';
    bar.append(title, status);
    document.body.append(bar);
    bar.showPopover();
    // The search of a list opens the same page with a query.
    if (location.search) explain();
  });

  // What is not there. On the window, so that it comes before the scripts of the page.
  const stop = (event) => {
    event.preventDefault();
    event.stopImmediatePropagation();
  };
  addEventListener(
    'click',
    (event) => {
      const element = event.target.closest?.('a, [hx-delete]');
      if (element?.getAttribute('href') !== MISSING && !element?.hasAttribute('hx-delete')) return;
      stop(event);
      explain();
    },
    true,
  );
  addEventListener(
    'submit',
    (event) => {
      stop(event);
      const next = event.target.getAttribute('action');
      if (next?.endsWith('.html')) location.assign(next);
      else explain();
    },
    true,
  );
  // sqladmin sends the form of an action itself, and opens the address of an action without a form.
  HTMLFormElement.prototype.submit = explain;
  addEventListener('hashchange', () => {
    if (!location.hash.startsWith(MISSING)) return;
    history.replaceState(null, '', location.pathname);
    explain();
  });

  // The search in relations. Before the handlers that jQuery calls when the page is ready.
  document.addEventListener('DOMContentLoaded', () => {
    window.jQuery?.ajaxTransport('+*', (options) => {
      const url = new URL(options.url, location.href);
      const stored = window.PREVIEW[`${url.pathname.slice(folder.pathname.length)}?${url.searchParams.get('name')}`];
      if (!stored) return undefined;
      const term = url.searchParams.get('term').toLowerCase();
      const results = stored.filter((item) => item.text.toLowerCase().includes(term)).slice(0, 10);
      return {
        send: (_headers, done) => done(200, 'success', { text: JSON.stringify({ results }) }),
        abort() {},
      };
    });
  });
})();
