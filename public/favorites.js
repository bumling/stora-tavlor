(() => {
  const key = 'stora-tavlor:favorites:v1';
  const dialog = document.querySelector('#favorites');
  const list = document.querySelector('#saved-list');
  const open = document.querySelector('#open-favorites');
  const status = document.querySelector('#favorite-status');
  const live = new Map([...document.querySelectorAll('.c')].map(card => [card.dataset.id, card]));

  function read() {
    try {
      return new Map(JSON.parse(localStorage.getItem(key) || '[]'));
    } catch {
      return new Map();
    }
  }

  function save(entries) {
    try {
      localStorage.setItem(key, JSON.stringify([...entries]));
      status.textContent = '';
      return true;
    } catch {
      status.textContent = 'Det gick inte att spara favoriter i den här webbläsaren.';
      return false;
    }
  }

  function snapshot(card) {
    return {
      title: [...card.querySelector('.t').children].map(node => node.textContent).filter(Boolean).join(' – '),
      size: card.querySelector('.img em').textContent,
      ends: card.querySelector('time').dateTime,
      url: card.querySelector('a').href,
      image: card.querySelector('img')?.getAttribute('src') || '',
    };
  }

  function https(value) {
    try {
      const url = new URL(value);
      return url.protocol === 'https:' ? url.href : '';
    } catch {
      return '';
    }
  }

  function render(entries = read()) {
    open.textContent = `Favoriter (${entries.size})`;
    for (const [id, card] of live) {
      const button = card.querySelector('.favorite');
      const saved = entries.has(id);
      button.textContent = saved ? '♥' : '♡';
      button.setAttribute('aria-pressed', String(saved));
    }
    if (!dialog.open) return;
    list.replaceChildren();
    if (!entries.size) {
      list.textContent = 'Du har inga sparade favoriter.';
      return;
    }
    for (const [id, stored] of [...entries].reverse()) {
      const card = live.get(id);
      const item = card ? snapshot(card) : stored;
      const row = document.createElement('li');
      const imageUrl = https(item.image);
      if (imageUrl) {
        const image = document.createElement('img');
        image.src = imageUrl;
        image.alt = '';
        image.addEventListener('error', () => image.remove(), {once: true});
        row.append(image);
      }
      const details = document.createElement('div');
      const url = https(item.url);
      const title = document.createElement(url ? 'a' : 'b');
      title.textContent = item.title;
      if (url) {
        title.href = url;
        title.target = '_blank';
        title.rel = 'noopener';
      }
      const close = new Date(item.ends);
      const date = new Intl.DateTimeFormat('sv-SE', {
        dateStyle: 'medium', timeStyle: 'short', timeZone: 'Europe/Stockholm',
      }).format(close);
      const info = document.createElement('p');
      const state = close <= new Date() ? 'Auktionen har avslutats' :
        card ? 'Pågående auktion' : 'Saknas i aktuella listan';
      info.textContent = `${item.size} · ${state} · ${date}`;
      details.append(title, info);
      const remove = document.createElement('button');
      remove.textContent = 'Ta bort';
      remove.setAttribute('aria-label', `Ta bort ${item.title} från favoriter`);
      remove.addEventListener('click', () => {
        const updated = read();
        updated.delete(id);
        if (save(updated)) {
          render(updated);
          (list.querySelector('button') || dialog.querySelector('form button')).focus();
        }
      });
      row.append(details, remove);
      list.append(row);
    }
  }

  for (const [id, card] of live) {
    card.querySelector('.favorite').addEventListener('click', () => {
      const entries = read();
      if (entries.has(id)) entries.delete(id);
      else entries.set(id, snapshot(card));
      if (save(entries)) render(entries);
    });
  }
  open.addEventListener('click', () => {
    dialog.showModal();
    render();
  });
  window.addEventListener('storage', event => {
    if (event.key === key || event.key === null) render();
  });
  render();
})();
