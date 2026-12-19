const fs = require("fs");
const path = require("path");

const repoRoot = path.resolve(__dirname, "..");
const src = fs.readFileSync(path.join(repoRoot, "rom", "arrays.xml"), "utf8");

function parseArray(name) {
  const re = new RegExp(
    `<(?:integer-)?array name="${name}">([\\s\\S]*?)</(?:integer-)?array>`
  );
  const m = src.match(re);
  if (!m) throw new Error("missing " + name);
  return [...m[1].matchAll(/<item>([^<]+)<\/item>/g)].map((x) => Number(x[1]));
}

const levels = parseArray("config_autoBrightnessLevels");
const backlight = parseArray("config_autoBrightnessLcdBacklightValues");
if (backlight.length !== levels.length + 1) {
  throw new Error(
    `length mismatch levels=${levels.length} backlight=${backlight.length}`
  );
}

const FLOOR_BACKLIGHT = 622;
const MIN_NITS = 2;
const MAX_NITS = 450;

const fixedBacklight = backlight.map((v) => Math.max(v, FLOOR_BACKLIGHT));
for (let i = 1; i < fixedBacklight.length; i++) {
  if (fixedBacklight[i] < fixedBacklight[i - 1]) {
    fixedBacklight[i] = fixedBacklight[i - 1];
  }
}

const nits = fixedBacklight.map((bl) =>
  Math.round(MIN_NITS + (bl / 4095) * (MAX_NITS - MIN_NITS))
);

function items(arr) {
  return arr.map((v) => `        <item>${v}</item>`).join("\n");
}

const xml = `<?xml version="1.0" encoding="utf-8"?>
<resources>
    <integer-array name="config_autoBrightnessLevels">
${items(levels)}
    </integer-array>
    <integer-array name="config_autoBrightnessLcdBacklightValues">
${items(fixedBacklight)}
    </integer-array>
    <integer-array name="config_autoBrightnessDisplayValuesNits">
${items(nits)}
    </integer-array>
</resources>
`;

const outFile = path.join(repoRoot, "overlay", "res", "values", "arrays.xml");
fs.writeFileSync(outFile, xml);
console.log("wrote", outFile);
