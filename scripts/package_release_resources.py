"""Package the raphael release from an explicit allowlist. No SystemUI APK or local keys."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = 'system/product/overlay/'
DIM = 'RaphaelShadeDim.apk'
SHADE = ('RaphaelBlackShadeSystemUI.apk', 'RaphaelBlackShadePlugin.apk', DIM)
FACE = 'RaphaelFaceUnlockSwipe.apk'
LOG_ZIP = 'raphael_log_mitigations.zip'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def source(path):
    return (ROOT / path).read_bytes().replace(b'\r\n', b'\n')


def archive(output, entries):
    with ZipFile(output, 'x') as z:
        for path, data in sorted(entries.items()):
            info = ZipInfo(path)
            info.create_system = 3
            info.external_attr = (0o100755 if path.endswith('.sh') else 0o100644) << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(output) as z:
        require(z.testzip() is None and z.namelist() == sorted(entries), output)
        for path, data in entries.items():
            require(z.read(path) == data, path)


def resource_module(out, module_id, title, description, overlays):
    # New IDs keep the older SystemUI-based modules from being silently replaced.
    prop = (f'id={module_id}\nname=Raphael HyperOS4 {title}\nversion=v1.0\n'
            f'versionCode=1\nauthor=local\ndescription={description}\n')
    entries = {'module.prop': prop.encode()}
    entries.update({OVERLAY + name: data for name, data in overlays.items()})
    archive(out / (module_id + '.zip'), entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java', required=True, type=Path)
    parser.add_argument('--apksigner-jar', required=True, type=Path)
    parser.add_argument('--out', type=Path, required=True, help='New output directory')
    args = parser.parse_args()
    require(not args.out.exists(), 'Choose a new release directory')
    apks = {}
    for name in (*SHADE, FACE):
        folder = 'face_magisk' if name == FACE else 'shade_magisk'
        path = ROOT / folder / OVERLAY / name
        subprocess.run([args.java, '-jar', args.apksigner_jar, 'verify', path], check=True)
        data = path.read_bytes()
        with ZipFile(BytesIO(data)) as apk:
            resources = [p for p in apk.namelist() if not p.startswith('META-INF/')]
            require(sorted(resources) == ['AndroidManifest.xml', 'resources.arsc']
                    and apk.testzip() is None, name)
        apks[name] = data

    logs = (ROOT / 'log_mitigations' / LOG_ZIP).read_bytes()
    with ZipFile(BytesIO(logs)) as z:
        require(sorted(z.namelist()) == ['module.prop', 'post-fs-data.sh', 'service.sh'], LOG_ZIP)
        for path in z.namelist():
            require(z.read(path) == source('log_mitigations/' + path), path)

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        (out / LOG_ZIP).write_bytes(logs)
        resource_module(out, 'raphael_black_shade_resources', 'Shade resources',
                        'Black tiles, regular notification type and 15% shade dim. '
                        'Do not combine with the old shade module or dim-only package.',
                        {name: apks[name] for name in SHADE})
        resource_module(out, 'raphael_shade_dim', 'Shade dim only',
                        'Add 15% shade dim to the original v1.9 shade. Skip if already included.',
                        {DIM: apks[DIM]})
        resource_module(out, 'raphael_face_wake_resources', 'Face wake resources',
                        'Clear the ordinary face wake trigger array only. '
                        'Does not enforce swipe-only authentication.', {FACE: apks[FACE]})

        # This is a source tree, deliberately without module.prop at the ZIP root.
        src = {'face_swipe/' + f: source('face_swipe/' + f) for f in (
            'README.md', 'SwipeFaceGate.java', 'SwipeFaceGateTest.java',
            'build.py', 'package_magisk.py', 'test.py', 'module.prop')}
        src['face_magisk/' + OVERLAY + FACE] = apks[FACE]
        for f in ('post-fs-data.sh', 'system/system_ext/priv-app/MiuiSystemUI/oat/.replace'):
            src['face_magisk/' + f] = source('face_magisk/' + f)
        require(b'version=v1.3\n' in src['face_swipe/module.prop'], 'Unexpected candidate version')
        archive(out / 'raphael_face_swipe-v1.3-source.zip', src)
        sums = ''.join(f'{sha256(f.read_bytes()).hexdigest()}  {f.name}\n'
                       for f in sorted(out.glob('*.zip')))
        (out / 'SHA256SUMS.txt').write_bytes(sums.encode('ascii'))
        args.out.mkdir(parents=True)
        for f in out.iterdir():
            (args.out / f.name).write_bytes(f.read_bytes())
        print(sums, end='')


if __name__ == '__main__':
    main()
