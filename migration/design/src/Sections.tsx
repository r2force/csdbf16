import { useState, type ReactNode } from "react";
import { Cat, Pet, ANIMALS } from "./animals";
import { ADDRESS, AGES, BASE, EMAIL, NEWS, PATHS, PHONE, SERVICES, TAGS, type NewsTag, type Path, type NewsItem } from "./data";
import { burst, CountUp, Reveal, useTilt } from "./fx";
import { dayInfo, seasonOf, status, weekOf, WD_SHORT } from "./hours";
import { LiveStatus } from "./Top";
import { useNow } from "./useNow";

function Title({ kicker, children }: { kicker: string; children: ReactNode }) {
  return (
    <div className="mb-10 text-center">
      <span className="font-hand text-3xl text-coral">{kicker}</span>
      <h2 className="font-display mt-1 text-3xl font-bold md:text-5xl">{children}</h2>
    </div>
  );
}

/* ---------------- Тропинки (быстрые ссылки) ---------------- */
function PathCard({ p }: { p: Path }) {
  const ref = useTilt<HTMLAnchorElement>(9);
  const A = ANIMALS[p.animal];
  return (
    <a
      ref={ref}
      href={p.href}
      target="_blank"
      rel="noreferrer"
      className={`tilt sticker group relative block overflow-hidden p-6 text-ink no-underline ${p.color}`}
      onClick={(e) => burst(e.clientX, e.clientY, ["⭐", "✨"], 6)}
    >
      <div className="relative z-10 max-w-[58%]">
        <h3 className="font-display text-xl font-bold leading-tight">{p.title}</h3>
        <p className="mt-2 font-semibold text-ink/75">{p.text}</p>
        <span className="font-display mt-4 inline-block rounded-full border-[2.5px] border-ink bg-white px-3 py-1 text-sm font-bold transition group-hover:translate-x-1">
          Открыть →
        </span>
      </div>
      <A className="absolute -bottom-3 -right-2 w-[46%] transition-transform duration-300 group-hover:-translate-y-3 group-hover:rotate-6" />
    </a>
  );
}

export function Paths() {
  return (
    <section className="mx-auto max-w-6xl px-5 py-16">
      <Title kicker="куда пойдём?">Выбери свою тропинку</Title>
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {PATHS.map((p, i) => (
          <Reveal key={p.title} delay={i * 70}>
            <PathCard p={p} />
          </Reveal>
        ))}
      </div>
    </section>
  );
}

/* ---------------- Новости ---------------- */
function NewsCard({ n, i }: { n: NewsItem; i: number }) {
  const ref = useTilt<HTMLAnchorElement>(6);
  const A = ANIMALS[n.animal];
  return (
    <a
      ref={ref}
      href={`${BASE}/articles/news/${n.id}/`}
      target="_blank"
      rel="noreferrer"
      className={`tilt sticker group relative flex min-h-44 flex-col justify-between overflow-hidden p-5 text-ink no-underline ${n.color}`}
      style={{ rotate: `${i % 2 ? 0.8 : -0.8}deg` }}
    >
      <span className="font-display w-fit rounded-full border-2 border-ink bg-white px-2.5 py-0.5 text-xs font-bold">
        {TAGS.find((t) => t.id === n.tag)?.label}
      </span>
      <h3 className="font-display relative z-10 mt-4 max-w-[75%] text-lg font-bold leading-snug">{n.title}</h3>
      <A className="absolute -bottom-2 -right-3 w-24 transition-transform duration-300 group-hover:-rotate-6 group-hover:scale-110" />
    </a>
  );
}

export function News() {
  const [tag, setTag] = useState<NewsTag | "all">("all");
  const list = NEWS.filter((n) => tag === "all" || n.tag === tag);
  return (
    <section id="news" className="relative bg-white/60 py-16">
      <div className="mx-auto max-w-6xl px-5">
        <Title kicker="свежие новости">Что у нас случилось</Title>
        <div className="mb-8 flex flex-wrap justify-center gap-2" role="group" aria-label="Фильтр новостей">
          {TAGS.map((t) => (
            <button key={t.id} className="chip" aria-pressed={tag === t.id} onClick={() => setTag(t.id)}>
              {t.label}
            </button>
          ))}
        </div>
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {list.map((n, i) => (
            <NewsCard key={n.id} n={n} i={i} />
          ))}
        </div>
        <div className="mt-10 text-center">
          <a href={`${BASE}/news/`} target="_blank" rel="noreferrer" className="btn bg-sun">📰 Весь архив новостей</a>
        </div>
      </div>
    </section>
  );
}

/* ---------------- Услуги ---------------- */
export function Services() {
  return (
    <section id="work" className="mx-auto max-w-6xl px-5 py-16">
      <Title kicker="информация о работе">Что мы умеем</Title>
      <div className="grid items-start gap-8 lg:grid-cols-[360px_1fr]">
        <Reveal>
          <div className="sticker relative bg-sun p-8 text-center">
            <div className="font-display text-5xl font-bold leading-none">Всё</div>
            <div className="font-display wavy mt-2 text-5xl font-bold">бесплатно!</div>
            <p className="mt-6 font-semibold">
              Доступ к содержанию более
              <span className="font-display my-1 block text-5xl font-bold text-coral">
                <CountUp to={2246} />
              </span>
              периодических изданий — проект МАРС
            </p>
            <div className="absolute -right-5 -top-6 grid h-20 w-20 place-items-center rounded-full border-[3px] border-ink bg-mint text-3xl spin-slow">✺</div>
            <div className="mt-6 flex justify-center">
              <Pet name="squirrel" className="w-36" />
            </div>
          </div>
        </Reveal>

        <div>
          <div className="grid gap-4 sm:grid-cols-2">
            {SERVICES.map((s, i) => (
              <Reveal key={s.text} delay={(i % 2) * 80}>
                <div className="sticker flex items-center gap-4 !rounded-3xl p-4 transition hover:-translate-y-1 hover:rotate-1">
                  <span className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl border-[3px] border-ink bg-cream text-2xl">{s.icon}</span>
                  <span className="font-semibold leading-snug">{s.text}</span>
                </div>
              </Reveal>
            ))}
          </div>

          <Reveal className="mt-8">
            <div className="sticker bg-white p-5">
              <h3 className="font-display text-lg font-bold">Книжки для каждого возраста</h3>
              <p className="mt-1 text-sm font-semibold text-ink/70">Все книги и материалы промаркированы по закону № 436-ФЗ:</p>
              <div className="mt-4 flex flex-wrap gap-3">
                {AGES.map((a, i) => (
                  <span
                    key={a.label}
                    className={`font-display grid h-14 w-14 place-items-center rounded-full border-[3px] border-ink text-lg font-bold ${a.color}`}
                    style={{ rotate: `${(i - 2) * 5}deg` }}
                  >
                    {a.label}
                  </span>
                ))}
              </div>
            </div>
          </Reveal>
        </div>
      </div>
    </section>
  );
}

/* ---------------- Режим работы (живой) ---------------- */
export function Hours() {
  const now = useNow();
  const s = status(now);
  const todayKey = now.toISOString().slice(0, 10);
  const week = weekOf(now);
  const [season, setSeason] = useState(seasonOf(now));

  return (
    <section id="hours" className="relative bg-sky/30 py-16">
      <div className="mx-auto max-w-6xl px-5">
        <Title kicker="режим работы">Когда к нам приходить</Title>

        <div className="grid items-center gap-8 lg:grid-cols-[320px_1fr]">
          <Reveal>
            <div className="sticker relative bg-white p-6 text-center">
              <Pet name={s.open ? "cat" : "owl"} asleep={!s.open} className="mx-auto w-40" silent />
              {!s.open && (
                <>
                  <span className="absolute right-12 top-6 text-2xl" style={{ animation: "zzz 2.5s infinite" }}>💤</span>
                  <span className="absolute right-8 top-10 text-xl" style={{ animation: "zzz 2.5s 1s infinite" }}>💤</span>
                </>
              )}
              <p className="font-display mt-4 text-2xl font-bold">{s.open ? "Мы открыты!" : "Мы отдыхаем…"}</p>
              <LiveStatus className="mt-3" />
              <p className="font-hand mt-3 text-xl text-coral">время — уфимское (UTC+5)</p>
            </div>
          </Reveal>

          <div>
            <Reveal>
              <div className="grid grid-cols-7 gap-2 md:gap-3">
                {week.map((d) => {
                  const info = dayInfo(d);
                  const today = d.toISOString().slice(0, 10) === todayKey;
                  return (
                    <div
                      key={d.getTime()}
                      className={`sticker !rounded-2xl p-1.5 text-center md:p-3 ${info.hours ? "bg-mint/50" : "bg-white"} ${today ? "-translate-y-2 !bg-sun ring-4 ring-coral/50" : ""}`}
                      style={{ boxShadow: today ? "0 8px 0 0 #4a2f27" : "0 4px 0 0 #4a2f27" }}
                    >
                      <div className="font-display text-xs font-bold md:text-sm">{WD_SHORT[d.getUTCDay()]}</div>
                      <div className="font-display text-xl font-bold md:text-3xl">{d.getUTCDate()}</div>
                      <div className="mt-1 text-[10px] font-bold leading-tight md:text-xs">
                        {info.hours ? `${info.hours[0]}–${info.hours[1]}` : info.reason === "санитарный день" ? "🧽 санитар." : "😴 вых."}
                      </div>
                    </div>
                  );
                })}
              </div>
            </Reveal>

            <Reveal className="mt-8">
              <div className="sticker bg-white p-6">
                <div className="mb-4 flex gap-2" role="group" aria-label="Сезон">
                  <button className="chip" aria-pressed={season === "summer"} onClick={() => setSeason("summer")}>☀️ Летний график</button>
                  <button className="chip" aria-pressed={season === "winter"} onClick={() => setSeason("winter")}>❄️ Зимний график</button>
                </div>
                {season === "summer" ? (
                  <ul className="space-y-2 font-semibold">
                    <li><b>с 15 мая по 15 сентября</b></li>
                    <li>Понедельник – четверг: <b>10:00–18:00</b></li>
                    <li>Пятница: <b>10:00–17:00</b></li>
                    <li>Выходные: суббота, воскресенье</li>
                  </ul>
                ) : (
                  <ul className="space-y-2 font-semibold">
                    <li><b>с 16 сентября по 14 мая</b></li>
                    <li>Вторник – суббота: <b>10:00–18:00</b></li>
                    <li>Выходные: воскресенье, понедельник</li>
                    <li>🧽 Последняя пятница месяца — санитарный день</li>
                  </ul>
                )}
              </div>
            </Reveal>
          </div>
        </div>
      </div>
    </section>
  );
}

/* ---------------- Контакты ---------------- */
function Copy({ text, label, color }: { text: string; label: string; color: string }) {
  const [ok, setOk] = useState(false);
  return (
    <button
      className={`btn !py-2 text-sm ${color}`}
      onClick={(e) => {
        navigator.clipboard?.writeText(text).catch(() => {});
        burst(e.clientX, e.clientY, ["✅", "✨", "💛"], 8);
        setOk(true);
        window.setTimeout(() => setOk(false), 1800);
      }}
    >
      {ok ? "Скопировано!" : label}
    </button>
  );
}

function MiniMap() {
  return (
    <div className="sticker relative aspect-[4/3] overflow-hidden bg-[#DFF3D3]">
      <svg viewBox="0 0 400 300" className="absolute inset-0 h-full w-full" aria-hidden="true">
        <rect width="400" height="300" fill="#E6F5D8" />
        <path d="M-10 210 C80 170 140 250 230 200 S380 150 420 190 L420 310 L-10 310 Z" fill="#BFE6F7" />
        <ellipse cx="320" cy="70" rx="64" ry="42" fill="#C7EBB0" />
        <ellipse cx="70" cy="60" rx="44" ry="32" fill="#C7EBB0" />
        {[[310, 60], [330, 78], [296, 78], [70, 56], [86, 70]].map(([x, y], i) => (
          <g key={i}><circle cx={x} cy={y} r="11" fill="#7FCB8E" stroke="#4a2f27" strokeWidth="2.5" /></g>
        ))}
        <path d="M-10 130 L410 110" stroke="#fff" strokeWidth="26" />
        <path d="M-10 130 L410 110" stroke="#FFD98A" strokeWidth="4" strokeDasharray="14 12" />
        <path d="M160 -10 L190 310" stroke="#fff" strokeWidth="22" />
        <path d="M290 -10 L270 310" stroke="#fff" strokeWidth="16" />
        <rect x="205" y="80" width="62" height="40" rx="8" fill="#FF9FB8" stroke="#4a2f27" strokeWidth="3" />
        <rect x="60" y="140" width="70" height="44" rx="8" fill="#FFC93C" stroke="#4a2f27" strokeWidth="3" />
        <rect x="300" y="135" width="64" height="40" rx="8" fill="#B79CFF" stroke="#4a2f27" strokeWidth="3" />
      </svg>
      <div className="absolute left-[53%] top-[22%] -translate-x-1/2">
        <div className="pin-bounce relative">
          <div className="grid h-16 w-16 -rotate-6 place-items-center rounded-full border-[3px] border-ink bg-coral">
            <Cat className="h-12 w-12" />
          </div>
          <div className="absolute left-1/2 top-full -mt-2 h-4 w-4 -translate-x-1/2 rotate-45 border-b-[3px] border-r-[3px] border-ink bg-coral" />
        </div>
        <div className="font-display mt-3 whitespace-nowrap rounded-full border-[3px] border-ink bg-white px-3 py-1 text-xs font-bold">Олимпийская, 3а</div>
      </div>
    </div>
  );
}

export function Contacts() {
  return (
    <section id="contacts" className="mx-auto max-w-6xl px-5 py-16">
      <Title kicker="мы ждём тебя">Как нас найти</Title>
      <div className="grid items-stretch gap-8 lg:grid-cols-2">
        <Reveal>
          <div className="sticker h-full bg-white p-7">
            <dl className="space-y-5">
              <div className="flex gap-4">
                <dt className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl border-[3px] border-ink bg-sun text-2xl">📍</dt>
                <dd>
                  <b className="font-display">Адрес</b>
                  <br />
                  {ADDRESS}, 450077, Башкортостан
                </dd>
              </div>
              <div className="flex gap-4">
                <dt className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl border-[3px] border-ink bg-mint text-2xl">📞</dt>
                <dd>
                  <b className="font-display">Телефон</b>
                  <br />
                  <a className="text-lg font-bold text-ink" href="tel:+73472672044">{PHONE}</a>
                </dd>
              </div>
              <div className="flex gap-4">
                <dt className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl border-[3px] border-ink bg-bubble text-2xl">✉️</dt>
                <dd>
                  <b className="font-display">E-mail</b>
                  <br />
                  <a className="font-bold text-ink" href={`mailto:${EMAIL}`}>{EMAIL}</a>
                </dd>
              </div>
            </dl>
            <div className="mt-7 flex flex-wrap gap-3">
              <a className="btn bg-coral !py-2 text-sm text-white" href="https://yandex.ru/maps/?text=%D0%A3%D1%84%D0%B0%2C%20%D0%9E%D0%BB%D0%B8%D0%BC%D0%BF%D0%B8%D0%B9%D1%81%D0%BA%D0%B0%D1%8F%203%D0%B0" target="_blank" rel="noreferrer">🗺️ Построить маршрут</a>
              <Copy text={ADDRESS} label="📋 Скопировать адрес" color="bg-sun" />
              <Copy text={PHONE} label="📋 Скопировать телефон" color="bg-white" />
            </div>
          </div>
        </Reveal>
        <Reveal delay={120}>
          <MiniMap />
        </Reveal>
      </div>
    </section>
  );
}

/* ---------------- Футер: зверята выглядывают из травы ---------------- */
export function Footer() {
  const links = [
    ["Противодействие терроризму и экстремизму", "https://csdb.ufanet.ru/content/category/42/99/399/"],
    ["СВО: библиотека информирует", "http://csdb.ufanet.ru/content/view/11069/394/"],
    ["Постановление", `${BASE}/work/decree/`],
    ["Коллегам", `${BASE}/for-colleagues/`],
  ];
  return (
    <footer className="relative mt-10 overflow-hidden text-ink">
      <div className="relative z-0 flex h-28 items-end justify-around px-6">
        {(["fox", "hedgehog", "bunny", "owl", "squirrel"] as const).map((a) => (
          <div key={a} className="w-[16%] max-w-24 translate-y-[34%] transition-transform duration-300 hover:translate-y-[4%]">
            <Pet name={a} silent />
          </div>
        ))}
      </div>
      <div className="relative z-10 border-t-[3px] border-ink bg-[#7FCB8E]">
        <svg viewBox="0 0 1440 30" preserveAspectRatio="none" className="absolute inset-x-0 -top-[27px] h-7 w-full" aria-hidden="true">
          <path d="M0 30 L0 14 Q 15 -4 30 14 T 60 14 T 90 14 T 120 14 T 150 14 T 180 14 T 210 14 T 240 14 T 270 14 T 300 14 T 330 14 T 360 14 T 390 14 T 420 14 T 450 14 T 480 14 T 510 14 T 540 14 T 570 14 T 600 14 T 630 14 T 660 14 T 690 14 T 720 14 T 750 14 T 780 14 T 810 14 T 840 14 T 870 14 T 900 14 T 930 14 T 960 14 T 990 14 T 1020 14 T 1050 14 T 1080 14 T 1110 14 T 1140 14 T 1170 14 T 1200 14 T 1230 14 T 1260 14 T 1290 14 T 1320 14 T 1350 14 T 1380 14 T 1410 14 T 1440 14 L1440 30 Z" fill="#7FCB8E" />
        </svg>
        <div className="mx-auto max-w-6xl px-5 pb-10 pt-8">
          <div className="flex flex-col items-center justify-between gap-6 md:flex-row">
            <div className="text-center md:text-left">
              <p className="font-display text-xl font-bold">ЦСДБ · филиал №16</p>
              <p className="font-semibold">{ADDRESS} · {PHONE}</p>
            </div>
            <ul className="flex flex-wrap justify-center gap-x-5 gap-y-2 text-sm font-bold">
              {links.map(([t, h]) => (
                <li key={t}>
                  <a href={h} target="_blank" rel="noreferrer" className="text-ink underline decoration-wavy underline-offset-4">{t}</a>
                </li>
              ))}
            </ul>
          </div>
          <p className="font-hand mt-6 text-center text-xl">Нарисовано с любовью к книгам и зверятам 🐾 · демонстрация нового дизайна</p>
        </div>
      </div>
    </footer>
  );
}
