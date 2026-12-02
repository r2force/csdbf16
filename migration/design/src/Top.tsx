import { useEffect, useRef, useState, type CSSProperties } from "react";
import { Cat, Pet } from "./animals";
import { NAV } from "./data";
import { status } from "./hours";
import { useMagnetic } from "./fx";
import { useNow } from "./useNow";

/* ---------------- Шапка + полоска прогресса с лапкой ---------------- */
export function Header() {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const bar = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onScroll = () => {
      const h = document.documentElement;
      const p = h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight);
      if (bar.current) bar.current.style.setProperty("--p", String(p));
      setScrolled(h.scrollTop > 20);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header className="fixed inset-x-0 top-0 z-50 px-3 pt-3">
      <div
        className={`sticker mx-auto flex max-w-6xl items-center justify-between gap-3 !rounded-full px-3 py-2 transition-all md:px-5 ${
          scrolled ? "bg-white/90 backdrop-blur" : "bg-paper"
        }`}
      >
        <a href="#top" className="flex items-center gap-2 no-underline text-ink">
          <span className="block h-11 w-11 rounded-full border-[3px] border-ink bg-sun p-0.5 overflow-hidden">
            <Cat className="block h-full w-full scale-110" />
          </span>
          <span className="leading-tight">
            <span className="font-display block text-sm font-bold md:text-base">Библиотека №16</span>
            <span className="font-hand block text-base text-coral -mt-0.5">ЦСДБ · Шакша</span>
          </span>
        </a>

        <nav className="hidden items-center gap-1 lg:flex" aria-label="Основное меню">
          {NAV.map((n) => (
            <a
              key={n.label}
              href={n.href}
              {...(n.external ? { target: "_blank", rel: "noreferrer" } : {})}
              className="font-display rounded-full px-3 py-2 text-sm font-bold text-ink no-underline transition hover:bg-sun hover:-rotate-2"
            >
              {n.label}
            </a>
          ))}
          <a href="#/plan" className="font-display ml-1 rounded-full border-[2.5px] border-ink bg-mint px-3 py-1.5 text-xs font-bold text-ink no-underline hover:-rotate-3">
            📐 План дизайна
          </a>
        </nav>

        <button
          className="btn !px-4 !py-2 bg-sun lg:!hidden"
          aria-expanded={open}
          aria-label="Меню"
          onClick={() => setOpen((v) => !v)}
        >
          {open ? "✕" : "☰"} <span className="text-sm">Меню</span>
        </button>
      </div>

      {open && (
        <nav className="sticker mx-auto mt-3 grid max-w-6xl gap-1 p-3 lg:hidden" aria-label="Мобильное меню">
          {NAV.map((n) => (
            <a
              key={n.label}
              href={n.href}
              onClick={() => setOpen(false)}
              {...(n.external ? { target: "_blank", rel: "noreferrer" } : {})}
              className="font-display rounded-2xl px-4 py-3 font-bold text-ink no-underline hover:bg-sun"
            >
              {n.label}
            </a>
          ))}
          <a href="#/plan" className="font-display rounded-2xl bg-mint px-4 py-3 font-bold text-ink no-underline">📐 План дизайна</a>
        </nav>
      )}

      {/* прогресс чтения страницы */}
      <div ref={bar} className="pointer-events-none absolute inset-x-6 top-[74px] hidden h-2 md:block" style={{ "--p": 0 } as CSSProperties}>
        <div className="h-full origin-left rounded-full bg-coral/80" style={{ transform: "scaleX(var(--p))" }} />
        <span className="absolute -top-2 text-lg" style={{ left: "calc(var(--p) * 100%)", transform: "translateX(-50%) rotate(90deg)" }}>🐾</span>
      </div>
    </header>
  );
}

/* ---------------- Живой статус «открыто / закрыто» ---------------- */
export function LiveStatus({ className = "" }: { className?: string }) {
  const s = status(useNow());
  return (
    <span className={`font-display inline-flex items-center gap-2 rounded-full border-[3px] border-ink bg-white px-4 py-2 text-sm font-bold ${className}`}>
      <span className={`h-3 w-3 rounded-full ${s.open ? "bg-mint animate-pulse" : "bg-coral"}`} />
      {s.open ? `Открыто до ${s.until}:00` : `Закрыто · откроемся ${s.when} в ${s.at}:00`}
    </span>
  );
}

const px = (d: number): CSSProperties => ({
  transform: `translate(calc(var(--mx, 0) * ${d}px), calc(var(--my, 0) * ${d}px))`,
  transition: "transform .25s ease-out",
});

const BOOKS = [
  ["#FF7A59", 74], ["#FFC93C", 92], ["#5ED6B0", 66], ["#6EC1FF", 86], ["#B79CFF", 72], ["#FF9FB8", 96],
  ["#FFC93C", 70], ["#5ED6B0", 88], ["#FF7A59", 78], ["#6EC1FF", 64], ["#B79CFF", 90], ["#FF9FB8", 74],
] as const;

/* ---------------- Hero ---------------- */
export function Hero() {
  const ref = useRef<HTMLElement>(null);
  const cta = useMagnetic<HTMLAnchorElement>(0.25);

  const onMove = (e: React.PointerEvent) => {
    const r = ref.current!.getBoundingClientRect();
    ref.current!.style.setProperty("--mx", String((e.clientX - r.left) / r.width - 0.5));
    ref.current!.style.setProperty("--my", String((e.clientY - r.top) / r.height - 0.5));
  };

  return (
    <section id="top" ref={ref} onPointerMove={onMove} className="relative overflow-hidden pt-28 pb-8 md:pt-36">
      {/* фоновые пятна и облака */}
      <div className="pointer-events-none absolute -left-24 top-24 h-80 w-80 rounded-full bg-sun/50 blur-2xl" />
      <div className="pointer-events-none absolute -right-20 top-40 h-96 w-96 rounded-full bg-sky/40 blur-2xl" />
      <div className="pointer-events-none absolute left-1/3 bottom-0 h-64 w-64 rounded-full bg-bubble/40 blur-2xl" />
      <div className="pointer-events-none absolute left-[8%] top-40 hidden text-6xl md:block" style={px(-30)}><div className="float-slow">☁️</div></div>
      <div className="pointer-events-none absolute right-[6%] top-28 hidden text-5xl md:block" style={px(40)}><div className="float">☁️</div></div>
      <div className="pointer-events-none absolute left-[46%] top-32 hidden text-3xl md:block" style={px(-50)}><div className="wiggle">⭐</div></div>
      <div className="pointer-events-none absolute right-[44%] bottom-16 hidden text-4xl md:block spin-slow">🌼</div>

      <div className="relative mx-auto grid max-w-6xl items-center gap-8 px-5 md:grid-cols-[1.05fr_1fr]">
        <div>
          <span className="font-display inline-block -rotate-2 rounded-full border-[3px] border-ink bg-mint px-4 py-1.5 text-xs font-bold md:text-sm">
            📍 Детская библиотека · филиал №16 · Шакша, Уфа
          </span>
          <h1 className="font-display mt-5 text-4xl font-bold leading-[1.1] md:text-6xl">
            Читай, играй,
            <br />
            <span className="wavy">открывай</span> мир{" "}
            <span className="inline-block wiggle">📖</span>
          </h1>
          <p className="mt-5 max-w-lg text-lg font-semibold leading-relaxed text-ink/80">
            У нас живут сказки, а ещё — друзья, мастер-классы и встречи с писателями. Все услуги библиотеки{" "}
            <b className="rounded-md bg-sun px-1.5">бесплатные</b>. Загляни на Олимпийскую, 3а!
          </p>
          <div className="mt-7 flex flex-wrap items-center gap-4">
            <a ref={cta} href="#news" className="btn bg-coral text-white">🎈 Что у нас нового</a>
            <a href="#hours" className="btn bg-white">🕙 Когда мы открыты</a>
          </div>
          <LiveStatus className="mt-6 rotate-1" />
          <p className="font-hand mt-4 text-2xl text-coral">↙ погладь зверят — они любят, когда их трогают!</p>
        </div>

        {/* Сцена: полка с книжками и зверятами */}
        <div className="relative mx-auto aspect-[1/0.98] w-full max-w-[540px]">
          <div className="absolute inset-x-[6%] top-[4%] bottom-[6%] rounded-[50%_50%_44%_44%/60%_60%_40%_40%] border-[3px] border-ink bg-sun/80" />
          <div className="absolute inset-x-0 bottom-0 flex h-[24%] items-end gap-[1.2%] px-[3%]">
            {BOOKS.map(([c, h], i) => (
              <div
                key={i}
                className="flex-1 rounded-t-lg border-[3px] border-b-0 border-ink"
                style={{ background: c, height: `${h}%`, transform: i % 5 === 3 ? "rotate(-5deg)" : undefined }}
              >
                <div className="mx-auto mt-2 h-1 w-3/5 rounded bg-white/70" />
                <div className="mx-auto mt-1 h-1 w-2/5 rounded bg-white/50" />
              </div>
            ))}
          </div>
          <div className="absolute inset-x-0 bottom-0 h-[5%] rounded-xl border-[3px] border-ink bg-[#C98A4B]" />

          <div className="absolute left-[2%] bottom-[19%] w-[28%] focus-within:!z-30" style={px(18)}>
            <div className="float-slow"><Pet name="owl" /></div>
          </div>
          <div className="absolute right-[0%] bottom-[19%] w-[31%] focus-within:!z-30" style={px(22)}>
            <div className="float"><Pet name="squirrel" /></div>
          </div>
          <div className="absolute left-[27%] bottom-[16%] z-10 w-[46%] focus-within:!z-30" style={px(34)}>
            <div className="float"><Pet name="cat" /></div>
          </div>
          <div className="absolute left-[5%] bottom-[2%] z-20 w-[25%] focus-within:!z-30" style={px(46)}>
            <Pet name="hedgehog" />
          </div>
          <div className="absolute right-[6%] bottom-[2%] z-20 w-[25%] focus-within:!z-30" style={px(50)}>
            <Pet name="bunny" />
          </div>
        </div>
      </div>

      {/* бегущая строка */}
      <div className="relative mt-10 -mx-6 -rotate-1 overflow-hidden border-y-[3px] border-ink bg-coral py-3 text-white">
        <div className="marquee-track font-display flex gap-8 whitespace-nowrap text-xl font-bold">
          {Array.from({ length: 2 }).map((_, k) => (
            <div key={k} className="flex gap-8" aria-hidden={k === 1}>
              {["читай", "играй", "рисуй", "дружи", "узнавай", "мечтай", "читай", "играй", "рисуй", "дружи", "узнавай", "мечтай"].map((w, i) => (
                <span key={i}>
                  {w} <span className="text-sun">✦</span>
                </span>
              ))}
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
