"""Build a resource-only Magisk module for the stock status bar battery line."""
from pathlib import Path
import argparse
import hashlib
import secrets
import subprocess
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'shade_overlay/battery_line'
OUT = ROOT / '_work/battery_line/raphael_battery_line.zip'
WORK = ROOT / '_work/battery_line'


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
    dim = ET.parse(SOURCE / 'res/values/dimens.xml').getroot()
    if len(dim) != 1 or dim[0].tag != 'dimen' or dim[0].get('name') != 'battery_line_height' or dim[0].text != '8px':
        raise ValueError('Unexpected battery line override')
    drawable = ET.parse(SOURCE / 'res/drawable/battery_indicator.xml').getroot()
    attr = '{http://schemas.android.com/apk/res/android}'
    if (drawable.tag != 'clip' or drawable.get(attr+'clipOrientation') != 'horizontal'
            or drawable.find('inset').get(attr+'insetTop') != '4px'
            or drawable.find('inset/color') is None):
        raise ValueError('Expected a horizontal battery clip with a 4px top inset')
    # This identity is only for the separate, resource-only APK. Keep it out of Git.
    keystore = WORK / 'battery-line.p12'
    password = WORK / 'battery-line.pass'
    if not keystore.exists() and not password.exists():
        with password.open('x', encoding='ascii') as f:
            f.write(secrets.token_urlsafe(32))
        subprocess.run([jdk / 'keytool.exe', '-genkeypair', '-noprompt', '-keystore',
                        keystore, '-storetype', 'PKCS12', '-storepass:file', password,
                        '-alias', 'shadedim', '-keyalg', 'RSA', '-keysize', '3072',
                        '-validity', '10000', '-dname', 'CN=Raphael Battery Line Resources'], check=True)
    if not (keystore.is_file() and password.is_file()):
        raise FileNotFoundError('Restore the original local battery-line signing files in _work/battery_line')
    reszip, raw, aligned, apk = (WORK / f for f in
        ('compiled.zip', 'unsigned.apk', 'aligned.apk', 'RaphaelBatteryLine.apk'))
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
        if z.testzip() or set(z.namelist()) - metadata != {'AndroidManifest.xml', 'resources.arsc', 'res/drawable/battery_indicator.xml'}:
            raise ValueError('The overlay must contain only resources and its manifest')
    subprocess.run([aapt, 'dump', 'resources', apk], check=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(apk, 'system/product/overlay/RaphaelBatteryLine.apk')
        z.writestr('module.prop', (SOURCE / 'module.prop').read_text())
    with zipfile.ZipFile(OUT) as z:
        if z.testzip():
            raise ValueError('Bad module CRC')
    print(OUT, hashlib.sha256(OUT.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
