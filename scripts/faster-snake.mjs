// Makes the snake's route finder fast enough to run on every visit, without changing the route it finds.
// It kept the positions it had tried in a list and searched all of it at each step; a Set finds them at once.
// Runs after "npm install". The package version is fixed, so anything unexpected stops the build.
import fs from "node:fs";

const file = new URL("../node_modules/generate-snake-animation/generateSnakeAnimation.js", import.meta.url);
let code = fs.readFileSync(file, "utf8");
if (!code.includes("closeList.has(")) {
  const swap = (find, put) => {
    const n = code.match(find)?.length;
    if (n !== 4) throw new Error(`expected 4 matches for ${find}, found ${n}`);
    code = code.replace(find, put);
  };
  swap(/closeList = \[\]/g, "closeList = new Set()");
  swap(/closeList\.some\(\((\w+)\) => snakeEquals\((?:\1, (\w+)|(\w+), \1)\)\)/g, (_, s, a, b) => `closeList.has(String(${a ?? b}))`);
  swap(/closeList\.push\((\w+)\)/g, "closeList.add(String($1))");
  fs.writeFileSync(file, code);
}
