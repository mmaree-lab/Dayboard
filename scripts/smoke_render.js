// Renders every screen in every language against the built page, with a stub DOM. No browser needed.
// Usage: node scripts/smoke_render.js data/dayboard-app.html
const fs = require("fs"), vm = require("vm");
const html = fs.readFileSync(process.argv[2] || "data/dayboard-app.html", "utf8");
const js = html.match(/<script>(window\.DAYBOARD_DATA[\s\S]*?)<\/script>[\s\S]*?<script>([\s\S]*?)<\/script>/);
if (!js) { console.error("FAIL: could not find data + page scripts"); process.exit(1); }

const app = { innerHTML: "", setAttribute() {} };
const ctx = {
  console, window: null,
  document: {
    getElementById: () => app,
    querySelectorAll: () => [],
    addEventListener() {},
    documentElement: { setAttribute() {}, lang: "", dir: "" },
  },
};
ctx.window = ctx;
vm.createContext(ctx);
vm.runInContext(js[1], ctx);            // data
vm.runInContext(js[2], ctx);            // page

const problems = [];
for (const lang of ["ar", "en", "hi"]) {
  for (const screen of ["home", "metals", "fuel", "events", "holidays", "settings"]) {
    vm.runInContext(`S.lang=${JSON.stringify(lang)}; S.screen=${JSON.stringify(screen)}; render();`, ctx);
    const out = app.innerHTML;
    for (const bad of ["undefined", "NaN", "null", "Infinity"]) {
      if (out.includes(bad)) problems.push(`${lang}/${screen}: contains "${bad}"`);
    }
    if (out.length < 500) problems.push(`${lang}/${screen}: suspiciously short output`);
    console.log(`ok  ${lang}/${screen}  (${out.length} chars)`);
  }
}
if (problems.length) { console.log("\nFAIL:\n" + problems.join("\n")); process.exit(1); }
console.log("\nPASS: all screens render in ar, en, hi with no empty-value leaks.");
