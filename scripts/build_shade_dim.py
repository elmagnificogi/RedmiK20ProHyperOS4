"""Build only the two shade blend arrays for the existing raphael_a_black_shade module."""
from pathlib import Path
import argparse
import hashlib
import secrets
import shutil
import subprocess
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'shade_overlay/dim'
OUT = ROOT / 'shade_magisk/system/product/overlay/RaphaelShadeDim.apk'
WORK = ROOT / '_work/shade_dim'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jdk', type=Path, required=True)
    p.add_argument('--build-tools', type=Path, required=True)
    p.add_argument('--android-jar', type=Path, required=True)
    args = p.parse_args()
    bt = args.build_tools.resolve()
    jdk = args.jdk.resolve() / 'bin'
    aapt, align = bt / 'aapt2.exe', bt / 'zipalign.exe'
    signer = [jdk / 'java.exe', '-jar', bt / 'lib/apksigner.jar']
    WORK.mkdir(parents=True, exist_ok=True)
    res = ET.parse(SOURCE / 'res/values/arrays.xml').getroot()
    if len(res) != 4 or {a.get('name') for a in res} != {
            'shade_blend_colors', 'shade_blend_colors_bionics',
            'window_background_blend_colors', 'window_background_blend_colors_bionics'}:
        raise ValueError('Only shade and modal window blend arrays should be changed')
    for array in res:
        if array.tag != 'array' or len(array) != 2 or array[1].text != '3':
            raise ValueError('Expected one color and one source-over blend mode')
        color = array[0].text
        if not (len(color) == 9 and color.startswith('#') and color.endswith('000000')
                and 0 < int(color[1:3], 16) <= 0x40):
            raise ValueError('Use translucent black at up to 25% opacity')

    # This identity is only for the separate, resource-only APK. Keep it out of Git.
    keystore = WORK / 'shade-dim.p12'
    password = WORK / 'shade-dim.pass'
    if not keystore.exists() and not password.exists():
        with password.open('x', encoding='ascii') as f:
            f.write(secrets.token_urlsafe(32))
        subprocess.run([jdk / 'keytool.exe', '-genkeypair', '-noprompt', '-keystore',
                        keystore, '-storetype', 'PKCS12', '-storepass:file', password,
                        '-alias', 'shadedim', '-keyalg', 'RSA', '-keysize', '3072',
                        '-validity', '10000', '-dname', 'CN=Raphael Shade Dim Resources'], check=True)
    if not (keystore.is_file() and password.is_file()):
        raise FileNotFoundError('Restore the original local shade-dim signing files in _work/shade_dim')
    reszip, raw, aligned, apk = (WORK / f for f in
        ('compiled.zip', 'unsigned.apk', 'aligned.apk', 'RaphaelShadeDim.apk'))
    subprocess.run([aapt, 'compile', '--dir', SOURCE / 'res', '-o', reszip], check=True)
    subprocess.run([aapt, 'link', '-o', raw, '-I', args.android_jar, '--manifest',
                    SOURCE / 'AndroidManifest.xml', '--no-resource-deduping',
                    '--no-resource-removal', reszip], check=True)
    subprocess.run([align, '-f', '-p', '4', raw, aligned], check=True)
    subprocess.run(signer + ['sign', '--ks', keystore, '--ks-key-alias', 'shadedim',
                   '--ks-pass', 'file:' + str(password), '--v4-signing-enabled', 'false',
                   '--out', apk, aligned], check=True)
    subprocess.run(signer + ['verify', '--verbose', '--print-certs', apk], check=True)
    subprocess.run([align, '-c', '-p', '4', apk], check=True)
    with zipfile.ZipFile(apk) as z:
        metadata = {'META-INF/SHADEDIM.SF', 'META-INF/SHADEDIM.RSA', 'META-INF/MANIFEST.MF'}
        if z.testzip() or set(z.namelist()) - metadata != {'AndroidManifest.xml', 'resources.arsc'}:
            raise ValueError('The overlay must contain only resources and its manifest')
    subprocess.run([aapt, 'dump', 'resources', apk], check=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(apk, OUT)
    print(OUT, hashlib.sha256(OUT.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
