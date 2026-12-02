import { useRef, useState, type CSSProperties, type ReactNode } from "react";
import { burst, useEyeTracking } from "./fx";

const INK = "#4A2F27";
const PINK = "#FF9FB8";
const CREAM = "#FFF1DC";
const SW = 4;

type AP = { className?: string; asleep?: boolean };

/* Общая обёртка: viewBox, слежение глаз за курсором */
function Svg({ children, className = "", asleep }: AP & { children: ReactNode }) {
  const ref = useRef<SVGSVGElement>(null);
  useEyeTracking(ref);
  return (
    <svg ref={ref} viewBox="0 0 200 200" overflow="visible" className={`${className} ${asleep ? "asleep" : ""}`} aria-hidden="true">
      <g strokeLinejoin="round" strokeLinecap="round">
        {children}
      </g>
    </svg>
  );
}

const st = { stroke: INK, strokeWidth: SW } as const;

const Eye = ({ cx, cy, r = 7 }: { cx: number; cy: number; r?: number }) => (
  <g data-pupil style={{ transition: "transform .12s ease-out" }}>
    <ellipse className="blink" cx={cx} cy={cy} rx={r} ry={r * 1.2} fill={INK} stroke="none" />
    <circle cx={cx + r * 0.3} cy={cy - r * 0.45} r={r * 0.36} fill="#fff" stroke="none" />
  </g>
);

const Cheek = ({ cx, cy }: { cx: number; cy: number }) => (
  <ellipse cx={cx} cy={cy} rx="11" ry="7" fill={PINK} opacity=".65" stroke="none" />
);

/* ---------------- Котик ---------------- */
export function Cat(p: AP) {
  const C = "#FFB05C";
  const D = "#E8873A";
  return (
    <Svg {...p}>
      <g className="wag">
        <path d="M146 186 C198 192 204 140 180 116" fill="none" stroke={INK} strokeWidth="19" />
        <path d="M146 186 C198 192 204 140 180 116" fill="none" stroke={C} strokeWidth="11" />
      </g>
      <ellipse cx="100" cy="182" rx="50" ry="28" fill={C} {...st} />
      <ellipse cx="100" cy="190" rx="26" ry="16" fill={CREAM} stroke="none" />
      <path d="M36 74 L44 20 L90 54 Z" fill={C} {...st} />
      <path d="M46 58 L49 37 L70 51 Z" fill={PINK} stroke="none" />
      <path d="M164 74 L156 20 L110 54 Z" fill={C} {...st} />
      <path d="M154 58 L151 37 L130 51 Z" fill={PINK} stroke="none" />
      <ellipse cx="100" cy="112" rx="70" ry="58" fill={C} {...st} />
      <path d="M100 56 v15 M85 58 l3 12 M115 58 l-3 12" stroke={D} strokeWidth="5" fill="none" />
      <ellipse cx="100" cy="134" rx="26" ry="17" fill={CREAM} stroke="none" />
      <Eye cx={70} cy={108} r={8} />
      <Eye cx={130} cy={108} r={8} />
      <Cheek cx={48} cy={128} />
      <Cheek cx={152} cy={128} />
      <path d="M94 124 h12 l-6 7 z" fill={PINK} {...st} strokeWidth="3" />
      <path d="M100 131 v5 M100 136 q-7 8 -15 2 M100 136 q7 8 15 2" fill="none" {...st} strokeWidth="3" />
      <path d="M52 118 l-28 -6 M52 126 l-30 4 M148 118 l28 -6 M148 126 l30 4" stroke={INK} strokeWidth="2.5" fill="none" />
    </Svg>
  );
}

/* ---------------- Белочка ---------------- */
export function Squirrel(p: AP) {
  const B = "#D98B4F";
  const L = "#F2B67C";
  return (
    <Svg {...p}>
      <g className="wag" style={{ transformOrigin: "0% 100%" }}>
        <path d="M130 176 C214 190 226 90 168 44 C156 34 142 44 150 56 C176 92 142 118 120 140 Z" fill={B} {...st} />
        <path d="M168 70 C176 96 154 114 140 128 M184 100 C182 130 160 150 146 156" stroke={L} strokeWidth="6" fill="none" />
      </g>
      <ellipse cx="96" cy="182" rx="44" ry="27" fill={B} {...st} />
      <ellipse cx="96" cy="188" rx="24" ry="15" fill={CREAM} stroke="none" />
      <circle cx="52" cy="54" r="18" fill={B} {...st} />
      <path d="M42 40 L38 18 L56 34 Z" fill={INK} stroke={INK} strokeWidth="3" />
      <circle cx="52" cy="56" r="8" fill={PINK} stroke="none" />
      <circle cx="140" cy="54" r="18" fill={B} {...st} />
      <path d="M130 40 L126 18 L144 34 Z" fill={INK} stroke={INK} strokeWidth="3" />
      <circle cx="140" cy="56" r="8" fill={PINK} stroke="none" />
      <ellipse cx="96" cy="108" rx="62" ry="54" fill={B} {...st} />
      <ellipse cx="96" cy="130" rx="37" ry="26" fill={CREAM} stroke="none" />
      <Eye cx={68} cy={104} r={8} />
      <Eye cx={124} cy={104} r={8} />
      <Cheek cx={44} cy={126} />
      <Cheek cx={148} cy={126} />
      <ellipse cx="96" cy="118" rx="7" ry="5" fill={INK} stroke="none" />
      <path d="M96 123 v7 M86 130 q10 8 20 0" fill="none" {...st} strokeWidth="3" />
      <rect x="90" y="132" width="7" height="11" rx="2.5" fill="#fff" {...st} strokeWidth="2.5" />
      <rect x="97" y="132" width="7" height="11" rx="2.5" fill="#fff" {...st} strokeWidth="2.5" />
      {/* жёлудь */}
      <ellipse cx="96" cy="178" rx="13" ry="15" fill="#C98A4B" {...st} strokeWidth="3" />
      <path d="M81 172 Q96 156 111 172 Z" fill="#8A5A34" {...st} strokeWidth="3" />
    </Svg>
  );
}

/* ---------------- Лисёнок ---------------- */
export function Fox(p: AP) {
  const O = "#FF8A3D";
  return (
    <Svg {...p}>
      <g className="wag" style={{ transformOrigin: "0% 100%" }}>
        <path d="M140 184 C206 190 214 128 176 106 C170 140 150 150 128 160 Z" fill={O} {...st} />
        <path d="M176 106 C190 130 196 160 178 176 C206 160 200 124 176 106 Z" fill="#fff" stroke="none" />
      </g>
      <ellipse cx="100" cy="184" rx="44" ry="26" fill={O} {...st} />
      <ellipse cx="100" cy="190" rx="24" ry="14" fill={CREAM} stroke="none" />
      <path d="M34 82 L40 16 L92 54 Z" fill={O} {...st} />
      <path d="M44 62 L45 33 L70 50 Z" fill={INK} stroke="none" />
      <path d="M166 82 L160 16 L108 54 Z" fill={O} {...st} />
      <path d="M156 62 L155 33 L130 50 Z" fill={INK} stroke="none" />
      <path d="M16 104 Q100 8 184 104 Q176 152 100 178 Q24 152 16 104 Z" fill={O} {...st} />
      <path d="M20 108 Q70 112 100 174 Q36 152 20 108 Z" fill="#fff" stroke="none" />
      <path d="M180 108 Q130 112 100 174 Q164 152 180 108 Z" fill="#fff" stroke="none" />
      <path d="M16 104 Q100 8 184 104 Q176 152 100 178 Q24 152 16 104 Z" fill="none" {...st} />
      <Eye cx={66} cy={100} r={8} />
      <Eye cx={134} cy={100} r={8} />
      <Cheek cx={46} cy={126} />
      <Cheek cx={154} cy={126} />
      <ellipse cx="100" cy="162" rx="9" ry="7" fill={INK} stroke="none" />
      <path d="M100 168 q-8 8 -16 2 M100 168 q8 8 16 2" fill="none" {...st} strokeWidth="3" />
    </Svg>
  );
}

/* ---------------- Ёжик ---------------- */
export function Hedgehog(p: AP) {
  const S = "#8A5A44";
  const F = "#F7C59F";
  return (
    <Svg {...p}>
      <path
        d="M22 156 L4 134 L28 132 L10 104 L38 110 L30 74 L58 90 L60 54 L84 74 L100 40 L116 74 L140 54 L142 90 L170 74 L162 110 L190 104 L172 132 L196 134 L178 156 Q100 186 22 156 Z"
        fill={S}
        {...st}
      />
      <path d="M50 120 l8 -16 M80 100 l6 -18 M120 100 l-6 -18 M150 120 l-8 -16 M32 140 l12 -8 M168 140 l-12 -8" stroke="#6A3F2D" strokeWidth="4" fill="none" />
      <ellipse cx="66" cy="184" rx="18" ry="10" fill={F} {...st} />
      <ellipse cx="134" cy="184" rx="18" ry="10" fill={F} {...st} />
      <circle cx="56" cy="104" r="14" fill={F} {...st} />
      <circle cx="56" cy="106" r="6" fill={PINK} stroke="none" />
      <circle cx="144" cy="104" r="14" fill={F} {...st} />
      <circle cx="144" cy="106" r="6" fill={PINK} stroke="none" />
      <ellipse cx="100" cy="134" rx="56" ry="46" fill={F} {...st} />
      <ellipse cx="100" cy="154" rx="30" ry="22" fill={CREAM} stroke="none" />
      <Eye cx={74} cy={126} r={8} />
      <Eye cx={126} cy={126} r={8} />
      <Cheek cx={50} cy={146} />
      <Cheek cx={150} cy={146} />
      <ellipse cx="100" cy="148" rx="9" ry="7" fill={INK} stroke="none" />
      <path d="M100 155 v4 M100 159 q-8 8 -15 2 M100 159 q8 8 15 2" fill="none" {...st} strokeWidth="3" />
      {/* яблочко на колючках */}
      <circle cx="132" cy="74" r="11" fill="#FF6B5A" {...st} strokeWidth="3" />
      <path d="M132 64 q2 -8 8 -9" stroke="#3FA37A" strokeWidth="4" fill="none" />
    </Svg>
  );
}

/* ---------------- Зайка ---------------- */
export function Bunny(p: AP) {
  const W = "#FFFDF8";
  return (
    <Svg {...p}>
      <ellipse cx="100" cy="184" rx="42" ry="25" fill={W} {...st} />
      <g className="ear-l">
        <ellipse cx="66" cy="46" rx="20" ry="48" transform="rotate(-10 66 46)" fill={W} {...st} />
        <ellipse cx="66" cy="50" rx="9" ry="33" transform="rotate(-10 66 50)" fill={PINK} stroke="none" />
      </g>
      <g className="ear-r">
        <ellipse cx="134" cy="46" rx="20" ry="48" transform="rotate(10 134 46)" fill={W} {...st} />
        <ellipse cx="134" cy="50" rx="9" ry="33" transform="rotate(10 134 50)" fill={PINK} stroke="none" />
      </g>
      <ellipse cx="100" cy="124" rx="64" ry="54" fill={W} {...st} />
      <Eye cx={72} cy={118} r={8} />
      <Eye cx={128} cy={118} r={8} />
      <Cheek cx={50} cy={138} />
      <Cheek cx={150} cy={138} />
      <ellipse cx="100" cy="132" rx="7" ry="5" fill={PINK} {...st} strokeWidth="3" />
      <path d="M100 137 v6 M100 143 q-8 8 -16 2 M100 143 q8 8 16 2" fill="none" {...st} strokeWidth="3" />
      <rect x="94" y="146" width="6" height="10" rx="2" fill="#fff" {...st} strokeWidth="2.5" />
      <rect x="100" y="146" width="6" height="10" rx="2" fill="#fff" {...st} strokeWidth="2.5" />
      {/* морковка */}
      <path d="M84 176 L116 176 L100 206 Z" fill="#FF8A3D" {...st} strokeWidth="3" />
      <path d="M100 176 q-8 -14 -14 -14 M100 176 q0 -16 0 -18 M100 176 q8 -14 14 -14" stroke="#3FA37A" strokeWidth="4" fill="none" />
    </Svg>
  );
}

/* ---------------- Сова ---------------- */
export function Owl(p: AP) {
  const P = "#B79CFF";
  return (
    <Svg {...p}>
      <path d="M44 66 L36 20 L84 48 Z" fill={P} {...st} />
      <path d="M156 66 L164 20 L116 48 Z" fill={P} {...st} />
      <ellipse cx="100" cy="120" rx="70" ry="72" fill={P} {...st} />
      <ellipse cx="28" cy="132" rx="14" ry="34" transform="rotate(8 28 132)" fill="#9C7EF0" {...st} />
      <ellipse cx="172" cy="132" rx="14" ry="34" transform="rotate(-8 172 132)" fill="#9C7EF0" {...st} />
      <ellipse cx="100" cy="150" rx="44" ry="42" fill={CREAM} stroke="none" />
      <path d="M78 138 q6 8 12 0 M100 130 q6 8 12 0 M110 150 q6 8 12 0 M74 158 q6 8 12 0 M96 164 q6 8 12 0" stroke="#E5C9A0" strokeWidth="3.5" fill="none" />
      <circle cx="68" cy="96" r="28" fill="#fff" {...st} />
      <circle cx="132" cy="96" r="28" fill="#fff" {...st} />
      <Eye cx={68} cy={96} r={11} />
      <Eye cx={132} cy={96} r={11} />
      <path d="M91 112 L109 112 L100 130 Z" fill="#FFB020" {...st} strokeWidth="3" />
      <Cheek cx={44} cy={128} />
      <Cheek cx={156} cy={128} />
      <path d="M80 190 l-4 10 M86 192 l0 10 M114 192 l0 10 M120 190 l4 10" stroke="#FFB020" strokeWidth="5" />
    </Svg>
  );
}

export const ANIMALS = { cat: Cat, squirrel: Squirrel, fox: Fox, hedgehog: Hedgehog, bunny: Bunny, owl: Owl } as const;
export type AnimalName = keyof typeof ANIMALS;

export const PHRASES: Record<AnimalName, string[]> = {
  cat: ["Мяу! Заходи читать!", "Мур-р… а есть книжка про котиков?", "Я охраняю читальный зал!"],
  squirrel: ["Я запасаю книжки на зиму!", "Орешки — потом, книжки — сейчас!"],
  fox: ["Хитрый план: взять три книжки!", "Рыжий читатель на связи!"],
  hedgehog: ["Фыр-фыр! Тихо, я читаю.", "Колючки не мешают читать!"],
  bunny: ["Прыг-скок в библиотеку!", "Морковка — это закладка!"],
  owl: ["Ух-х! Мудрые читают у нас.", "Сова не спит — сова читает!"],
};

/* Кликабельный зверёк: подпрыгивает, говорит и рассыпает сердечки */
export function Pet({
  name,
  className = "",
  style,
  asleep,
  silent,
}: {
  name: AnimalName;
  className?: string;
  style?: CSSProperties;
  asleep?: boolean;
  silent?: boolean;
}) {
  const [jump, setJump] = useState(0);
  const [say, setSay] = useState<string | null>(null);
  const timer = useRef<number | undefined>(undefined);
  const Comp = ANIMALS[name];

  const onClick = (e: React.MouseEvent) => {
    burst(e.clientX, e.clientY);
    setJump((j) => j + 1);
    if (silent) return;
    const list = PHRASES[name];
    setSay(list[Math.floor(Math.random() * list.length)]);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setSay(null), 2600);
  };

  return (
    <div className={`relative ${className}`} style={style}>
      {say && <span className="bubble" role="status">{say}</span>}
      <button
        type="button"
        onClick={onClick}
        aria-label={`Погладить зверька: ${name}`}
        className="block w-full cursor-pointer bg-transparent p-0 border-0"
      >
        <div key={jump} className={jump ? "hop" : ""}>
          <Comp asleep={asleep} className="block w-full h-auto drop-shadow-[0_6px_0_rgba(74,47,39,.15)]" />
        </div>
      </button>
    </div>
  );
}
