#!/usr/bin/env python3
"""Bundle the audited, repo-pinned module into an exact upstream revision."""
import argparse, base64, hashlib, os, re, subprocess, tempfile, textwrap
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('checkout',type=Path)
p.add_argument('revision')
p.add_argument('bundle',type=Path)
p.add_argument('--upstream-version',required=True)
a=p.parse_args()
root=Path(__file__).resolve().parent
def git(*args):
    return subprocess.check_output(['git','-C',a.checkout,*args],text=True).strip()
if git('rev-parse','HEAD') != a.revision or git('status','--porcelain','--untracked-files=no'):
    raise SystemExit('Expected exact clean upstream revision')
bundle=a.bundle.read_bytes()
if not 10000 < len(bundle) < 2000000 or b'RequestYandexVoice' not in bundle or b'node:crypto' in bundle:
    raise SystemExit('Invalid embedded voice bundle')
patches=[str(root/'patches'/name) for name in (
    'cobalt-yandex-voice-bridge.patch','cobalt-yandex-bundled-module.patch','cobalt-yandex-separate-app.patch',
    'cobalt-android-clear-mp3.patch',
    'cobalt-yandex-native-player.patch')]
# Later patches intentionally build on the earlier Mojo and Android integration.
# First validate the entire sequence without changing the working tree or real index.
with tempfile.TemporaryDirectory(prefix='cobalt-voice-index-') as index_dir:
    env = dict(os.environ, GIT_INDEX_FILE=str(Path(index_dir) / 'index'))
    subprocess.run(['git', '-C', a.checkout, 'read-tree', 'HEAD'], env=env, check=True)
    for patch in patches:
        subprocess.run(['git', '-C', a.checkout, 'apply', '--cached', '--recount', patch],
                       env=env, check=True)
for patch in patches:
    subprocess.run(['git', '-C', a.checkout, 'apply', '--recount', patch], check=True)
header=a.checkout/'third_party/blink/renderer/core/dom/cobalt_bundled_tizentube.h'
lines=textwrap.wrap(base64.b64encode(bundle).decode('ascii'),100)
header.write_text('#ifndef THIRD_PARTY_BLINK_RENDERER_CORE_DOM_COBALT_BUNDLED_TIZENTUBE_H_\n'
                  '#define THIRD_PARTY_BLINK_RENDERER_CORE_DOM_COBALT_BUNDLED_TIZENTUBE_H_\n'
                  'namespace blink {\ninline constexpr char kCobaltBundledTizenTube[] =\n'
                  + ''.join('  "'+l+'"\n' for l in lines) + ';\n}\n#endif\n')
def edit(path, old, new):
    file=a.checkout/path
    s=file.read_text()
    if s.count(old)!=1:
        raise SystemExit(f'Expected exactly one occurrence in {path}')
    file.write_text(s.replace(old,new))
version = re.fullmatch(r'v([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})', a.upstream_version)
if version is None:
    raise SystemExit('Invalid upstream version')
major, minor, patch = (int(piece) for piece in version.groups())
build = a.checkout/'cobalt/android/BUILD.gn'
gn = build.read_text()
for key, value in (('version_name', f'{major}.{minor}.{patch}'),
                   ('version_code', str(major * 1000000 + minor * 1000 + patch))):
    gn, count = re.subn(rf'(?m)^([ \t]*{key}[ \t]*=[ \t]*)"[^"\r\n]+"',
                       lambda m: f'{m.group(1)}"{value}"', gn)
    if count != 1:
        raise SystemExit(f'Expected exactly one {key} in APK target')
build.write_text(gn)
edit('cobalt/android/BUILD.gn','io.igorch.cobalt.voicepreview','io.igorch.cobalt.voice')
edit('cobalt/android/BUILD.gn','../../../../.android/debug.keystore','//out/voice-ci-signing/debug.keystore')
manifest='cobalt/shell/android/shell_apk/AndroidManifest.xml.jinja2'
edit(manifest,'Cobalt Voice Preview','TizenTube Cobalt Voice')
edit(manifest,'android:debuggable="true"','android:debuggable="false"')
edit(manifest,'<profileable android:shell="true" android:enabled="true" />','')
print('Pinned module SHA-256:',hashlib.sha256(bundle).hexdigest())
