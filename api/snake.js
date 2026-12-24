// The contribution snake (by github.com/Platane/snk), drawn from the same current numbers as api/art.py.
// Runs on Vercel at /live/snake-light.svg and /live/snake-dark.svg.
import { generateSnakeAnimation } from "generate-snake-animation";

const DAYS = "https://cyjienn.vercel.app/live/days.json";
const BACKUP = "https://raw.githubusercontent.com/CYJienn/CYJienn/output/"; // drawn once a day by GitHub Actions
const LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"];
const COLORS = {
  light: ["#e0564a", "#e8edf9", "#c3cff0", "#9db0e4", "#7f97d8", "#5268b0"],
  dark: ["#ffd88a", "#1c2540", "#34457c", "#5068ad", "#7189d0", "#a9bcf5"],
};

export async function snake(days, theme) {
  if (!(days?.length >= 300)) throw new Error("incomplete numbers");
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
  if (!svg?.startsWith("<svg")) throw new Error("no picture");
  return svg;
}

export default async function handler(req, res) {
  const theme = /dark/.test(req.url) ? "dark" : "light";
  res.setHeader("Cache-Control", "no-cache, no-store, max-age=0, must-revalidate");
  try {
    const r = await fetch(DAYS, { signal: AbortSignal.timeout(7000) });
    if (!r.ok) throw new Error(`days: ${r.status}`);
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
