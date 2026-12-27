import type { DayPlan, TripResponse } from "@/lib/types";

export type Stop = {
  key: string;
  day: number;
  time: string;
  title: string;
  minutes: number;
  paise: number;
};
export type Expense = {
  label: string;
  category: string;
  paise: number;
  payer: number;
  day: number;
};
export type Book = {
  revision: number;
  packed: string[];
  visited: string[];
  route: string | null;
  hotel: string | null;
  changes: Stop[];
  expenses: Expense[];
  memories: { day: number; text: string }[];
};
export type Choice = { name: string; price: number | string; detail: string };
export type Companion = {
  book: Book;
  places: (Choice & { minutes: number })[];
  hotels: Choice[];
  routes: Choice[];
};
export type Journey = Companion & { trip: TripResponse; days: DayPlan[] };
export const cost = (paise: number) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(paise / 100);
export const toggle = (a: string[], v: string) =>
  a.includes(v) ? a.filter((x) => x !== v) : [...a, v];
export function originals(days: DayPlan[]): Stop[] {
  return days.flatMap((d) =>
    d.activities.map((a, i) => ({
      day: d.day,
      key: d.day + "-" + i,
      title: a.title,
      time: a.time?.slice(0, 5) || "09:00",
      minutes: a.duration_minutes || 45,
      paise: Math.round(Number(a.cost || 0) * 100),
    })),
  );
}
export function schedule(base: Stop[], changes: Stop[]) {
  const replacements = new Map(changes.map((s) => [s.key, s]));
  return [...base.filter((s) => !replacements.has(s.key)), ...changes].sort(
    (a, b) => a.day - b.day || a.time.localeCompare(b.time),
  );
}
export const minute = (value: string) =>
  Number(value.slice(0, 2)) * 60 + Number(value.slice(3));
export function reschedule(
  stops: Stop[],
  day: number,
  delay: number,
  visited: string[],
) {
  let end = 0;
  const result: Stop[] = [];
  for (const s of stops.filter((x) => x.day === day)) {
    const start = minute(s.time);
    if (visited.includes(s.key)) {
      if (start < end) return null;
      end = start + s.minutes;
      continue;
    }
    const next = Math.max(start + delay, end);
    end = next + s.minutes;
    if (next < 0 || end > 1440) return null;
    result.push({
      ...s,
      time: [Math.floor(next / 60), next % 60]
        .map((n) => String(n).padStart(2, "0"))
        .join(":"),
    });
  }
  return result;
}
export function split(expenses: Expense[], count: number) {
  const total = expenses.reduce((acc, x) => acc + x.paise, 0);
  return Array.from(
    { length: count },
    (_, i) =>
      expenses
        .filter((e) => e.payer === i + 1)
        .reduce((a, x) => a + x.paise, 0) -
      Math.floor(total / count) -
      (i < total % count ? 1 : 0),
  );
}
export function tripDay(start: string, today: string, days: number) {
  return Math.max(
    1,
    Math.min(
      days,
      1 + Math.round((Date.parse(today) - Date.parse(start)) / 86400000),
    ),
  );
}
export function offline(j: Journey) {
  const { trip: t, book: b } = j;
  const stops = schedule(originals(j.days), b.changes);
  return [
    [t.origin_city, t.destination_city, ...(t.additional_destinations ?? [])].join(" → "),
    t.departure_date + " • " + t.num_days + " days",
    "Estimates only. Verify opening times, fares and availability.",
    "Shortlist: " + [b.route, b.hotel].filter(Boolean).join(" · "),
    "Packed: " + b.packed.join(", "),
    ...(t.legs ?? []).flatMap(leg => [
      "",
      leg.date+" · "+leg.origin+" → "+leg.city,
      ...(leg.km==null?[]:[leg.km+" km straight line"]),
      ...leg.options.map(o=>o.departure+" IST · "+o.name+" · "+o.duration+" min"),
      leg.room+" · "+leg.area+" · "+leg.hotels.join(" / "),
      "Dining · "+leg.food.join(" / "),
      leg.tip
    ]),
    ...Array.from({ length: t.num_days }, (_, i) => [
      "",
      "DAY " + (i + 1),
      ...stops
        .filter((s) => s.day === i + 1)
        .map(
          (s) =>
            (b.visited.includes(s.key) ? "✓ " : "") +
            s.time +
            " " +
            s.title +
            " • " +
            s.minutes +
            " min • " +
            cost(s.paise),
        ),
      ...b.memories.filter((m) => m.day === i + 1).map((m) => m.text),
      ...b.expenses
        .filter((e) => e.day === i + 1)
        .map(
          (e) => e.label + " • " + cost(e.paise) + " • Traveller " + e.payer,
        ),
    ]).flat(),
    "",
    "Expenses: " + cost(b.expenses.reduce((a, e) => a + e.paise, 0)),
  ].join("\n");
}
