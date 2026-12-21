const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const origApk = "G:/HyperOS/_work/theme_shade/sysui_now/MiuiSystemUI.apk";
const builtApk = "G:/HyperOS/_work/theme_shade/sysui_now/MiuiSystemUI.built.apk";
const workDir = "G:/HyperOS/_work/theme_shade/sysui_now/rebuild";
const unsignedApk = path.join(workDir, "MiuiSystemUI.unsigned.apk");
const alignedApk = path.join(workDir, "MiuiSystemUI.aligned.apk");
const outApk = path.join(workDir, "MiuiSystemUI.apk");
const seven = "C:/Program Files/7-Zip/7z.exe";
const zipalign = "G:/HyperOS/_work/tools/bt/android-37/android-37.0/zipalign.exe";

function findSigBlock(buf) {
  const mag = Buffer.from("APK Sig Block 42");
  const magOff = buf.lastIndexOf(mag);
  if (magOff < 0) return null;
  const sizeOff = magOff - 8;
  const blockSize = Number(buf.readBigUInt64LE(sizeOff));
  const blockStart = magOff + 16 - blockSize - 8;
  const blockEnd = magOff + 16;
  return { blockStart, blockEnd, bytes: buf.subarray(blockStart, blockEnd) };
}

function findEocd(buf) {
  for (let i = buf.length - 22; i >= 0; i--) {
    if (buf[i] === 0x50 && buf[i + 1] === 0x4b && buf[i + 2] === 0x05 && buf[i + 3] === 0x06) {
      return i;
    }
  }
  throw new Error("EOCD not found");
}

function insertSigBlock(apkBuf, sigBytes) {
  const eocd = findEocd(apkBuf);
  const cdSize = apkBuf.readUInt32LE(eocd + 12);
  const cdOff = apkBuf.readUInt32LE(eocd + 16);
  const before = apkBuf.subarray(0, cdOff);
  const cd = apkBuf.subarray(cdOff, cdOff + cdSize);
  const eocdBuf = Buffer.from(apkBuf.subarray(eocd));
  const newCdOff = cdOff + sigBytes.length;
  eocdBuf.writeUInt32LE(newCdOff, 16);
  return Buffer.concat([before, sigBytes, cd, eocdBuf]);
}

fs.mkdirSync(workDir, { recursive: true });
fs.copyFileSync(origApk, unsignedApk);
const origBuf = fs.readFileSync(origApk);
const origSig = findSigBlock(origBuf);
if (!origSig) throw new Error("original APK signing block missing");

execFileSync(seven, ["e", "-y", `-o${workDir}`, builtApk, "classes3.dex"], { stdio: "inherit" });
execFileSync(seven, ["d", "-tzip", unsignedApk, "classes3.dex"], { stdio: "inherit" });
execFileSync(seven, ["a", "-tzip", "-mx0", unsignedApk, "classes3.dex"], {
  cwd: workDir,
  stdio: "inherit",
});

if (fs.existsSync(alignedApk)) fs.unlinkSync(alignedApk);
execFileSync(zipalign, ["-p", "-f", "4", unsignedApk, alignedApk], { stdio: "inherit" });

let alignedBuf = fs.readFileSync(alignedApk);
if (!findSigBlock(alignedBuf)) {
  alignedBuf = insertSigBlock(alignedBuf, origSig.bytes);
}
fs.writeFileSync(outApk, alignedBuf);
const finalSig = findSigBlock(fs.readFileSync(outApk));
console.log("final size", fs.statSync(outApk).size);
console.log("final sig", finalSig ? finalSig.bytes.length : "MISSING");
