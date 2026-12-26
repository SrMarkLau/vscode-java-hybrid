"""Build both extension hosts from TypeScript without editing Webpack output."""
from pathlib import Path
import shutil
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
HYBRID = HERE.parent
ROOT = HYBRID.parent
LEGACY = '2750483ee9f9bb7768bce8388d1eb27341317ec1'
UPSTREAM = 'https://github.com/redhat-developer/vscode-java.git'


def run(cwd, *args):
    subprocess.run(args, cwd=cwd, check=True)


def prepare_legacy(cache):
    repo = cache.parent / 'upstream-old'
    if not (repo / '.git').is_dir():
        repo = cache / 'sources/vscode-java'
        repo.mkdir(parents=True, exist_ok=True)
        run(repo, 'git', 'init', '-q')
    if subprocess.run(['git', '-C', repo, 'cat-file', '-e', LEGACY], stderr=subprocess.DEVNULL).returncode:
        run(repo, 'git', 'fetch', '--depth=1', UPSTREAM, LEGACY)
    archive = Path('legacy-source.zip').resolve()
    run(repo, 'git', 'archive', '--format=zip', '-o', archive, LEGACY)
    dest = Path('legacy-source').resolve()
    with zipfile.ZipFile(archive) as source:
        source.extractall(dest)
    # Normalize the upstream CRLF file for the LF patch in a disposable tree.
    plugin = dest / 'src/plugin.ts'
    plugin.write_bytes(plugin.read_bytes().replace(b'\r\n', b'\n'))
    run(dest, 'git', 'init', '-q')
    run(dest, 'git', '-c', 'core.autocrlf=false', 'apply', HYBRID / 'patches/vscode-java-legacy.patch')
    (dest / 'src/hybrid').mkdir()
    shutil.copy(ROOT / 'src/hybrid/bundleResolver.ts', dest / 'src/hybrid')
    run(dest, 'npm.cmd', 'ci', '--ignore-scripts', '--no-audit', '--no-fund', '--prefer-offline')
    return dest


def build_clients(out, cache):
    for source, target in [(prepare_legacy(cache), out / 'legacy'), (ROOT, out)]:
        dist = (target / 'dist').resolve()
        # Retain the official webviews, but discard every prebuilt host chunk.
        for file in dist.glob('*extension.js*'):
            file.unlink()
        run(source, 'node', HERE / 'compile-client.cjs', dist)
        client = dist / 'extension.js'
        if not client.is_file() or b'routes.json' not in client.read_bytes():
            raise RuntimeError('Missing source-built hybrid client')
        run(source, 'node', '--check', client)
    for name in ('hybrid.js', 'detect.js', 'junit.js'):
        shutil.copy(ROOT / 'out/hybrid' / name, out)
