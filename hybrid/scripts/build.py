import json,zipfile,hashlib,shutil,mimetypes
from changelog import render
from pathlib import Path
import sys
from localize import localize
version,cache=sys.argv[1:]
HYBRID = Path(__file__).resolve().parents[1]
pin=json.loads((HYBRID / 'base.json').read_text('utf8'))
assert version==pin['version'] and type(pin['revision']) is int and pin['revision']>0
revision=pin['revision']
if not __debug__:raise RuntimeError('Run with checks enabled')
base=Path('modern/extension')
assert hashlib.sha256(Path(cache,'legacy.vsix').read_bytes()).hexdigest()=='7c0615ff21cf6662771b7a0142c45fcbbE21343ece507947e89bed72d64d25c4'.lower()
with zipfile.ZipFile(Path(cache,'legacy.vsix')) as z: z.extractall('old')
out=Path('stage/extension')
shutil.copytree(base,out,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.vsixmanifest'))
shutil.copytree('old/extension',out/'legacy',dirs_exist_ok=True)
from backends import build
build(out,cache)
from clients import build_clients
build_clients(out, Path(cache))
p=json.loads((base/'package.json').read_text('utf8'))
assert p['version']==version and p['publisher']=='redhat' and p['name']=='java'
assert p['main']=='./dist/extension' and (base/'dist/extension.js').is_file()
assert any((base/'server/plugins').glob('org.eclipse.jdt.ls.core_*.jar'))
assert not any(x['command'].startswith('javaHybrid.') for x in p['contributes']['commands'])
p.pop('__metadata',None)
p.update(main='./hybrid.js',displayName=f'Java Hybrid - {version} - r{revision}',description='%hybrid.description%',hybridRevision=revision)
p['activationEvents'].append('onCommand:javaHybrid.select')
p['contributes']['commands'].append(dict(command='javaHybrid.select',title='%hybrid.select%'))
p['contributes']['commands'].append(dict(command='javaHybrid.junit4',title='%hybrid.junit%'))
for s in p['contributes']['configuration']:
    runtime=s.get('properties',{}).get('java.configuration.runtimes')
    if runtime and 'JavaSE-1.7' not in runtime['items']['properties']['name']['enum']: runtime['items']['properties']['name']['enum'].insert(0,'JavaSE-1.7')
p['contributes']['configuration'].append(dict(title='Java Hybrid',properties={'javaHybrid.mode':dict(type='string',enum=['auto','legacy','modern'],default='auto',scope='window',description='%hybrid.mode%')}))
assert any('JavaSE-1.7' in str(section.get('properties',{}).get('java.configuration.runtimes','')) for section in p['contributes']['configuration'])
localize(out,p)
(out/'package.json').write_text(json.dumps(p,indent=2),'utf8')
manifest=(base/'.vsixmanifest' if (base/'.vsixmanifest').exists() else Path('modern/extension.vsixmanifest')).read_text('utf8').replace('Language Support for Java(TM) by Red Hat',p['displayName'])
assert f'Version="{version}"' in manifest and 'TargetPlatform="win32-x64"' in manifest
assert p['displayName'] in manifest
history=render(f'{version}-r{revision}',(base/'changelog.md').read_bytes())
(out/'changelog.md').write_bytes(history)
readme = (HYBRID.parent / 'README.md').read_text('utf8')
repo = f'https://github.com/SrMarkLau/vscode-java-hybrid/blob/hybrid-v{version}-r{revision}/'
for directory in ('hybrid', 'hybrid/patches', 'hybrid/scripts'):
    readme = readme.replace(f']({directory})', '](' + repo.replace('/blob/', '/tree/') + directory + ')')
for path in ('hybrid/', 'LICENSE', 'README.redhat.md'):
    readme = readme.replace('](' + path, '](' + repo + path)
(out/'readme.md').write_bytes(readme.encode('utf8'))
types={'.vsixmanifest':'text/xml'}
with zipfile.ZipFile(f'java-hybrid-{version}-r{revision}-win32-x64.vsix','w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    z.writestr('extension.vsixmanifest',manifest)
    for f in sorted(out.rglob('*')):
        if not f.is_file(): continue
        z.write(f,f.relative_to('stage').as_posix())
        if f.suffix: types[f.suffix]=mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
    z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'+''.join(f'<Default Extension="{k}" ContentType="{v}"/>' for k,v in types.items())+'</Types>')
