// visitor.mjs — what a page knows of its visitor, for the Myla program it
// runs: the languages (MYLA-1655) and the time zones (MYLA-1639), in the
// form a program finds them in on Linux, so that std.i18n and std.time.zone
// need nothing of a page's own:
//
// - `visitorEnv()`: the environment's `LANGUAGE`, `navigator.languages`,
//   and `TZ`, the browser's zone by name.
// - `zoneFiles`: the files under `/usr/share/zoneinfo`, for a MemFs. The
//   browser has no such files and no list of a zone's changes, only what
//   `Intl` says of one moment, so a file is made when a program opens it:
//   the changes are searched for, and the rule of the later years fitted to
//   what the browser says of them.

const ZONEINFO = "/usr/share/zoneinfo";
const DAY = 86400;

export function visitorEnv() {
  const env = {};
  const languages = globalThis.navigator?.languages ?? [];
  if (languages.length > 0) env.LANGUAGE = languages.join(":");
  const zone = new Intl.DateTimeFormat().resolvedOptions().timeZone;
  if (zone) env.TZ = zone;
  return env;
}

// A MemFs's `lazy`: the zones as files, made once each.
export const zoneFiles = {
  made: new Map(),
  isDir: (path) => path === ZONEINFO,
  read(path) {
    if (!path.startsWith(ZONEINFO + "/")) return undefined;
    const name = path.slice(ZONEINFO.length + 1);
    if (!this.made.has(name)) this.made.set(name, tzif(name));
    return this.made.get(name);
  },
};

const seconds = (year, month = 0, day = 1) => Date.UTC(year, month, day) / 1000;
const two = (n) => String(n).padStart(2, "0");

// What `Intl` says of the zone `name`: `offset(t)` and `name(t)` at the Unix
// second `t`. Undefined for no zone.
function clock(name) {
  let fields, names;
  try {
    fields = new Intl.DateTimeFormat("en-US", { timeZone: name, hourCycle: "h23", year: "numeric", month: "numeric",
      day: "numeric", hour: "numeric", minute: "numeric", second: "numeric" });
    // which abbreviations a language has depends on its region
    names = ["en-US", "en-GB", "en-AU"].map((l) => new Intl.DateTimeFormat(l, { timeZone: name, timeZoneName: "short" }));
  } catch {
    return undefined;
  }
  const offset = (t) => {
    const p = {};
    for (const { type, value } of fields.formatToParts(t * 1000)) p[type] = Number(value);
    return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) / 1000 - t;
  };
  const abbreviation = (t) => {
    for (const f of names) {
      const n = f.formatToParts(t * 1000).find((p) => p.type === "timeZoneName").value;
      if (/^[A-Z]{3,5}$/.test(n)) return n;
    }
    // as the time zone database writes a clock without a name: `+0545`
    const o = offset(t), m = Math.floor(Math.abs(o) / 60);
    return (o < 0 ? "-" : "+") + two(Math.floor(m / 60)) + (m % 60 ? two(m % 60) : "");
  };
  return { offset, abbreviation };
}

// The changes of the offset from `from` to `to`, looked for every `step`
// seconds: [the first second with the new one, the offset before it].
function changes(c, from, to, step) {
  const out = [];
  let before = c.offset(from);
  for (let t = from; t < to; t += step) {
    const end = Math.min(t + step, to);
    const after = c.offset(end);
    if (after === before) continue;
    let lo = t, hi = end;
    while (hi - lo > 1) {
      const mid = Math.floor((lo + hi) / 2);
      if (c.offset(mid) === before) lo = mid;
      else hi = mid;
    }
    out.push([hi, before]);
    before = after;
  }
  return out;
}

// The TZif file (RFC 9636) of the zone `name` as this browser knows it, or
// undefined.
export function tzif(name) {
  const c = clock(name);
  if (!c) return undefined;
  const first = seconds(1840), regular = seconds(1900), last = seconds(2038);
  // zones changed rarely before 1900; since then some changes were a month apart
  let list = [...changes(c, first, regular, 90 * DAY), ...changes(c, regular, last, 10 * DAY)];
  let rule = laterYears(c, last);
  if (rule === undefined) {
    // no rule of POSIX's: the changes themselves, as far as we go
    rule = "";
    list = [...list, ...changes(c, last, seconds(2101), 10 * DAY)];
  }
  const kinds = [];
  const kindAt = (t) => {
    const k = { offset: c.offset(t), name: c.abbreviation(t) };
    let i = kinds.findIndex((o) => o.offset === k.offset && o.name === k.name);
    if (i < 0) i = kinds.push(k) - 1;
    return i;
  };
  kindAt(first);
  return encode(list.map(([t]) => [t, kindAt(t)]), kinds, rule);
}

const quoted = (name) => (/^[A-Z]+$/.test(name) ? name : `<${name}>`);

// `[-]h[:mm[:ss]]`, as POSIX's TZ has it.
function hours(s) {
  const a = Math.abs(s), m = Math.floor(a / 60) % 60;
  return (s < 0 ? "-" : "") + Math.floor(a / 3600) + (a % 3600 ? ":" + two(m) : "") + (a % 60 ? ":" + two(a % 60) : "");
}

// The years from `from` on as a rule of POSIX's TZ, or undefined if they
// have none.
function laterYears(c, from) {
  const found = changes(c, from, seconds(2066), 10 * DAY);
  const clockOf = (t) => quoted(c.abbreviation(t)) + hours(-c.offset(t));
  if (found.length === 0) return clockOf(from);
  if (found.length !== 2 * 28) return undefined;
  const sides = [found.filter((_, i) => i % 2 === 0), found.filter((_, i) => i % 2 === 1)];
  // the summer clock is the one further ahead
  if (c.offset(sides[0][0][0]) < sides[0][0][1]) sides.reverse();
  const days = sides.map(changeRule);
  if (days.includes(undefined)) return undefined;
  const [summer, winter] = sides.map((s) => s[0][0]);
  return `${clockOf(winter)}${clockOf(summer)},${days.join(",")}`;
}

// The changes of 28 years, a whole round of the weekdays, as `M3.5.0/2`. A
// change late on the Saturday before the last Sunday, or on the Friday after
// the fourth Thursday, is that day's with a time before 0 or after 24 hours.
function changeRule(side) {
  for (const ahead of [0, 1, -1, -2]) {
    let weeks = [1, 2, 3, 4, 5];
    const all = new Set();
    for (const [t, before] of side) {
      // midnight of the rule's day on the clock until then, and the change
      const wall = t + before;
      const midnight = (Math.floor(wall / DAY) + ahead) * DAY;
      const d = new Date(midnight * 1000);
      const day = d.getUTCDate();
      const length = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 0)).getUTCDate();
      weeks = weeks.filter((w) => w === Math.ceil(day / 7) || (w === 5 && day + 7 > length));
      all.add(`M${d.getUTCMonth() + 1}.*.${d.getUTCDay()}/${hours(wall - midnight)}`);
    }
    if (weeks.length > 0 && all.size === 1) return [...all][0].replace("*", weeks[weeks.length - 1]);
  }
  return undefined;
}

function encode(list, kinds, rule) {
  const enc = new TextEncoder();
  let names = "";
  const at = kinds.map((k) => {
    const start = names.length;
    names += k.name + "\0";
    return start;
  });
  const footer = enc.encode(`\n${rule}\n`);
  // an empty first block (one clock without a name), as `zic -b slim` writes
  const size = 44 + 7 + 44 + 9 * list.length + 6 * kinds.length + names.length + footer.length;
  const out = new Uint8Array(size);
  const v = new DataView(out.buffer);
  let p = 0;
  const header = (changeCount, kindCount, charCount) => {
    out.set(enc.encode("TZif2"), p);
    [0, 0, 0, changeCount, kindCount, charCount].forEach((n, i) => v.setUint32(p + 20 + 4 * i, n));
    p += 44;
  };
  header(0, 1, 1);
  p += 7;
  header(list.length, kinds.length, names.length);
  for (const [t] of list) {
    v.setBigInt64(p, BigInt(t));
    p += 8;
  }
  for (const [, k] of list) out[p++] = k;
  kinds.forEach((k, i) => {
    v.setInt32(p, k.offset);
    out[p + 4] = k.offset > kinds[0].offset ? 1 : 0;
    out[p + 5] = at[i];
    p += 6;
  });
  out.set(enc.encode(names), p);
  out.set(footer, p + names.length);
  return out;
}
