import { mountHours } from './hours.js';

const motion = matchMedia('(prefers-reduced-motion: reduce)');
const mouse = matchMedia('(hover: hover) and (pointer: fine)');
const home = document.body.classList.contains('home-page');
const mobileMenu = document.querySelector('[data-mobile-menu]');
const mobileToggle = mobileMenu.querySelector('summary');

mobileMenu.addEventListener('click', event => {
  if (event.target.closest('a')) mobileMenu.open = false;
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && mobileMenu.open && mobileToggle.getClientRects().length) {
    mobileMenu.open = false;
    mobileToggle.focus();
  }
});

const header = document.querySelector('[data-header-bar]');
const progress = document.querySelector('[data-progress]');
function updateScroll() {
  const root = document.documentElement;
  const distance = Math.max(1, root.scrollHeight - root.clientHeight);
  progress.style.setProperty('--progress', Math.min(1, Math.max(0, root.scrollTop / distance)));
  header.classList.toggle('scrolled', root.scrollTop > 20);
}
addEventListener('scroll', updateScroll, { passive: true });
addEventListener('resize', updateScroll, { passive: true });
if ('ResizeObserver' in window) new ResizeObserver(updateScroll).observe(document.body);
updateScroll();

for (const section of document.querySelectorAll('[data-news]')) {
  const buttons = [...section.querySelectorAll('[data-filter]')];
  const cards = [...section.querySelectorAll('[data-news-card]')];
  const more = section.querySelector('[data-more-news]');
  const batchSize = 15;
  let limit = more ? batchSize : Infinity;
  let tag = 'all';

  function filter() {
    let count = 0;
    let firstShown;
    for (const card of cards) {
      const matches = tag === 'all' || tag === card.dataset.newsCard;
      const show = matches && count < limit;
      if (show && card.hidden) firstShown ??= card;
      card.hidden = !show;
      if (matches) {
        card.dataset.alternate = String(count % 2 === 1);
        count++;
      }
    }
    if (more) more.hidden = count <= limit;
    return firstShown;
  }

  for (const button of buttons) {
    button.addEventListener('click', () => {
      tag = button.dataset.filter;
      limit = more ? batchSize : Infinity;
      for (const option of buttons) option.setAttribute('aria-pressed', String(option === button));
      filter();
    });
  }
  section.querySelector('[data-news-filters]').hidden = false;
  more?.addEventListener('click', () => {
    limit += batchSize;
    filter()?.focus();
  });
  filter();
}

const hours = document.querySelector('[data-hours]');
if (hours) mountHours(hours);

const encodedEmail = document.querySelector('meta[name="official-email"]')?.content;
if (encodedEmail) {
  for (const button of document.querySelectorAll('[data-email]')) {
    button.hidden = false;
    button.addEventListener('click', () => {
      const address = [...encodedEmail].reverse().join('');
      const link = document.createElement('a');
      link.className = button.className;
      link.href = `mailto:${address}`;
      link.textContent = address;
      button.replaceWith(link);
      link.focus();
    }, {once: true});
  }
}

const contactMap = document.querySelector('[data-contact-map]');
if (contactMap) {
  const draw = () => import('./contact-map.js').then(({ mountMap }) => mountMap(contactMap)).catch(() => {});
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      observer.disconnect();
      draw();
    }, { rootMargin: '160px' });
    observer.observe(contactMap);
  } else {
    draw();
  }
}

function particle(content, x, y, size, layer) {
  const element = document.createElement('span');
  element.textContent = content;
  element.setAttribute('aria-hidden', 'true');
  Object.assign(element.style, {
    position: 'fixed', left: `${x}px`, top: `${y}px`,
    pointerEvents: 'none', fontSize: `${size}px`, zIndex: layer,
  });
  document.body.append(element);
  return element;
}

function burst(event, items = ['💛', '⭐', '🐾', '✨', '📖'], count = 12) {
  if (motion.matches || !Element.prototype.animate) return;
  const rect = event.currentTarget.getBoundingClientRect();
  const x = event.detail ? event.clientX : rect.left + rect.width / 2;
  const y = event.detail ? event.clientY : rect.top + rect.height / 2;
  for (let i = 0; i < count; i++) {
    const piece = particle(items[i % items.length], x, y, 14 + Math.random() * 16, 100);
    const angle = Math.random() * 2 * Math.PI;
    const distance = 50 + Math.random() * 100;
    const dx = Math.cos(angle) * distance;
    const dy = Math.sin(angle) * distance;
    piece.animate([
      { transform: 'translate(-50%, -50%) scale(.3)', opacity: 1 },
      { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy - 40}px)) rotate(${Math.random() * 80 - 40}deg)`, opacity: 1, offset: .6 },
      { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy + 40}px)) scale(.8)`, opacity: 0 },
    ], { duration: 900 + Math.random() * 500, easing: 'cubic-bezier(.2,.8,.3,1)' }).onfinish = () => piece.remove();
  }
}

const phrases = {
  cat: ['Мур-р! У нас столько интересных историй!', 'Проходи, у нас уютно и книжно!', 'Любишь читать? Тогда мы с тобой подружимся!',  'Сегодня отличный день, чтобы открыть новую книгу!', 'Устраивайся поудобнее, приключения уже ждут!', 'Мур-мур! Хорошая книга — лучший друг!', 'В нашей библиотеке скуке вход запрещён!', 'Не забудь вернуть книгу, а то я буду скучать!', 'Здесь каждая полка хранит маленькое чудо!', 'Добро пожаловать! Я тут за главного по уюту!', 'Мур-р… а есть книжка про котиков?'],
  squirrel: ['Я запасаю книжки на зиму!', 'Орешки — потом, книжки — сейчас!'],
  fox: ['Хитрый план: взять три книжки!', 'Рыжий читатель на связи!'],
  hedgehog: ['Фыр-фыр! Тихо, я читаю.', 'Колючки не мешают читать!'],
  bunny: ['Прыг-скок в библиотеку!', 'Морковка — это закладка!'],
  owl: ['Ух-х! Мудрые читают у нас.', 'Сова не спит — сова читает!'],
};
for (const button of document.querySelectorAll('[data-pet]')) {
  button.disabled = false;
  const figure = button.firstElementChild;
  const reply = button.parentElement.querySelector('.pet-reply');
  let timer;
  button.addEventListener('click', event => {
    if (!motion.matches) {
      figure.classList.remove('hop');
      void figure.offsetWidth;
      figure.classList.add('hop');
      burst(event);
    }
    if (reply) {
      const lines = phrases[button.dataset.pet];
      reply.textContent = lines[Math.floor(Math.random() * lines.length)];
      clearTimeout(timer);
      timer = setTimeout(() => { reply.textContent = ''; }, 2600);
    }
  });
}
for (const link of document.querySelectorAll('[data-sparkles]')) {
  link.addEventListener('click', event => burst(event, ['⭐', '✨'], 6));
}
for (const button of document.querySelectorAll('[data-copy]')) {
  if (!navigator.clipboard?.writeText) continue;
  button.hidden = false;
  const label = button.textContent;
  const message = button.parentElement.querySelector('[data-copy-status]');
  let timer;
  button.addEventListener('click', async event => {
    try {
      const write = navigator.clipboard.writeText(button.dataset.copy);
      burst(event, ['✅', '✨', '💛'], 8);
      await write;
      button.textContent = 'Скопировано!';
      message.textContent = 'Скопировано в буфер обмена';
    } catch {
      message.textContent = 'Не удалось скопировать. Выделите и скопируйте текст вручную.';
      button.textContent = 'Не удалось скопировать';
    }
    clearTimeout(timer);
    timer = setTimeout(() => { button.textContent = label; message.textContent = ''; }, 1800);
  });
}

if (home && 'IntersectionObserver' in window && !motion.matches) {
  const reveals = new IntersectionObserver(entries => {
    for (const { target, isIntersecting } of entries) {
      if (!isIntersecting) continue;
      reveals.unobserve(target);
      target.classList.remove('pending');
    }
  }, { threshold: .12 });
  for (const block of document.querySelectorAll('.reveal')) {
    block.classList.add('pending');
    reveals.observe(block);
  }
}

for (const card of document.querySelectorAll('[data-tilt]')) {
  card.addEventListener('pointermove', event => {
    if (!mouse.matches || motion.matches || event.pointerType !== 'mouse') return;
    const box = card.getBoundingClientRect();
    const x = (event.clientX - box.left) / box.width - .5;
    const y = (event.clientY - box.top) / box.height - .5;
    const angle = Number(card.dataset.tilt);
    card.style.setProperty('--rx', `${-y * angle}deg`);
    card.style.setProperty('--ry', `${x * angle}deg`);
    card.style.setProperty('--gx', `${(x + .5) * 100}%`);
    card.style.setProperty('--gy', `${(y + .5) * 100}%`);
  });
  card.addEventListener('pointerleave', () => {
    card.style.removeProperty('--rx');
    card.style.removeProperty('--ry');
  });
}

const scene = document.querySelector('[data-parallax]');
scene?.addEventListener('pointermove', event => {
  if (!mouse.matches || motion.matches || event.pointerType !== 'mouse') return;
  const rect = scene.getBoundingClientRect();
  scene.style.setProperty('--mx', (event.clientX - rect.left) / rect.width - .5);
  scene.style.setProperty('--my', (event.clientY - rect.top) / rect.height - .5);
});
scene?.addEventListener('pointerleave', () => {
  scene.style.removeProperty('--mx');
  scene.style.removeProperty('--my');
});
const magnetic = document.querySelector('[data-magnetic]');
magnetic?.addEventListener('pointermove', event => {
  if (!mouse.matches || motion.matches || event.pointerType !== 'mouse') return;
  const box = magnetic.getBoundingClientRect();
  magnetic.style.translate = `${(event.clientX - box.left - box.width / 2) * .25}px ${(event.clientY - box.top - box.height / 2) * .25}px`;
});
magnetic?.addEventListener('pointerleave', () => { magnetic.style.translate = ''; });

if (home) {
  const figures = [...document.querySelectorAll('.animal')].map(figure => [figure, figure.querySelectorAll('[data-pupil]')]);
  let frame;
  let x, y;
  let lastX = 0, lastY = 0, side = 1;
  window.addEventListener('pointermove', event => {
    if (!mouse.matches || motion.matches || event.pointerType !== 'mouse') return;
    x = event.clientX;
    y = event.clientY;
    frame ??= requestAnimationFrame(() => {
      frame = undefined;
      for (const [figure, pupils] of figures) {
        if (figure.classList.contains('asleep')) continue;
        const box = figure.getBoundingClientRect();
        if (!box.width || box.bottom < 0 || box.top > innerHeight) continue;
        const dx = x - (box.left + box.width / 2);
        const dy = y - (box.top + box.height / 2);
        const factor = 5 / Math.max(220, Math.hypot(dx, dy));
        for (const pupil of pupils) pupil.style.transform = `translate(${dx * factor}px, ${dy * factor}px)`;
      }
    });

    const dx = x - lastX;
    const dy = y - lastY;
    const distance = Math.hypot(dx, dy);
    if (distance < 60 || !Element.prototype.animate) return;
    const angle = Math.atan2(dy, dx) * 180 / Math.PI + 90;
    const paw = particle('', x - dy / distance * 9 * side, y + dx / distance * 9 * side, 0, 5);
    paw.className = 'cursor-paw';
    paw.style.transform = `translate(-50%, -50%) rotate(${angle}deg)`;
    paw.animate([{ opacity: .8 }, { opacity: 0 }], { duration: 1500, easing: 'ease-out' }).onfinish = () => paw.remove();
    lastX = x;
    lastY = y;
    side *= -1;
  }, { passive: true });
}
