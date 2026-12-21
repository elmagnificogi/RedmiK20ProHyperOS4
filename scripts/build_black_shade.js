const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const repo = "G:/HyperOS/RedmiK20ProHyperOS4";
const work = "G:/HyperOS/_work/theme_shade";
const javaHome = "G:/HyperOS/_work/tools/jdk/jdk-21.0.13.1+2";
const aapt2 = "G:/HyperOS/_work/tools/bt/android-37/android-37.0/aapt2.exe";
const zipalign = "G:/HyperOS/_work/tools/bt/android-37/android-37.0/zipalign.exe";
const apksigner = "G:/HyperOS/_work/tools/bt/android-37/android-37.0/lib/apksigner.jar";
const java = "G:/HyperOS/_work/tools/jdk/jdk-21.0.13.1+2/bin/java.exe";
const javac = "G:/HyperOS/_work/tools/jdk/jdk-21.0.13.1+2/bin/javac.exe";
const androidJar = "G:/HyperOS/_work/tools/plat/android-34/android.jar";
const systemUiApk = "G:/HyperOS/_work/face/MiuiSystemUI.apk";
const pluginApk = "G:/HyperOS/_work/ir_rom/product/app/MIUISystemUIPlugin/MIUISystemUIPlugin.apk";
const key = "G:/HyperOS/_work/fix/security/platform.pk8";
const cert = "G:/HyperOS/_work/fix/security/platform.x509.pem";
const jar = "G:/HyperOS/_work/tools/jdk/jdk-21.0.13.1+2/bin/jar.exe";
const d8 = "G:/HyperOS/_work/tools/bt/android-37/android-37.0/d8.bat";

function run(cmd, args, opts = {}) {
  execFileSync(cmd, args, {
    stdio: "inherit",
    env: { ...process.env, JAVA_HOME: javaHome, PATH: `${javaHome}/bin;${process.env.PATH}` },
    ...opts,
  });
}

function compileOverlay(name, srcDir, targetApk, outApk) {
  const compiled = path.join(work, `${name}-compiled.zip`);
  const unsigned = path.join(work, `${name}-unsigned.apk`);
  const aligned = path.join(work, `${name}-aligned.apk`);
  fs.mkdirSync(work, { recursive: true });
  for (const file of [compiled, unsigned, aligned, outApk, `${outApk}.idsig`]) {
    if (fs.existsSync(file)) fs.unlinkSync(file);
  }
  run(aapt2, ["compile", "--dir", path.join(srcDir, "res"), "-o", compiled]);
  run(aapt2, [
    "link",
    "-o",
    unsigned,
    "--manifest",
    path.join(srcDir, "AndroidManifest.xml"),
    "-I",
    androidJar,
    "-I",
    targetApk,
    "--auto-add-overlay",
    "--no-resource-deduping",
    "--no-resource-removal",
    "--extra-packages",
    targetApk.includes("Plugin") ? "miui.systemui.plugin" : "com.android.systemui",
    compiled,
  ]);
  run(zipalign, ["-p", "-f", "4", unsigned, aligned]);
  run(java, [
    "-jar",
    apksigner,
    "sign",
    "--key",
    key,
    "--cert",
    cert,
    "--out",
    outApk,
    aligned,
  ]);
  run(java, ["-jar", apksigner, "verify", "--print-certs", outApk]);
}

function copyDir(from, to) {
  fs.mkdirSync(to, { recursive: true });
  for (const entry of fs.readdirSync(from, { withFileTypes: true })) {
    const s = path.join(from, entry.name);
    const d = path.join(to, entry.name);
    if (entry.isDirectory()) copyDir(s, d);
    else fs.copyFileSync(s, d);
  }
}

function toUnix(file) {
  const text = fs.readFileSync(file, "utf8").replace(/\r\n/g, "\n");
  fs.writeFileSync(file, text);
}

const systemUiOut = path.join(work, "RaphaelBlackShadeSystemUI.apk");
const pluginOut = path.join(work, "RaphaelBlackShadePlugin.apk");
compileOverlay(
  "systemui",
  path.join(repo, "shade_overlay/systemui"),
  systemUiApk,
  systemUiOut
);
compileOverlay(
  "plugin",
  path.join(repo, "shade_overlay/plugin"),
  pluginApk,
  pluginOut
);

const helperWork = path.join(work, "adaptive");
fs.mkdirSync(helperWork, { recursive: true });
run(javac, [
  "-source",
  "8",
  "-target",
  "8",
  "-bootclasspath",
  androidJar,
  "-d",
  helperWork,
  path.join(repo, "shade_adaptive/AdaptiveShadeProbe.java"),
  path.join(repo, "shade_adaptive/ScreenShadeProbe.java"),
]);
run("cmd.exe", [
  "/c",
  d8,
  "--min-api",
  "26",
  "--output",
  helperWork,
  path.join(helperWork, "AdaptiveShadeProbe.class"),
  path.join(helperWork, "ScreenShadeProbe.class"),
]);
const helperJar = path.join(helperWork, "adaptive_shade.jar");
if (fs.existsSync(helperJar)) fs.unlinkSync(helperJar);
run(jar, ["cf", helperJar, "classes.dex"], { cwd: helperWork });

run("node", [path.join(repo, "scripts/rebuild_sysui_classes3.js")]);
const patchedSystemUi = path.join(work, "sysui_now/rebuild/MiuiSystemUI.apk");

const magiskRoot = path.join(repo, "shade_magisk");
const overlayDir = path.join(magiskRoot, "system/product/overlay");
const sysuiDir = path.join(magiskRoot, "system/system_ext/priv-app/MiuiSystemUI");
const oatDir = path.join(sysuiDir, "oat");
fs.mkdirSync(overlayDir, { recursive: true });
fs.mkdirSync(oatDir, { recursive: true });
fs.copyFileSync(systemUiOut, path.join(overlayDir, "RaphaelBlackShadeSystemUI.apk"));
fs.copyFileSync(pluginOut, path.join(overlayDir, "RaphaelBlackShadePlugin.apk"));
fs.copyFileSync(systemUiOut, path.join(repo, "rom/RaphaelBlackShadeSystemUI.apk"));
fs.copyFileSync(pluginOut, path.join(repo, "rom/RaphaelBlackShadePlugin.apk"));
fs.copyFileSync(patchedSystemUi, path.join(sysuiDir, "MiuiSystemUI.apk"));
fs.writeFileSync(path.join(oatDir, ".replace"), "");
fs.copyFileSync(helperJar, path.join(magiskRoot, "adaptive_shade.jar"));
toUnix(path.join(magiskRoot, "service.sh"));
toUnix(path.join(magiskRoot, "post-fs-data.sh"));
toUnix(path.join(magiskRoot, "customize.sh"));

const zipPath = path.join(repo, "shade_magisk/raphael_black_shade.zip");
const staging = path.join(work, "zipstage");
fs.rmSync(staging, { recursive: true, force: true });
copyDir(magiskRoot, staging);
if (fs.existsSync(path.join(staging, "raphael_black_shade.zip"))) {
  fs.unlinkSync(path.join(staging, "raphael_black_shade.zip"));
}
if (fs.existsSync(zipPath)) fs.unlinkSync(zipPath);
run(jar, ["cfM", zipPath, "module.prop", "customize.sh", "service.sh", "post-fs-data.sh", "adaptive_shade.jar", "system"], { cwd: staging });
const listing = execFileSync(jar, ["tf", zipPath], { encoding: "utf8" });
console.log(listing);
if (listing.includes("\\")) {
  throw new Error("zip still contains backslash paths");
}

const releaseZip = "G:/HyperOS/raphael_black_shade.zip";
fs.copyFileSync(zipPath, releaseZip);
console.log("built", zipPath);
console.log("copied", releaseZip);
