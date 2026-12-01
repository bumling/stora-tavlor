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
      row.className = 'c';
      const url = https(item.url);
      const content = document.createElement(url ? 'a' : 'div');
      content.className = 'listing';
      if (url) {
        content.href = url;
        content.target = '_blank';
        content.rel = 'noopener';
      }
      const preview = document.createElement('div');
      preview.className = 'img';
      const imageUrl = https(item.image);
      if (imageUrl) {
        const image = document.createElement('img');
        image.src = imageUrl;
        image.alt = '';
        image.loading = 'lazy';
        image.addEventListener('error', () => image.remove(), {once: true});
        preview.append(image);
      }
      const size = document.createElement('em');
      size.textContent = item.size;
      preview.append(size);

      const details = document.createElement('div');
      details.className = 't';
      const title = document.createElement('b');
      title.textContent = item.title;
      details.append(title);
      const close = new Date(item.ends);
      const date = new Intl.DateTimeFormat('sv-SE', {
        dateStyle: 'medium', timeStyle: 'short', timeZone: 'Europe/Stockholm',
      }).format(close);
      const info = document.createElement('small');
      const state = close <= new Date() ? 'Auktionen har avslutats' :
        card ? 'Pågående auktion' : 'Saknas i aktuella listan';
      const time = document.createElement('time');
      time.dateTime = item.ends;
      time.textContent = date;
      info.append(state, time);
      content.append(preview, details, info);
      const remove = document.createElement('button');
      remove.className = 'favorite';
      remove.textContent = '♥';
      remove.title = 'Ta bort favorit';
      remove.setAttribute('aria-pressed', 'true');
      remove.setAttribute('aria-label', `Ta bort ${item.title} från favoriter`);
      remove.addEventListener('click', () => {
        const updated = read();
        updated.delete(id);
        if (save(updated)) {
          render(updated);
          (list.querySelector('button') || dialog.querySelector('form button')).focus();
        }
      });
      row.append(content, remove);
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
