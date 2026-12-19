const fs = require("fs");
const path = require("path");

const repoRoot = path.resolve(__dirname, "..");
const srcPath = path.join(repoRoot, "rom", "arrays.xml");
const fixPath = path.join(repoRoot, "overlay", "res", "values", "arrays.xml");

function parseItems(xml, name) {
  const re = new RegExp(
    `<(?:integer-)?array name="${name}">([\\s\\S]*?)</(?:integer-)?array>`
  );
  const m = xml.match(re);
  if (!m) throw new Error("missing " + name);
  return [...m[1].matchAll(/<item>([^<]+)<\/item>/g)].map((x) => x[1].trim());
}

function replaceArray(xml, name, tag, items) {
  const re = new RegExp(
    `<(?:integer-)?array name="${name}">[\\s\\S]*?</(?:integer-)?array>`
  );
  if (!re.test(xml)) throw new Error("cannot replace " + name);
  const body = items.map((v) => `        <item>${v}</item>`).join("\n");
  return xml.replace(re, `<${tag} name="${name}">\n${body}\n    </${tag}>`);
}

const src = fs.readFileSync(srcPath, "utf8");
const fix = fs.readFileSync(fixPath, "utf8");

const levels = parseItems(fix, "config_autoBrightnessLevels");
const backlight = parseItems(fix, "config_autoBrightnessLcdBacklightValues");
const nits = parseItems(fix, "config_autoBrightnessDisplayValuesNits");

if (backlight.length !== levels.length + 1) {
  throw new Error("backlight length mismatch");
}
if (nits.length !== backlight.length) {
  throw new Error("nits length mismatch");
}

let out = src;
out = replaceArray(out, "config_autoBrightnessLevels", "integer-array", levels);
out = replaceArray(
  out,
  "config_autoBrightnessLcdBacklightValues",
  "integer-array",
  backlight
);
out = replaceArray(out, "config_autoBrightnessDisplayValuesNits", "array", nits);

fs.writeFileSync(srcPath, out);
console.log("patched", srcPath);
