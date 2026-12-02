# План редизайна: «Библиотека Шакши» (ЦСДБ, филиал №16)

> Документ для агента-исполнителя. Рабочий макет — это страница, которую вы сейчас смотрите (React + Tailwind). Реальный сайт — статический (AFCMS 0.2.0 + GitHub Pages), поэтому **в боевой версии всё делается на чистом HTML/CSS + небольшом TS-модуле**, без React. Примеры ниже — именно в таком виде.

## 0. Коротко

- **Идея:** «Книжный лес» — тёплая, мягкая, «стикерная» эстетика. Каждый раздел сайта охраняет свой зверёк.
- **Зверята:** котик 🐱, белочка 🐿️, лисёнок 🦊, ёжик 🦔, зайка 🐰, сова 🦉. Все — одним стилем (круглые формы, толстый коричневый контур, румянец на щеках, глазки-блёстки).
- **Главные «фишки»:** глаза зверят следят за курсором, зверята отвечают по клику, следы лапок за курсором, 3D-наклон карточек, «живой» режим работы («открыто сейчас», сова спит когда закрыто), прогресс-лапка при прокрутке, счётчики, бегущая строка.
- **Не ломаем:** адреса страниц `/csdbf16/...`, содержимое, навигацию, внешние ссылки (каталог, запрос книги, СВО, антитеррор).
- **Заметка про картинку-референс:** во входных данных картинки со зверями не было, поэтому набор взят типовой для детской библиотеки (котик, белочка + лиса, ёж, заяц, сова). Если появится референс — меняются только SVG-файлы зверей, остальной план не затрагивается.

## 1. Аудит текущего сайта

| Что есть | Проблема | Решение в редизайне |
| --- | --- | --- |
| Меню: Главная, Новости, Информация о работе, Павлов родник, Контакты, Коллегам | Дублируется (верхнее и боковое), для ребёнка скучно | Одно «таблеточное» меню + быстрые «тропинки» на главной |
| Главная — практически пустая | Нет приветствия и эмоций | Hero со сценой «полка с книгами и зверята» |
| Новости — длинный список из ~250 ссылок | Нет дат, картинок, фильтров | Карточки с цветом, зверьком и тегом + фильтр-чипы |
| Режим работы — текст про летний/зимний график | Нужно считать в уме | Живой виджет: «открыто до 18:00», неделя по дням |
| Услуги — длинный «столбик» с дефисами | Трудно читать | Иконки-пузырьки + бейджи возрастов 0+…18+ |
| Контакты — текст | Нет карты и быстрых действий | Карточка + мини-карта + «позвонить / маршрут / скопировать» |

## 2. Концепция и настроение

- **Тон:** дружелюбный, чуть озорной, но читаемый для родителей. Заголовки — рукодельные, текст — спокойный.
- **Форма:** всё круглое. Радиусы 24–32px у карточек, 999px у кнопок.
- **Объём:** толстый контур `3px` цвета «шоколад» и жёсткая тень без размытия — эффект наклейки/стикера.
- **Цвет:** тёплая бумага + 6 конфетных акцентов (по одному на зверька).
- **Движение:** всё мягкое и «пружинистое» (hop, float, wag). При `prefers-reduced-motion` — выключается.

## 3. Дизайн-система

### 3.1 Токены

| Токен | Значение | Где используем |
| --- | --- | --- |
| `--color-cream` | `#FFF8EC` | фон страницы (бумага) |
| `--color-ink` | `#4A2F27` | текст и контуры (не чёрный!) |
| `--color-sun` | `#FFC93C` | главный акцент, кнопки, выделение |
| `--color-coral` | `#FF7A59` | CTA, подчёркивания, лента |
| `--color-mint` | `#5ED6B0` | «открыто», успех, белочка |
| `--color-sky` | `#6EC1FF` | каталог, режим работы |
| `--color-lilac` | `#B79CFF` | сова, Пушкинская карта |
| `--color-bubble` | `#FF9FB8` | румянец, заяц, запрос книги |

Контраст: `ink` на `cream` ≈ 11:1, на `sun` ≈ 8:1 — проходит WCAG AAA. Белый текст используем **только** на `coral` и только крупным/жирным шрифтом.

### 3.2 Шрифты

- Заголовки: **Comfortaa** 700 (круглый, есть кириллица).
- Текст: **Nunito** 400/600/800 (мягкий, отлично читается детьми).
- Рукописные подписи: **Caveat** 600/700 — только короткие реплики и подписи, не более 6 слов.

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@600;700&family=Comfortaa:wght@500;700&family=Nunito:wght@400;600;800&display=swap" rel="stylesheet">
```

Для приватности и скорости лучше скачать woff2 в `static/fonts/` и подключить через `@font-face` с `font-display: swap`.

### 3.3 Базовые компоненты (CSS)

```css
:root {
  --ink: #4a2f27; --sun: #ffc93c; --coral: #ff7a59; --cream: #fff8ec;
}

/* Стикер-карточка */
.sticker {
  border: 3px solid var(--ink);
  border-radius: 28px;
  box-shadow: 0 6px 0 0 var(--ink);
  background: #fffdf7;
}

/* Кнопка-«пупырка»: нажимается как настоящая */
.btn {
  display: inline-flex; align-items: center; gap: .6rem;
  padding: .85rem 1.5rem; border-radius: 999px;
  border: 3px solid var(--ink); box-shadow: 0 5px 0 0 var(--ink);
  font: 700 1rem Comfortaa, sans-serif; color: var(--ink);
  transition: transform .15s, box-shadow .15s;
}
.btn:hover  { transform: translateY(-3px); box-shadow: 0 8px 0 0 var(--ink); }
.btn:active { transform: translateY(4px);  box-shadow: 0 1px 0 0 var(--ink); }

/* Фон-бумага в горошек */
body {
  background: var(--cream) radial-gradient(rgb(74 47 39 / .07) 1.5px, transparent 1.5px) 0 0 / 26px 26px;
}

/* Волнистое подчёркивание ключевого слова в h1 */
.wavy { text-decoration: underline wavy var(--coral); text-decoration-thickness: 4px; text-underline-offset: 8px; }
```

### 3.4 Анимации (CSS-only)

```css
@keyframes float { 50% { transform: translateY(-10px); } }
@keyframes hop {                       /* прыжок при клике */
  20% { transform: scale(1.12, .86); }
  45% { transform: translateY(-26px) scale(.94, 1.1); }
  70% { transform: scale(1.07, .93); }
}
@keyframes blink { 90%, 100% { transform: scaleY(1); } 94% { transform: scaleY(.08); } }
@keyframes wag   { 0%, 100% { transform: rotate(-7deg); } 50% { transform: rotate(9deg); } }

.blink { transform-box: fill-box; transform-origin: center; animation: blink 5.5s infinite; }
.wag   { transform-box: fill-box; transform-origin: 10% 90%; animation: wag 3.2s ease-in-out infinite; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: .001ms !important; transition-duration: .001ms !important; }
}
```

## 4. Зверята

### 4.1 Роли

| Зверёк | Характер | Где живёт | Реплики по клику |
| --- | --- | --- | --- |
| Котик | хозяин библиотеки, радушный | Hero (центр), логотип, «открыто» | «Мяу! Заходи читать!» |
| Белочка | запасливая, про услуги и «всё бесплатно» | блок услуг, «Досуг Шакши» | «Я запасаю книжки на зиму!» |
| Сова | мудрая, про права, режим, закрытое время | «Пушкинская карта», «закрыто» | «Сова не спит — сова читает!» |
| Лисёнок | хитрый, про краеведение | «Модельная библиотека», башкирские темы | «Хитрый план: взять три книжки!» |
| Ёжик | спокойный, про природу и «Павлов родник» | природа, футер | «Фыр-фыр! Тихо, я читаю.» |
| Зайка | прыгучий, про лето и запрос книги | лето, «Запрос книги» | «Морковка — это закладка!» |

### 4.2 Правила рисования (чтобы стиль не разъехался)

1. Холст `viewBox="0 0 200 200"`, контур `stroke="#4A2F27"`, `stroke-width="4"`, `stroke-linejoin="round"`.
2. Голова — крупный овал (≈70% высоты), глаза широко расставлены и **ниже середины головы** — так выглядит «по-детски».
3. Глаза: тёмный овал + белый блик справа сверху. Рот — «w» или маленький треугольник носа.
4. На щеках розовый румянец `#FF9FB8` с `opacity .65`.
5. У каждого зверя «реквизит»: белка — жёлудь, ёж — яблочко, заяц — морковка, лиса — белый кончик хвоста.
6. Один зверь = один файл `static/animals/<name>.svg` (inline в HTML, чтобы глаза двигались).

### 4.3 Глаза как отдельная группа

Каждый глаз оборачивается в `<g data-pupil>` — к нему привязывается слежение за курсором. Моргание — отдельная анимация на самом эллипсе (чтобы не конфликтовать с `transform` группы).

```html
<g data-pupil>
  <ellipse class="blink" cx="70" cy="108" rx="8" ry="9.6" fill="#4A2F27"/>
  <circle cx="72.4" cy="104.4" r="2.9" fill="#fff"/>
</g>
```

## 5. Структура сайта

Старые URL **не меняются**. Новая только визуальная и смысловая раскладка главной.

| Блок главной | Содержимое | Источник |
| --- | --- | --- |
| Шапка-«таблетка» | логотип-котик, меню, прогресс-лапка | `data/navigation` |
| Hero | заголовок «Читай, играй, открывай мир!», 2 CTA, статус «открыто» | `content/index.md` |
| Тропинки | 6 карточек: каталог, запрос книги, Пушкинская карта, Досуг Шакши, Модельная библиотека, Павлов родник | существующие ссылки |
| Новости | 12–15 последних, фильтр-чипы по тегам | `content/news` |
| Что мы умеем | «Всё бесплатно!», счётчик 2246 изданий МАРС, 10 услуг, бейджи 0+…18+ | `work/services` |
| Режим работы | живой виджет, неделя, летний/зимний график | `work/hours` |
| Контакты | адрес, телефон, e-mail, мини-карта | `contacts` |
| Футер | зверята из травы, ссылки: антитеррор, СВО, постановление, коллегам | существующие |

> Серьёзные разделы («Противодействие терроризму», «СВО») оформляем **спокойнее**: без прыгающих зверей и конфетти, белая карточка, сова-«наблюдатель». Тон должен быть уважительным.

## 6. «Крутые» JS/TS-элементы (vanilla, для статического сайта)

Все эффекты подключаются **одним** файлом `static/js/fx.ts` через атрибуты `data-fx="..."`. Если JS не загрузился — сайт остаётся полностью читаемым.

### 6.1 Каркас модуля

```ts
// static/js/fx.ts
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;

type Init = (el: HTMLElement) => void;
const registry: Record<string, Init> = {};

export function register(name: string, init: Init) { registry[name] = init; }

export function boot(root: ParentNode = document) {
  root.querySelectorAll<HTMLElement>('[data-fx]').forEach((el) => {
    el.dataset.fx!.split(/\s+/).forEach((n) => registry[n]?.(el));
  });
}
document.addEventListener('DOMContentLoaded', () => boot());
```

### 6.2 Глаза следят за курсором — `data-fx="eyes"`

```ts
register('eyes', (svg) => {
  if (reduced) return;
  const pupils = [...svg.querySelectorAll<SVGGElement>('[data-pupil]')];
  let raf = 0, x = 0, y = 0;

  const apply = () => {
    raf = 0;
    const r = svg.getBoundingClientRect();
    const dx = x - (r.left + r.width / 2), dy = y - (r.top + r.height / 2);
    const dist = Math.hypot(dx, dy) || 1;
    const k = Math.min(1, dist / 220) * 5;          // не более 5 единиц viewBox
    pupils.forEach((p) => (p.style.transform = `translate(${dx / dist * k}px, ${dy / dist * k}px)`));
  };
  addEventListener('pointermove', (e) => { x = e.clientX; y = e.clientY; raf ||= requestAnimationFrame(apply); }, { passive: true });
});
```

### 6.3 Зверёк отвечает по клику — `data-fx="pet"`

```html
<button class="pet" data-fx="pet" data-says="Мяу! Заходи читать!|Мур-р… есть книжка про котиков?">
  <!-- inline SVG зверька -->
</button>
```

```ts
register('pet', (el) => {
  const phrases = (el.dataset.says ?? '').split('|').filter(Boolean);
  let t = 0;
  el.addEventListener('click', (e) => {
    burst((e as MouseEvent).clientX, (e as MouseEvent).clientY);
    el.classList.remove('hop'); void el.offsetWidth; el.classList.add('hop');   // перезапуск анимации
    if (!phrases.length) return;
    el.querySelector('.bubble')?.remove();
    const b = Object.assign(document.createElement('span'), { className: 'bubble', textContent: phrases[Math.random() * phrases.length | 0] });
    el.parentElement!.append(b);
    clearTimeout(t); t = setTimeout(() => b.remove(), 2600);
  });
});
```

### 6.4 Салют из эмодзи (Web Animations API, 0 зависимостей)

```ts
export function burst(x: number, y: number, items = ['💛', '⭐', '🐾', '✨', '📖'], n = 12) {
  if (reduced) return;
  for (let i = 0; i < n; i++) {
    const el = document.createElement('span');
    el.textContent = items[i % items.length];
    Object.assign(el.style, { position: 'fixed', left: x + 'px', top: y + 'px', pointerEvents: 'none', zIndex: '100', fontSize: 14 + Math.random() * 16 + 'px' });
    document.body.append(el);
    const a = Math.random() * Math.PI * 2, d = 50 + Math.random() * 100;
    const dx = Math.cos(a) * d, dy = Math.sin(a) * d;
    el.animate([
      { transform: 'translate(-50%,-50%) scale(.3)', opacity: 1 },
      { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy - 40}px)) scale(1)`, opacity: 1, offset: .6 },
      { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy + 40}px)) scale(.8)`, opacity: 0 },
    ], { duration: 900 + Math.random() * 500, easing: 'cubic-bezier(.2,.8,.3,1)' }).onfinish = () => el.remove();
  }
}
```

### 6.5 3D-наклон карточки с бликом — `data-fx="tilt"`

```css
.tilt { transform: perspective(800px) rotateX(var(--rx, 0)) rotateY(var(--ry, 0)); transition: transform .25s ease-out; position: relative; }
.tilt::after { content: ''; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; opacity: 0; transition: opacity .25s;
  background: radial-gradient(circle at var(--gx, 50%) var(--gy, 0), rgb(255 255 255 / .5), transparent 55%); }
.tilt:hover::after { opacity: 1; }
```

```ts
register('tilt', (el) => {
  if (reduced || !fine) return;
  el.addEventListener('pointermove', (e) => {
    const r = el.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
    el.style.cssText += `--rx:${-y * 8}deg;--ry:${x * 8}deg;--gx:${(x + .5) * 100}%;--gy:${(y + .5) * 100}%`;
  });
  el.addEventListener('pointerleave', () => { el.style.setProperty('--rx', '0deg'); el.style.setProperty('--ry', '0deg'); });
});
```

### 6.6 Следы лапок за курсором (только десктоп)

```ts
if (!reduced && fine) {
  let lx = 0, ly = 0, side = 1;
  addEventListener('pointermove', (e) => {
    const dx = e.clientX - lx, dy = e.clientY - ly, dist = Math.hypot(dx, dy);
    if (dist < 80) return;                                   // шаг лапки
    const ang = Math.atan2(dy, dx) * 180 / Math.PI + 45;
    const ox = -dy / dist * 9 * side, oy = dx / dist * 9 * side; side *= -1;   // левая/правая
    lx = e.clientX; ly = e.clientY;
    const p = Object.assign(document.createElement('span'), { textContent: '🐾' });
    Object.assign(p.style, { position: 'fixed', left: e.clientX + ox + 'px', top: e.clientY + oy + 'px', pointerEvents: 'none', transform: `translate(-50%,-50%) rotate(${ang}deg)` });
    document.body.append(p);
    p.animate([{ opacity: .6 }, { opacity: 0 }], { duration: 1500 }).onfinish = () => p.remove();
  }, { passive: true });
}
```

### 6.7 Параллакс в Hero — `data-fx="parallax"`

Курсор задаёт две CSS-переменные, каждый слой смещается на свою глубину. Никакого `requestAnimationFrame` — только `transform` + `transition`.

```html
<section class="hero" data-fx="parallax">
  <span class="cloud" style="--d:-30">☁️</span>
  <div class="pet-owl"  style="--d:18"></div>
  <div class="pet-cat"  style="--d:34"></div>
  <div class="pet-bunny" style="--d:50"></div>
</section>
```

```css
.hero [style*="--d"] { transform: translate(calc(var(--mx, 0) * var(--d) * 1px), calc(var(--my, 0) * var(--d) * 1px)); transition: transform .25s ease-out; }
```

```ts
register('parallax', (el) => {
  if (reduced || !fine) return;
  el.addEventListener('pointermove', (e) => {
    const r = el.getBoundingClientRect();
    el.style.setProperty('--mx', String((e.clientX - r.left) / r.width - .5));
    el.style.setProperty('--my', String((e.clientY - r.top) / r.height - .5));
  });
});
```

### 6.8 «Живой» режим работы — `data-fx="hours"`

Самая полезная фишка: родитель сразу видит, открыто ли сейчас. Расписание берётся со страницы «Режим работы». Время считаем **по Уфе**, а не по часовому поясу посетителя.

```ts
type Day = { hours: [number, number] | null; reason?: string };
const TZ = 'Asia/Yekaterinburg';                               // UTC+5, как в Уфе

function ufaNow(): Date {                                      // «уфимское» время, упакованное в UTC-дату
  const p = new Intl.DateTimeFormat('en-US', { timeZone: TZ, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric' }).formatToParts(new Date());
  const g = (t: string) => +p.find((x) => x.type === t)!.value;
  return new Date(Date.UTC(g('year'), g('month') - 1, g('day'), g('hour'), g('minute')));
}

const isSummer = (d: Date) => {                                // 15 мая – 15 сентября
  const m = d.getUTCMonth(), day = d.getUTCDate();
  return (m > 4 || (m === 4 && day >= 15)) && (m < 8 || (m === 8 && day <= 15));
};
const isLastFriday = (d: Date) => {
  const dim = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 0)).getUTCDate();
  return d.getUTCDay() === 5 && d.getUTCDate() + 7 > dim;
};

function dayInfo(d: Date): Day {
  const wd = d.getUTCDay();                                    // 0 = воскресенье
  if (isSummer(d)) {
    if (wd >= 1 && wd <= 4) return { hours: [10, 18] };        // пн–чт
    if (wd === 5) return { hours: [10, 17] };                  // пт
    return { hours: null, reason: 'выходной' };
  }
  if (isLastFriday(d)) return { hours: null, reason: 'санитарный день' };
  if (wd >= 2 && wd <= 6) return { hours: [10, 18] };          // вт–сб
  return { hours: null, reason: 'выходной' };
}

register('hours', (el) => {
  const render = () => {
    const now = ufaNow(), info = dayInfo(now), h = now.getUTCHours() + now.getUTCMinutes() / 60;
    const open = !!info.hours && h >= info.hours[0] && h < info.hours[1];
    el.dataset.state = open ? 'open' : 'closed';               // CSS: [data-state=closed] .cat { display:none } ...
    el.querySelector('[data-label]')!.textContent = open ? `Открыто до ${info.hours![1]}:00` : 'Сейчас закрыто';
  };
  render(); setInterval(render, 30_000);
});
```

> Расписание зашито в код, поэтому при изменениях на странице «Режим работы» его нужно менять и здесь. Лучше вынести в `data/hours.yml` и подставлять в шаблон как JSON (`<script type="application/json" id="hours-data">`).

В состоянии `closed` — сова с закрытыми глазками (`.asleep .blink { animation: none; transform: scaleY(.1) }`) и «💤».

### 6.9 Появление блоков при скролле и счётчики

```css
.reveal { opacity: .2; transform: translateY(36px) rotate(-1deg) scale(.96); transition: opacity .7s, transform .8s cubic-bezier(.2, 1.2, .4, 1); }
.reveal.in { opacity: 1; transform: none; }
```

Прозрачность не ниже `.2`, чтобы текст оставался читаемым даже если `IntersectionObserver` не сработал.

```ts
register('reveal', (el) => {
  if (reduced) return el.classList.add('in');
  new IntersectionObserver(([e], io) => { if (e.isIntersecting) { el.classList.add('in'); io.disconnect(); } }, { threshold: .12 }).observe(el);
});

register('count', (el) => {                                    // <b data-fx="count" data-to="2246">2246</b>
  if (reduced) return;
  const to = +el.dataset.to!;
  new IntersectionObserver(([e], io) => {
    if (!e.isIntersecting) return; io.disconnect();
    const t0 = performance.now();
    const tick = (t: number) => {
      const p = Math.min(1, (t - t0) / 1500);
      el.textContent = Math.round(to * (1 - (1 - p) ** 3)).toLocaleString('ru-RU');
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }).observe(el);
});
```

### 6.10 Полоска прогресса с лапкой

```ts
const bar = document.querySelector<HTMLElement>('[data-progress]');
addEventListener('scroll', () => {
  const h = document.documentElement;
  bar?.style.setProperty('--p', String(h.scrollTop / (h.scrollHeight - h.clientHeight)));
}, { passive: true });
```

```css
[data-progress] .fill { transform: scaleX(var(--p)); transform-origin: left; }
[data-progress] .paw  { left: calc(var(--p) * 100%); }
```

### 6.11 Что ещё можно добавить (по желанию, этап 2)

- **Закладка-читатель:** «Сегодня ты уже прочитал N страниц» (localStorage) — ёжик растёт, собирая яблочки за посещённые страницы.
- **Сезонные темы:** зима — зверята в шарфиках и снег (`canvas`, 40 частиц), лето — бабочки. Переключение по `seasonOf(date)`, как график работы.
- **Звуки:** тихое «мяу/уху» по клику, выключено по умолчанию, кнопка 🔈 в шапке.
- **View Transitions API:** плавный переход между страницами — `<meta name="view-transition" content="same-origin">`.
- **Scroll-driven animations (CSS):** `animation-timeline: view()` вместо IntersectionObserver в браузерах, которые это поддерживают.

## 7. Страницы

- **Новость:** цветная шапка (цвет и зверёк по тегу), крупный заголовок, дата, текст (max-width 70ch, размер 18–20px), галерея с рамкой-стикером и лёгким поворотом ±1°, «← к новостям» с лапкой.
- **Список новостей:** сетка 3×N, фильтр-чипы по тегам (теги — поле `tags:` во фронт-маттере), пагинация «Показать ещё» вместо 250 ссылок в столбик.
- **Информация о работе:** вкладки/якоря: Услуги · Режим · Пушкинская карта · Постановление · Модельная библиотека · Досуг Шакши.
- **Серьёзные страницы** (антитеррор, СВО, постановление): белая карточка, спокойные цвета, без конфетти.

## 8. Доступность и безопасность для детей

- Контраст ≥ 4.5:1 (проверено по токенам выше). Размер основного текста ≥ 18px, интервал 1.6.
- `:focus-visible` — толстая голубая обводка 4px. Все кнопки/ссылки ≥ 44×44px.
- Декоративные SVG — `aria-hidden="true"`. Зверёк-кнопка имеет `aria-label`. Реплика — `role="status"`.
- Уважаем `prefers-reduced-motion`: ни одного движения, весь контент на месте.
- Эффекты не мигают чаще 3 раз в секунду (эпилепсия).
- Внешние ссылки: `target="_blank" rel="noreferrer"`. Никаких трекеров и рекламных скриптов; шрифты — локально.
- Язык `<html lang="ru">`, заголовки `h1 → h2 → h3` без пропусков, skip-link «К содержимому» (он уже есть на сайте — сохранить).

## 9. Производительность

- Зверята — inline SVG (~2–3 КБ каждый), без растровых картинок. Фото новостей: `loading="lazy"`, `decoding="async"`, WebP, `width/height`.
- JS-модуль `fx.ts` ≈ 4–5 КБ min+gzip, загружается с `defer`.
- Анимируем только `transform` и `opacity` (GPU), `will-change` не ставим постоянно.
- Цель Lighthouse (мобильный): Performance ≥ 90, Accessibility ≥ 95, SEO ≥ 95.

## 10. Внедрение в AFCMS + GitHub Pages

> Шаг 0 — **прочитать** `migration/README.md` и документацию AFCMS 0.2.0: где лежат шаблоны/темы, как подключаются статические файлы и как задаётся `site.base_url`. Конкретные имена каталогов ниже — рабочее предположение, сверить с документацией.

```text
/                      # репозиторий csdbf16
├─ site.yml            # base_url: https://r2force.github.io/csdbf16 (префикс обязателен!)
├─ content/            # материалы — НЕ трогаем
├─ data/               # навигация, расписание (hours.yml)
├─ templates/          # шаблоны страниц: base.html, home.html, news-list.html, article.html
└─ static/
   ├─ css/theme.css    # токены, .sticker, .btn, анимации
   ├─ js/fx.ts → fx.js # сборка esbuild/Vite, подключение с defer
   ├─ fonts/           # woff2
   └─ animals/         # cat.svg, squirrel.svg, fox.svg, hedgehog.svg, bunny.svg, owl.svg
```

- **Пути:** все ссылки на ресурсы — через `{{ base_url }}`, иначе на GitHub Pages (`/csdbf16/`) картинки и стили не загрузятся.
- **Сборка TS:** `npx esbuild static/js/fx.ts --bundle --minify --outfile=static/js/fx.js` — шаг добавить в `migration/tools/check_site.sh` и в CI.
- **Зверята в HTML:** подключаем как макрос/include (`{% include "animals/cat.html" %}`), чтобы inline-SVG не копировать вручную.
- **CI:** без изменений — ветка → Actions → Pages; проверка `check_site.sh` должна падать, если нет `fx.js`.

## 11. Пошаговый чек-лист для агента

1. **Подготовка.** Развернуть `PYTHON=python3.12 bash migration/tools/install_afcms.sh`, запустить `afcms preview`, сделать скриншоты всех страниц «до».
2. **Токены и база.** `theme.css`: переменные, шрифты, `body`, `.sticker`, `.btn`, `.chip`, `.wavy`, анимации, `prefers-reduced-motion`. Приёмка: пустая страница выглядит «бумажной», кнопка нажимается.
3. **Зверята.** Нарисовать/доработать 6 SVG по п. 4.2, собрать «галерею» на служебной странице `/styleguide/`. Приёмка: все шесть узнаваемы на размерах 48px и 300px.
4. **Шаблон `base.html`.** Шапка-таблетка, мобильное меню, футер с зверятами, skip-link. Приёмка: меню работает с клавиатуры.
5. **Главная.** Hero → тропинки → новости → услуги → режим → контакты (порядок как в п. 5).
6. **Модуль `fx.ts`.** По очереди: `reveal`, `tilt`, `eyes`, `pet`, `parallax`, `hours`, `count`, лапки, прогресс. Приёмка по каждому: работает, при `reduced-motion` отключается, нет ошибок в консоли.
7. **Список и страница новости.** Теги, цвета, зверёк по тегу, «Показать ещё».
8. **Внутренние страницы** («Информация о работе» и подстраницы, «Контакты», «Павлов родник», «Коллегам»).
9. **Серьёзные страницы** — спокойный вариант оформления (п. 5, п. 7).
10. **Проверки.** Lighthouse, axe DevTools, проверка на 360px / 768px / 1280px, Safari iOS, Firefox, клавиатурная навигация, 200% масштаб, `check_site.sh`.
11. **Публикация.** PR → Actions → Pages. Проверить, что все ссылки идут с префиксом `/csdbf16/`.

## 12. Критерии готовности

- Все старые URL открываются и ведут на те же материалы.
- На главной за 5 секунд понятно: что это, когда открыто, где находится.
- Мобильная версия (360px) без горизонтального скролла, меню в один тап.
- С выключенным JS и при `prefers-reduced-motion` сайт полностью читаем.
- Зверята выдержаны в одном стиле; на серьёзных страницах — без игровых эффектов.

## 13. Открытые вопросы к заказчику

1. Есть ли референс-картинка со зверями (чтобы довести стиль и состав до неё)?
2. Есть ли логотип ЦСДБ и фирменные цвета? Если да — заменить `sun`/`coral` на них.
3. Можно ли использовать фото детей из новостей? (нужны согласия — иначе только иллюстрации).
4. Нужна ли версия для слабовидящих (крупный шрифт, высокий контраст) — по требованиям для госучреждений.
