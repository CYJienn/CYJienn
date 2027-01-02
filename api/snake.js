// The contribution snake (by github.com/Platane/snk), drawn from the same current numbers as api/art.py.
// It eats one year after another, then starts again. Runs on Vercel at /live/snake-light.svg and /live/snake-dark.svg.
import { generateSnakeAnimation } from "generate-snake-animation";

const YEARS = "https://cyjienn.vercel.app/live/years.json";
const BACKUP = "https://raw.githubusercontent.com/CYJienn/CYJienn/output/"; // drawn once a day by GitHub Actions
const LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"];
const COLORS = {
  light: ["#e0564a", "#e8edf9", "#c3cff0", "#9db0e4", "#7f97d8", "#5268b0"],
  dark: ["#ffd88a", "#1c2540", "#34457c", "#5068ad", "#7189d0", "#a9bcf5"],
};
const WORDS = { light: ["#1c2541", "#4a5678"], dark: ["#f3f5ff", "#b3bddb"] };
const FONT = "'Segoe UI',-apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif";
const FADE = 500, REST = 1500, LONGEST = 60000; // ms: a year fades in and out, rests once everything is eaten, and speeds up if it is very busy

// One year's snake, taken apart: {width, height, css, body, length in ms}.
async function round(days, theme) {
  if (!(days?.length >= 365)) throw new Error("incomplete numbers");
  const weeks = [];
  for (const [date, contributionCount, level] of days) {
    const weekday = new Date(date + "T00:00:00Z").getUTCDay();
    if (!weeks.length || weekday === 0) weeks.push({ contributionDays: [] });
    weeks.at(-1).contributionDays.push({ date, weekday, contributionCount, contributionLevel: LEVELS[level] });
  }
  // The library reads a GitHub answer from baseUrl. This hands it ours directly, so it needs no token and calls nobody.
  const answer = { data: { user: { contributionsCollection: { contributionCalendar: { weeks } } } } };
  const baseUrl = `data:application/json,${encodeURIComponent(JSON.stringify(answer))}#`;
  const [colorSnake, ...colorDots] = COLORS[theme];
  const drawOptions = { sizeDotBorderRadius: 2, sizeCell: 16, sizeDot: 12, colorDotBorder: "#1b1f230a", colorEmpty: colorDots[0], colorDots, colorSnake };
  const [svg] = await generateSnakeAnimation({ platform: "github", username: "CYJienn", githubToken: "none", baseUrl },
    [{ format: "svg", drawOptions, animationOptions: { frameByStep: 1, stepDurationMs: 100 } }]);
  const [, width, height, css, body] = svg?.match(/^<svg viewBox="-16 -32 (\d+) (\d+)".*?<style>(.*?)<\/style>(.*)<\/svg>$/s) ?? [];
  const length = Number(css?.match(/ (\d+)ms/)?.[1]);
  if (!length) throw new Error("no picture");
  return { width: +width, height: +height, css, body, length: Math.min(length, LONGEST) };
}

// Moves a year's animation into its own part of the whole loop, and puts the year in its names so the years do not mix.
function shift(css, id, begin, length, at, total) {
  const frame = (name) => (_, times, style) => {
    const ts = times.split(",").map(parseFloat);
    const moved = ts.map((p) => at(begin + (p / 100) * length));
    // Hold the last position until the loop ends. The snake ends where it began, which the library leaves unsaid.
    if (ts.includes(100) || (name[0] === "s" && ts.includes(0))) moved.push(at(begin + length), "100%");
    return [...new Set(moved)].join() + style;
  };
  return css.replace(/:root\{.*?\}/, "")
    .replace(/@keyframes (\w+)\{((?:[^{}]+\{[^{}]*\})*)\}/g, (_, name, frames) => `@keyframes ${id}${name}{${frames.replace(/([^{}]+)(\{[^{}]*\})/g, frame(name))}}`)
    .replace(/animation-name:(\w+)/g, `animation-name:${id}$1`)
    .replace(/\.([csu])\.(\w+)\{/g, `.$1.${id}$2{`)
    .replace(/\b\d+ms\b/g, `${total}ms`);
}

// years: {"2026": [[date, count, level], ...], ...}, eaten in order, over and over.
export async function snake(years, theme) {
  const rounds = [];
  let total = 0;
  for (const [year, days] of Object.entries(years)) {
    const r = await round(days, theme);
    const count = days.reduce((sum, [, n]) => sum + n, 0);
    rounds.push({ ...r, id: `y${year}`, year, count, start: total, begin: total + FADE, end: total + FADE + r.length + REST });
    total = rounds.at(-1).end;
  }
  if (!rounds.length) throw new Error("incomplete numbers");
  const still = rounds.reduce((a, b) => (b.count > a.count ? b : a)); // the one to show when nothing may move
  const at = (ms) => `${+((ms / total) * 100).toFixed(3)}%`;
  const [ink, sub] = WORDS[theme];
  let css = rounds[0].css.match(/:root\{.*?\}/)[0], body = "";
  for (const r of rounds) {
    css += shift(r.css, r.id, r.begin, r.length, at, total);
    css += `@keyframes ${r.id}{0%,${at(r.start)}{opacity:0}${at(r.begin)},${at(r.end - FADE)}{opacity:1}${at(r.end)},100%{opacity:0}}`;
    css += `.${r.id}{opacity:${r === still ? 1 : 0};animation:${r.id} ${total}ms linear infinite}`;
    body += `<g class="${r.id}"><text x="1" y="-38" font-size="22" font-weight="700" fill="${ink}">${r.year}<tspan dx="12" font-size="15" font-weight="400" fill="${sub}">`
      + `${r.count.toLocaleString("en")} contribution${r.count === 1 ? "" : "s"}</tspan></text>${r.body.replace(/class="([csu]) (\w+)"/g, `class="$1 ${r.id}$2"`)}</g>`;
  }
  css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}";
  const width = Math.max(...rounds.map((r) => r.width)), height = Math.max(...rounds.map((r) => r.height)) + 32;
  const label = `A snake eating its way through my contributions, one year after another: ${rounds.map((r) => `${r.count.toLocaleString("en")} in ${r.year}`).join(", ")}`;
  return `<svg viewBox="-16 -64 ${width} ${height}" width="${width}" height="${height}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${label}">`
    + `<desc>Generated with https://github.com/Platane/snk</desc><style>${css}</style><g font-family="${FONT}">${body}</g></svg>`;
}

export default async function handler(req, res) {
  const theme = /dark/.test(req.url) ? "dark" : "light";
  res.setHeader("Cache-Control", "no-cache, no-store, max-age=0, must-revalidate");
  try {
    const r = await fetch(YEARS, { signal: AbortSignal.timeout(7000) });
    if (!r.ok) throw new Error(`years: ${r.status}`);
    const svg = await snake(await r.json(), theme);
    res.setHeader("Content-Type", "image/svg+xml; charset=utf-8");
    res.setHeader("Vercel-CDN-Cache-Control", "max-age=60");
    res.statusCode = 200;
    res.end(svg);
  } catch (e) {
    console.log("snake failed:", e);
    res.statusCode = 302;
    res.setHeader("Location", `${BACKUP}snake-${theme}.svg`);
    res.end();
  }
}
