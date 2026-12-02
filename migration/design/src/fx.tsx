import { useEffect, useRef, type ReactNode, type RefObject } from "react";

/* Уважаем настройку «уменьшить анимацию» */
export const prefersReduced = () =>
  typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---------- 1. Салют из эмодзи (Web Animations API, без библиотек) ---------- */
export function burst(x: number, y: number, items = ["💛", "⭐", "🐾", "✨", "📖"], n = 12) {
  if (prefersReduced()) return;
  for (let i = 0; i < n; i++) {
    const el = document.createElement("span");
    el.textContent = items[i % items.length];
    Object.assign(el.style, {
      position: "fixed",
      left: `${x}px`,
      top: `${y}px`,
      fontSize: `${14 + Math.random() * 16}px`,
      pointerEvents: "none",
      zIndex: "100",
      willChange: "transform, opacity",
    });
    document.body.appendChild(el);
    const a = Math.random() * Math.PI * 2;
    const d = 50 + Math.random() * 100;
    const dx = Math.cos(a) * d;
    const dy = Math.sin(a) * d;
    el.animate(
      [
        { transform: "translate(-50%,-50%) scale(.3)", opacity: 1 },
        { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy - 40}px)) scale(1) rotate(${Math.random() * 80 - 40}deg)`, opacity: 1, offset: 0.6 },
        { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy + 40}px)) scale(.8)`, opacity: 0 },
      ],
      { duration: 900 + Math.random() * 500, easing: "cubic-bezier(.2,.8,.3,1)" },
    ).onfinish = () => el.remove();
  }
}

/* ---------- 2. Глазки зверят следят за курсором ---------- */
export function useEyeTracking(ref: RefObject<SVGSVGElement | null>) {
  useEffect(() => {
    const svg = ref.current;
    if (!svg || prefersReduced()) return;
    const pupils = Array.from(svg.querySelectorAll<SVGGElement>("[data-pupil]"));
    let raf = 0;
    let px = 0;
    let py = 0;
    const apply = () => {
      raf = 0;
      const r = svg.getBoundingClientRect();
      if (r.bottom < 0 || r.top > window.innerHeight) return; // за экраном — не считаем
      const dx = px - (r.left + r.width / 2);
      const dy = py - (r.top + r.height / 2);
      const dist = Math.hypot(dx, dy) || 1;
      const k = Math.min(1, dist / 220) * 5; // максимум 5 единиц viewBox
      pupils.forEach((p) => (p.style.transform = `translate(${(dx / dist) * k}px, ${(dy / dist) * k}px)`));
    };
    const move = (e: PointerEvent) => {
      px = e.clientX;
      py = e.clientY;
      if (!raf) raf = requestAnimationFrame(apply);
    };
    window.addEventListener("pointermove", move, { passive: true });
    return () => {
      window.removeEventListener("pointermove", move);
      cancelAnimationFrame(raf);
    };
  }, [ref]);
}

/* ---------- 3. 3D-наклон карточки + блик ---------- */
export function useTilt<T extends HTMLElement>(max = 8) {
  const ref = useRef<T>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || prefersReduced() || !window.matchMedia("(hover: hover)").matches) return;
    const move = (e: PointerEvent) => {
      const r = el.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5;
      const y = (e.clientY - r.top) / r.height - 0.5;
      el.style.setProperty("--rx", `${-y * max}deg`);
      el.style.setProperty("--ry", `${x * max}deg`);
      el.style.setProperty("--gx", `${(x + 0.5) * 100}%`);
      el.style.setProperty("--gy", `${(y + 0.5) * 100}%`);
    };
    const leave = () => {
      el.style.setProperty("--rx", "0deg");
      el.style.setProperty("--ry", "0deg");
    };
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerleave", leave);
    return () => {
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerleave", leave);
    };
  }, [max]);
  return ref;
}

/* ---------- 4. Появление блоков при скролле ---------- */
export function Reveal({ children, className = "", delay = 0 }: { children: ReactNode; className?: string; delay?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (prefersReduced() || !("IntersectionObserver" in window)) {
      el.classList.add("in");
      return;
    }
    const io = new IntersectionObserver(
      ([e]) => {
        if (e.isIntersecting) {
          el.classList.add("in");
          io.disconnect();
        }
      },
      { threshold: 0.12 },
    );
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return (
    <div ref={ref} className={`reveal ${className}`} style={{ transitionDelay: `${delay}ms` }}>
      {children}
    </div>
  );
}

/* ---------- 5. Счётчик «0 → N» при появлении ---------- */
export function CountUp({ to, duration = 1500 }: { to: number; duration?: number }) {
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || prefersReduced() || !("IntersectionObserver" in window)) return;
    const io = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return;
      io.disconnect();
      const t0 = performance.now();
      const tick = (t: number) => {
        const p = Math.min(1, (t - t0) / duration);
        const eased = 1 - Math.pow(1 - p, 3);
        el.textContent = Math.round(to * eased).toLocaleString("ru-RU");
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
    io.observe(el);
    return () => io.disconnect();
  }, [to, duration]);
  return <span ref={ref}>{to.toLocaleString("ru-RU")}</span>;
}

/* ---------- 6. Следы лапок за курсором ---------- */
export function PawTrail() {
  useEffect(() => {
    if (prefersReduced() || !window.matchMedia("(pointer: fine)").matches) return;
    let lx = 0;
    let ly = 0;
    let side = 1;
    const move = (e: PointerEvent) => {
      const dx = e.clientX - lx;
      const dy = e.clientY - ly;
      const dist = Math.hypot(dx, dy);
      if (dist < 80) return;
      const ang = (Math.atan2(dy, dx) * 180) / Math.PI + 90;
      // смещаем перпендикулярно движению — левая/правая лапка
      const ox = (-dy / dist) * 9 * side;
      const oy = (dx / dist) * 9 * side;
      side *= -1;
      lx = e.clientX;
      ly = e.clientY;
      const el = document.createElement("span");
      el.textContent = "🐾";
      Object.assign(el.style, {
        position: "fixed",
        left: `${e.clientX + ox}px`,
        top: `${e.clientY + oy}px`,
        fontSize: "18px",
        pointerEvents: "none",
        zIndex: "5",
        transform: `translate(-50%,-50%) rotate(${ang - 45}deg)`,
      });
      document.body.appendChild(el);
      el.animate([{ opacity: 0.6 }, { opacity: 0 }], { duration: 1500, easing: "ease-out" }).onfinish = () => el.remove();
    };
    window.addEventListener("pointermove", move, { passive: true });
    return () => window.removeEventListener("pointermove", move);
  }, []);
  return null;
}

/* ---------- 7. «Магнитная» кнопка ---------- */
export function useMagnetic<T extends HTMLElement>(strength = 0.3) {
  const ref = useRef<T>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || prefersReduced() || !window.matchMedia("(hover: hover)").matches) return;
    const move = (e: PointerEvent) => {
      const r = el.getBoundingClientRect();
      const x = e.clientX - (r.left + r.width / 2);
      const y = e.clientY - (r.top + r.height / 2);
      el.style.translate = `${x * strength}px ${y * strength}px`;
    };
    const leave = () => (el.style.translate = "0 0");
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerleave", leave);
    el.style.transition = "translate .2s ease-out";
    return () => {
      el.removeEventListener("pointermove", move);
      el.removeEventListener("pointerleave", leave);
    };
  }, [strength]);
  return ref;
}
