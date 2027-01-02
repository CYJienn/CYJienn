// Draws the backup snake (light + dark SVG) with the same code as the live one.
// Usage: node scripts/snake.mjs <years.json> <output-dir>   (the numbers come from scripts/contrib.py)
import fs from "node:fs";
import path from "node:path";
import { snake } from "../api/snake.js";

const [numbers, out] = process.argv.slice(2);
const years = JSON.parse(fs.readFileSync(numbers, "utf8"));
fs.mkdirSync(out, { recursive: true });
for (const theme of ["light", "dark"]) fs.writeFileSync(path.join(out, `snake-${theme}.svg`), await snake(years, theme));
