// Block times are minutes from the plan day's midnight; > 1440 means after midnight.

export function clockLabel(minutes: number): string {
  const m = ((minutes % 1440) + 1440) % 1440;
  const hours24 = Math.floor(m / 60);
  const mins = m % 60;
  const suffix = hours24 < 12 ? "am" : "pm";
  const hours12 = hours24 % 12 === 0 ? 12 : hours24 % 12;
  return mins === 0
    ? `${hours12}${suffix}`
    : `${hours12}:${String(mins).padStart(2, "0")}${suffix}`;
}

export function rangeLabel(start: number, end: number): string {
  return `${clockLabel(start)}–${clockLabel(end)}`;
}

/** The plan day for `now`: before 4am still counts as the previous day. */
export function planDay(now: Date = new Date()): string {
  const d = new Date(now);
  if (d.getHours() < 4) d.setDate(d.getDate() - 1);
  const y = d.getFullYear();
  const mo = String(d.getMonth() + 1).padStart(2, "0");
  const da = String(d.getDate()).padStart(2, "0");
  return `${y}-${mo}-${da}`;
}

/** Minutes since the plan day's midnight (after midnight → above 1440). */
export function minutesIntoPlanDay(now: Date = new Date()): number {
  const m = now.getHours() * 60 + now.getMinutes();
  return now.getHours() < 4 ? m + 1440 : m;
}

export function shiftDay(day: string, by: number): string {
  const [y, m, d] = day.split("-").map(Number);
  const date = new Date(y, m - 1, d + by);
  return planDay(new Date(date.getFullYear(), date.getMonth(), date.getDate(), 12));
}

export function parseClock(value: string): number | null {
  const match = /^(\d{1,2}):(\d{2})$/.exec(value);
  if (!match) return null;
  const h = Number(match[1]);
  const m = Number(match[2]);
  return h < 24 && m < 60 ? h * 60 + m : null;
}

/** "HH:MM" for a time input; minutes past midnight wrap around. */
export function toClockInput(minutes: number): string {
  const m = ((minutes % 1440) + 1440) % 1440;
  return `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
}

/** Block minutes from two time inputs, using the same rules as the importer:
 *  before 4am belongs to the night before, and an end before the start
 *  crosses midnight. */
export function blockMinutes(
  start: string,
  end: string,
): { start_min: number; end_min: number } | null {
  let s = parseClock(start);
  let e = parseClock(end);
  if (s === null || e === null) return null;
  if (s < 240) s += 1440;
  if (s >= 1440) e += 1440;
  if (e <= s) e += 1440;
  return { start_min: s, end_min: e };
}
