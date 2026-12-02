/* Логика режима работы по данным страницы «Режим работы».
   Лето (15 мая – 15 сентября): пн–чт 10–18, пт 10–17, сб–вс выходные.
   Зима (16 сентября – 14 мая): вт–сб 10–18, вс–пн выходные, последняя пятница месяца — санитарный день. */

export type Season = "summer" | "winter";
export type DayInfo = { season: Season; hours: [number, number] | null; reason?: string };

const TZ = "Asia/Yekaterinburg"; // Уфа, UTC+5

/** «Уфимское» время, упакованное в UTC-дату (читаем через getUTC*) */
export function ufaNow(): Date {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: TZ,
    hourCycle: "h23",
    year: "numeric",
    month: "numeric",
    day: "numeric",
    hour: "numeric",
    minute: "numeric",
  }).formatToParts(new Date());
  const g = (t: string) => Number(parts.find((p) => p.type === t)?.value);
  return new Date(Date.UTC(g("year"), g("month") - 1, g("day"), g("hour"), g("minute")));
}

export const seasonOf = (d: Date): Season => {
  const m = d.getUTCMonth();
  const day = d.getUTCDate();
  const afterMay15 = m > 4 || (m === 4 && day >= 15);
  const beforeSep16 = m < 8 || (m === 8 && day <= 15);
  return afterMay15 && beforeSep16 ? "summer" : "winter";
};

const isLastFriday = (d: Date) => {
  const dim = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 0)).getUTCDate();
  return d.getUTCDay() === 5 && d.getUTCDate() + 7 > dim;
};

export function dayInfo(d: Date): DayInfo {
  const season = seasonOf(d);
  const wd = d.getUTCDay(); // 0 = вс
  if (season === "summer") {
    if (wd >= 1 && wd <= 4) return { season, hours: [10, 18] };
    if (wd === 5) return { season, hours: [10, 17] };
    return { season, hours: null, reason: "выходной" };
  }
  if (isLastFriday(d)) return { season, hours: null, reason: "санитарный день" };
  if (wd >= 2 && wd <= 6) return { season, hours: [10, 18] };
  return { season, hours: null, reason: "выходной" };
}

export const WD_SHORT = ["Вс", "Пн", "Вт", "Ср", "Чт", "Пт", "Сб"];
const WD_AT = ["в воскресенье", "в понедельник", "во вторник", "в среду", "в четверг", "в пятницу", "в субботу"];

export type Status = { open: true; until: number } | { open: false; when: string; at: number };

export function status(now: Date): Status {
  const info = dayInfo(now);
  const h = now.getUTCHours() + now.getUTCMinutes() / 60;
  if (info.hours && h >= info.hours[0] && h < info.hours[1]) return { open: true, until: info.hours[1] };
  if (info.hours && h < info.hours[0]) return { open: false, when: "сегодня", at: info.hours[0] };
  for (let i = 1; i <= 14; i++) {
    const next = new Date(now.getTime() + i * 864e5);
    const ni = dayInfo(next);
    if (ni.hours) return { open: false, when: i === 1 ? "завтра" : WD_AT[next.getUTCDay()], at: ni.hours[0] };
  }
  return { open: false, when: "скоро", at: 10 };
}

/** Понедельник–воскресенье текущей недели */
export function weekOf(now: Date): Date[] {
  const wd = (now.getUTCDay() + 6) % 7; // 0 = пн
  const start = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() - wd));
  return Array.from({ length: 7 }, (_, i) => new Date(start.getTime() + i * 864e5));
}
