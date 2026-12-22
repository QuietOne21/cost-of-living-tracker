const number = new Intl.NumberFormat("en-GB", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const monthYear = new Intl.DateTimeFormat("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });
const monthShort = new Intl.DateTimeFormat("en-GB", { month: "short", year: "2-digit", timeZone: "UTC" });

export const formatRand = (v) => (v == null ? "no data" : `R${number.format(v)}`);
export const formatNumber = (v) => (v == null ? "no data" : number.format(v));
export const formatPercent = (v, digits = 1) =>
  v == null ? "no data" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(digits)}%`;

export const monthLabel = (ts) => monthYear.format(ts);
export const monthTick = (ts) => monthShort.format(ts);

/** "2026-11-01" -> a UTC timestamp (a number, so charts can scale time properly). */
export const toTimestamp = (iso) => Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, 1);

export const shiftYears = (iso, years) => `${+iso.slice(0, 4) - years}${iso.slice(4)}`;

export const latestOf = (...dates) => dates.filter(Boolean).sort().at(-1);

/** Percent change from the same month a year earlier; null when there is no such month. */
export function yearOnYear(rows, key) {
  if (!rows?.length) return null;
  const last = rows.at(-1);
  const before = rows.find((r) => r.month === shiftYears(last.month, 1));
  return before ? (last[key] / before[key] - 1) * 100 : null;
}

/**
 * Turns API rows into chart points, one per calendar month. Months with no data become
 * null so the line breaks at a gap instead of drawing a misleading straight segment.
 */
export function toSeries(rows, fields) {
  if (!rows?.length) return [];
  const byMonth = new Map(rows.map((r) => [r.month, r]));
  const out = [];
  let [year, month] = [+rows[0].month.slice(0, 4), +rows[0].month.slice(5, 7)];
  const last = rows.at(-1).month;
  for (;;) {
    const iso = `${year}-${String(month).padStart(2, "0")}-01`;
    const row = byMonth.get(iso);
    out.push({ t: toTimestamp(iso), month: iso, ...Object.fromEntries(fields.map((f) => [f, row ? row[f] : null])) });
    if (iso >= last) break;
    month += 1;
    if (month > 12) [year, month] = [year + 1, 1];
  }
  return out;
}

/** The pack size with the most data, unless the person chose one that exists. */
export function pickUnit(rows, chosen) {
  const counts = new Map();
  rows?.forEach((r) => counts.set(r.unit_code, (counts.get(r.unit_code) ?? 0) + 1));
  if (chosen && counts.has(chosen)) return chosen;
  return [...counts.entries()].sort((a, b) => b[1] - a[1])[0]?.[0] ?? null;
}

/** Calendar-aligned ticks (January, or every 2, 3 or 6 months) with at most about 7 labels. */
export function timeTicks(first, last) {
  const index = (ts) => new Date(ts).getUTCFullYear() * 12 + new Date(ts).getUTCMonth();
  const a = index(first);
  const b = index(last);
  const step = [1, 2, 3, 6, 12, 24, 60, 120, 240].find((s) => (b - a) / s <= 6) ?? 240;
  const ticks = [];
  for (let i = Math.ceil(a / step) * step; i <= b; i += step) ticks.push(Date.UTC(Math.floor(i / 12), i % 12, 1));
  return ticks;
}
