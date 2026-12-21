"""Build a Magisk zip by grafting the original SystemUI APK signing block.

The phone's platform certificate is not in this repo. Signing the rebuilt
SystemUI with AOSP test keys makes PackageManager throw
"Signature mismatch on system package com.android.systemui" and boot-loops
system_server. Magisk modules that already booted on this device keep the
original APK Sig Block so the shared-user certificate still matches.

This does not produce an apksigner-verified APK. Use build.py --signed when
a ROM builder can sign with the real platform key.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
APK_PATH = "system/system_ext/priv-app/MiuiSystemUI/MiuiSystemUI.apk"
MAGIC = b"APK Sig Block 42"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def find_sig_block(buf):
    mag_off = buf.rfind(MAGIC)
    require(mag_off >= 0, "original APK signing block missing")
    size_off = mag_off - 8
    block_size = int.from_bytes(buf[size_off:size_off + 8], "little")
    block_start = mag_off + 16 - block_size - 8
    return buf[block_start:mag_off + 16]


def find_eocd(buf):
    for i in range(len(buf) - 22, -1, -1):
        if buf[i:i + 4] == b"PK\x05\x06":
            return i
    raise ValueError("EOCD not found")


def graft_original_signature(orig, unsigned, out):
    sig = find_sig_block(orig.read_bytes())
    apk = bytearray(unsigned.read_bytes())
    require(MAGIC not in apk, "unsigned APK already has a signing block")
    with zipfile.ZipFile(unsigned) as z:
        require(z.testzip() is None, "invalid unsigned APK")
        require("classes4.dex" in z.namelist(), "unsigned APK is missing classes4.dex")
    eocd = find_eocd(apk)
    cd_off = int.from_bytes(apk[eocd + 16:eocd + 20], "little")
    apk[eocd + 16:eocd + 20] = (cd_off + len(sig)).to_bytes(4, "little")
    fixed = bytes(apk[:cd_off]) + sig + bytes(apk[cd_off:])
    require(MAGIC in fixed, "failed to insert signing block")
    out.write_bytes(fixed)
    print("orig sig bytes", len(sig))
    print("origsig APK", out, sha(out))
    return out


def write_zip(apk, output):
    base = ROOT / "face_magisk"
    if output.exists():
        output.unlink()
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as z:
        z.write(apk, APK_PATH)
        z.write(HERE / "module.prop", "module.prop")
        for name in (
            "system/product/overlay/RaphaelFaceUnlockSwipe.apk",
            "system/system_ext/priv-app/MiuiSystemUI/oat/.replace",
            "post-fs-data.sh",
        ):
            data = (base / name).read_bytes()
            if name.endswith(".sh"):
                data = data.replace(b"\r\n", b"\n")
            z.writestr(name, data)
    with zipfile.ZipFile(output) as z:
        require(z.testzip() is None, "invalid Magisk zip")
        prop = z.read("module.prop")
        require(b"version=v1.3\n" in prop.replace(b"\r\n", b"\n"), "unexpected module version")
        require(APK_PATH in z.namelist(), "missing SystemUI in zip")
    print(output, sha(output), output.stat().st_size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orig", type=Path, required=True,
                        help="Source MiuiSystemUI.apk that still has the ROM platform signing block")
    parser.add_argument("--unsigned", type=Path, required=True,
                        help="MiuiSystemUI-unsigned.apk from face_swipe/build.py")
    parser.add_argument("--out", type=Path, required=True, help="Existing build output directory")
    parser.add_argument("--copy-to-tree", action="store_true",
                        help="Refresh face_magisk/ with the orig-sig APK and zip")
    args = parser.parse_args()
    require(args.out.is_dir(), "output directory does not exist")
    origsig = args.out / "MiuiSystemUI-origsig.apk"
    graft_original_signature(args.orig, args.unsigned, origsig)
    zip_path = args.out / "raphael_faceunlock_swipe-v1.3.zip"
    write_zip(origsig, zip_path)
    if args.copy_to_tree:
        tree = ROOT / "face_magisk"
        shutil.copy2(origsig, tree.joinpath(*APK_PATH.split("/")))
        shutil.copy2(HERE / "module.prop", tree / "module.prop")
        shutil.copy2(zip_path, tree / "raphael_faceunlock_swipe.zip")
        print("updated", tree)


if __name__ == "__main__":
    main()
