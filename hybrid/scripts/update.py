"""Build a local candidate from a pinned or newest stable Open VSX distribution."""
import argparse, hashlib, json, re, subprocess, tempfile, zipfile
from pathlib import Path
from urllib.parse import urlparse
import sys
scripts = Path(__file__).resolve().parent
src = scripts.parent
parser=argparse.ArgumentParser()
parser.add_argument('--check',action='store_true')
parser.add_argument('--latest',action='store_true')
parser.add_argument('--output',type=Path,default=Path.cwd())
args=parser.parse_args()
out=args.output.resolve()
cache=out/'inputs'
cache.mkdir(parents=True,exist_ok=True)
def get(url,file=None):
    if urlparse(url).hostname not in {'open-vsx.org','repo.maven.apache.org','cdn.azul.com'} or not url.startswith('https://'): raise ValueError(url)
    cmd=['curl.exe','-fsSL','--proto','=https','--retry','2','--max-time','300',url]
    if file: subprocess.run(cmd+['-o',str(file)],check=True)
    else: return subprocess.check_output(cmd).decode()
def obtain(name,url,digest):
    dest=cache/name
    if not dest.exists():
        temp=dest.with_suffix('.part')
        get(url,temp)
        if hashlib.sha256(temp.read_bytes()).hexdigest()!=digest: raise ValueError(name)
        temp.replace(dest)
    if hashlib.sha256(dest.read_bytes()).hexdigest()!=digest: raise ValueError(name)
    return dest
api='https://open-vsx.org/api/'
base=api+'redhat/java/win32-x64/'
pin=json.loads((src/'base.json').read_text('utf8'))
ver,digest=pin['version'],pin['sha256']
revision=pin['revision']
if json.loads((src.parent/'package.json').read_text('utf8'))['version']!=ver:
    raise SystemExit('The Red Hat source version differs from hybrid/base.json.')
if args.latest or args.check:
    from upstream_tags import compare_tags, fetch_tags
    refs=fetch_tags()
    versions=json.loads(get(base+'latest'))['allVersions']
    key=lambda x:tuple(map(int,x.split('.')))
    for v in sorted((x for x in versions if re.fullmatch(r'\d+\.\d+\.\d{1,4}',x)),key=key,reverse=True):
        if key(v)<key(ver): raise SystemExit("The catalog version predates the local base.")
        info=json.loads(get(base+v))
        if info.get('preRelease') is not False: continue
        if info['namespace']!='redhat' or info['name']!='java' or info['version']!=v: raise ValueError(v)
        checksum=get(info['files']['sha256']).split()[0].lower()
        if not re.fullmatch('[a-f0-9]{64}',checksum) or (v==ver and digest!=checksum): raise ValueError('SHA-256')
        ver,digest=v,checksum
        break
    else: raise RuntimeError('No stable version')
    report=dict(current=pin['version'],version=ver,sha256=digest,
        instructions='hybrid/AGENTS.md',**compare_tags(refs,pin['version'],ver))
    (out/'hybrid-sync.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report),flush=True)
    if args.check: sys.exit(0)
    if report['status']!='current': raise SystemExit('Upstream changes detected. See hybrid-sync.json and hybrid/AGENTS.md.')
print('Red Hat / Java Hybrid',ver,flush=True)
modern=obtain(f'modern-{ver}.vsix',base+f'{ver}/file/redhat.java-{ver}@win32-x64.vsix',digest)
pins=[
 ('legacy','redhat','java','1.31.0','7c0615ff21cf6662771b7a0142c45fcbbE21343ece507947e89bed72d64d25c4'.lower()),
 ('vscode-java-test-0.47.0','vscjava','vscode-java-test','0.47.0','0fba1ecd2913f40185a8a91c0e5f342418b67dbe0516d813e0ae6b514c1fff99'),
 ('vscode-java-debug-0.60.1','vscjava','vscode-java-debug','0.60.1','358acd8d7fc78bbaeb0149098ebd312aa6b39a60b7fa4ead20f3b2f8d4b826b2')]
maven='https://repo.maven.apache.org/maven2/'
obtain('junit-4.13.2.jar',maven+'junit/junit/4.13.2/junit-4.13.2.jar','8e495b634469d64fb8acfa3495a065cbacc8a0fff55ce1e31007be4c16dc57d3')
obtain('hamcrest-core-1.3.jar',maven+'org/hamcrest/hamcrest-core/1.3/hamcrest-core-1.3.jar','66fdef91e9739348df7a096aa384a5685f4e875584cce89386a7a47251c4d8e9')
obtain('jdk7.zip','https://cdn.azul.com/zulu/bin/zulu7.56.0.11-ca-jdk7.0.352-win_x64.zip','a0255d1e29d4ab9d685b698217d9adca6a29b2e493608d4e73feda84e7759085')
for file,ns,name,v,sha in pins:
    obtain(file+'.vsix',api+f'{ns}/{name}/{v}/file/{ns}.{name}-{v}.vsix',sha)
if not (src.parent/'node_modules/typescript/bin/tsc').is_file():
    subprocess.run(['npm.cmd','ci','--ignore-scripts','--no-audit','--no-fund'],cwd=src.parent,check=True)
unit = src / 'tests/unit'
subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', unit], check=True)
subprocess.run(['node', unit / 'client.js'], check=True)
with tempfile.TemporaryDirectory(dir=out) as td:
    work=Path(td)
    with zipfile.ZipFile(modern) as z:z.extractall(work/'modern')
    subprocess.run([sys.executable,scripts/'build.py',ver,cache],cwd=work,check=True)
    pkg=next(work.glob('*.vsix'))
    with zipfile.ZipFile(pkg) as z:
        from xml.etree import ElementTree as ET
        manifest=ET.fromstring(z.read('extension.vsixmanifest'))
        identity=manifest.find('.//{*}Identity')
        asset=manifest.find(".//{*}Asset[@Type='Microsoft.VisualStudio.Services.Content.Changelog']")
        if asset is None or asset.get('Path')!='extension/changelog.md':
            raise ValueError('Missing VS Code changelog asset')
        history=z.read(asset.get('Path'))
        original=(work/'modern/extension/changelog.md').read_bytes()
        if not original or not history.endswith(original) or history.count(original) != 1:
            raise ValueError('Incomplete Java Hybrid or Red Hat changelog')
        pkgmeta=json.loads(z.read('extension/package.json'))
        if (identity.get('Version'),pkgmeta['version'],pkg.name)!=(ver,ver,f'java-hybrid-{ver}-r{revision}-win32-x64.vsix'):
            raise ValueError('Package version mismatch')
        bad=z.testzip()
        if bad:raise ValueError(bad)
        for f in ['extension/legacy/dist/extension.js','extension/dist/extension.js','extension/junit.js']:z.getinfo(f)
    subprocess.run([sys.executable,src/'tests/integration/test_locales.py',pkg],check=True)
    checksum=hashlib.sha256(pkg.read_bytes()).hexdigest()
    target=out/pkg.name
    pkg.replace(target)
    target.with_suffix('.sha256').write_text(checksum+'  '+target.name+'\n')
    print(target,checksum)
