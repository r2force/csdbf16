import { Fragment, useMemo, useState, type ReactNode } from "react";
import planSource from "../PLAN.md?raw";
import { Cat, Pet } from "./animals";

/* Мини-рендерер Markdown: PLAN.md — единственный источник правды, показываем его прямо на сайте */

type Head = { t: "h1" | "h2" | "h3"; text: string; id: string };
type Block =
  | Head
  | { t: "p"; text: string }
  | { t: "quote"; text: string }
  | { t: "ul" | "ol"; items: string[] }
  | { t: "code"; lang: string; code: string }
  | { t: "table"; head: string[]; rows: string[][] };

const slug = (s: string) => s.toLowerCase().replace(/[^a-zа-я0-9]+/gi, "-").replace(/^-|-$/g, "");

function parse(src: string): Block[] {
  const lines = src.split("\n");
  const out: Block[] = [];
  let i = 0;
  while (i < lines.length) {
    const l = lines[i];
    if (!l.trim()) { i++; continue; }
    const fence = l.match(/^```(\w*)/);
    if (fence) {
      const buf: string[] = [];
      i++;
      while (i < lines.length && !lines[i].startsWith("```")) buf.push(lines[i++]);
      i++;
      out.push({ t: "code", lang: fence[1], code: buf.join("\n") });
      continue;
    }
    const h = l.match(/^(#{1,3})\s+(.*)/);
    if (h) {
      out.push({ t: (`h${h[1].length}` as "h1" | "h2" | "h3"), text: h[2], id: slug(h[2]) });
      i++;
      continue;
    }
    if (l.startsWith(">")) {
      const buf: string[] = [];
      while (i < lines.length && lines[i].startsWith(">")) buf.push(lines[i++].replace(/^>\s?/, ""));
      out.push({ t: "quote", text: buf.join(" ") });
      continue;
    }
    if (l.startsWith("|")) {
      const rows: string[][] = [];
      while (i < lines.length && lines[i].startsWith("|")) {
        rows.push(lines[i++].split("|").slice(1, -1).map((c) => c.trim()));
      }
      out.push({ t: "table", head: rows[0], rows: rows.slice(2) });
      continue;
    }
    if (/^(- |\d+\. )/.test(l)) {
      const ordered = /^\d+\. /.test(l);
      const items: string[] = [];
      while (i < lines.length && /^(- |\d+\. |\s+\S)/.test(lines[i])) {
        const m = lines[i].match(/^(?:- |\d+\. )(.*)/);
        if (m) items.push(m[1]);
        else items[items.length - 1] += " " + lines[i].trim();
        i++;
      }
      out.push({ t: ordered ? "ol" : "ul", items });
      continue;
    }
    const buf: string[] = [];
    while (i < lines.length && lines[i].trim() && !/^(#|```|>|\||- |\d+\. )/.test(lines[i])) buf.push(lines[i++]);
    out.push({ t: "p", text: buf.join(" ") });
  }
  return out;
}

function inline(text: string): ReactNode {
  return text.split(/(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))/g).map((part, i) => {
    if (part.startsWith("**")) return <strong key={i}>{inline(part.slice(2, -2))}</strong>;
    if (part.startsWith("`"))
      return <code key={i} className="rounded-md border border-ink/20 bg-sun/40 px-1.5 py-0.5 font-mono text-[0.85em]">{part.slice(1, -1)}</code>;
    const a = part.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
    if (a) return <a key={i} href={a[2]} className="font-bold text-coral underline">{a[1]}</a>;
    return <Fragment key={i}>{part}</Fragment>;
  });
}

function Code({ lang, code }: { lang: string; code: string }) {
  const [ok, setOk] = useState(false);
  return (
    <div className="my-5 overflow-hidden rounded-2xl border-[3px] border-ink bg-[#2B1B16] shadow-[0_5px_0_0_#4a2f27]">
      <div className="flex items-center justify-between border-b border-white/10 bg-[#3A2720] px-4 py-2">
        <span className="flex items-center gap-1.5">
          <i className="h-3 w-3 rounded-full bg-coral" /><i className="h-3 w-3 rounded-full bg-sun" /><i className="h-3 w-3 rounded-full bg-mint" />
          <span className="ml-3 font-mono text-xs uppercase tracking-wider text-white/60">{lang || "text"}</span>
        </span>
        <button
          className="rounded-full bg-sun px-3 py-1 text-xs font-bold text-ink hover:bg-white"
          onClick={() => {
            navigator.clipboard?.writeText(code).catch(() => {});
            setOk(true);
            window.setTimeout(() => setOk(false), 1500);
          }}
        >
          {ok ? "✓ скопировано" : "копировать"}
        </button>
      </div>
      <pre className="overflow-x-auto p-4 text-[13px] leading-relaxed text-[#FFE9C7]"><code>{code}</code></pre>
    </div>
  );
}

export default function Plan() {
  const blocks = useMemo(() => parse(planSource), []);
  const toc = blocks.filter((b): b is Head => b.t === "h2") as Head[];

  return (
    <div className="min-h-screen bg-cream">
      <header className="sticky top-0 z-40 border-b-[3px] border-ink bg-sun/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-5 py-3">
          <a href="#/" className="btn !px-4 !py-2 bg-white text-sm no-underline">← К макету сайта</a>
          <span className="font-display hidden text-sm font-bold sm:block">📐 План редизайна · для агента</span>
          <a href="#/" className="block h-10 w-10 rounded-full border-[3px] border-ink bg-white p-0.5"><Cat className="h-full w-full" /></a>
        </div>
      </header>

      <div className="mx-auto grid max-w-6xl gap-8 px-5 py-10 lg:grid-cols-[250px_1fr]">
        <aside className="lg:sticky lg:top-24 lg:self-start">
          <nav className="sticker bg-white p-4" aria-label="Оглавление плана">
            <p className="font-display mb-2 text-sm font-bold">Оглавление</p>
            <ol className="space-y-1 text-sm font-semibold">
              {toc.map((h) => (
                <li key={h.id}>
                  <a
                    href={`#/plan`}
                    onClick={(e) => {
                      e.preventDefault();
                      document.getElementById(h.id)?.scrollIntoView({ behavior: "smooth", block: "start" });
                    }}
                    className="block rounded-lg px-2 py-1 text-ink no-underline hover:bg-sun"
                  >
                    {h.text}
                  </a>
                </li>
              ))}
            </ol>
          </nav>
          <div className="mt-6 hidden w-32 lg:block"><Pet name="owl" /></div>
        </aside>

        <article className="min-w-0 text-[17px] leading-relaxed">
          {blocks.map((b, i) => {
            switch (b.t) {
              case "h1":
                return <h1 key={i} className="font-display mb-6 text-3xl font-bold leading-tight md:text-5xl"><span className="wavy">{b.text}</span></h1>;
              case "h2":
                return (
                  <h2 key={i} id={b.id} className="font-display mt-14 mb-4 scroll-mt-24 rounded-2xl border-[3px] border-ink bg-white px-5 py-3 text-2xl font-bold shadow-[0_5px_0_0_#4a2f27]">
                    {b.text}
                  </h2>
                );
              case "h3":
                return <h3 key={i} className="font-display mt-8 mb-2 text-xl font-bold text-coral">{b.text}</h3>;
              case "p":
                return <p key={i} className="my-3 font-medium">{inline(b.text)}</p>;
              case "quote":
                return <blockquote key={i} className="my-5 rounded-2xl border-l-[8px] border-sun bg-sun/25 px-5 py-3 font-semibold">{inline(b.text)}</blockquote>;
              case "ul":
                return (
                  <ul key={i} className="my-3 space-y-1.5">
                    {b.items.map((it, k) => (
                      <li key={k} className="flex gap-2"><span className="mt-1 text-coral">✦</span><span>{inline(it)}</span></li>
                    ))}
                  </ul>
                );
              case "ol":
                return (
                  <ol key={i} className="my-3 space-y-2">
                    {b.items.map((it, k) => (
                      <li key={k} className="flex gap-3">
                        <span className="font-display grid h-7 w-7 shrink-0 place-items-center rounded-full border-2 border-ink bg-mint text-sm font-bold">{k + 1}</span>
                        <span>{inline(it)}</span>
                      </li>
                    ))}
                  </ol>
                );
              case "code":
                return <Code key={i} lang={b.lang} code={b.code} />;
              case "table":
                return (
                  <div key={i} className="my-5 overflow-x-auto rounded-2xl border-[3px] border-ink bg-white shadow-[0_5px_0_0_#4a2f27]">
                    <table className="w-full min-w-[560px] border-collapse text-left text-[15px]">
                      <thead className="bg-sun">
                        <tr>{b.head.map((c, k) => <th key={k} className="font-display border-b-[3px] border-ink px-4 py-2.5">{inline(c)}</th>)}</tr>
                      </thead>
                      <tbody>
                        {b.rows.map((r, k) => (
                          <tr key={k} className={k % 2 ? "bg-cream/70" : ""}>
                            {r.map((c, j) => <td key={j} className="border-t border-ink/15 px-4 py-2.5 align-top">{inline(c)}</td>)}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                );
            }
          })}
        </article>
      </div>
    </div>
  );
}
