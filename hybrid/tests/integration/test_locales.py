"""Verify the catalog contents in a built VSIX without launching VS Code."""
import json
from pathlib import Path
from sys import argv
from zipfile import ZipFile
from xml.etree import ElementTree
import sys

src = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(src / 'scripts'))
from changelog import render

pin = json.loads((src/'base.json').read_text('utf8'))
version, revision = pin['version'], pin['revision']
name = f'Java Hybrid - {version} - r{revision}'
with ZipFile(argv[1]) as package:
    def read(member):
        return json.loads(package.read('extension/' + member))
    metadata = read('package.json')
    manifest = ElementTree.fromstring(package.read('extension.vsixmanifest'))
    assert manifest.find('.//{*}DisplayName').text == name == metadata['displayName']
    assert manifest.find('.//{*}Identity').get('Version') == version == metadata['version']
    assert metadata['hybridRevision'] == revision
    assert metadata['publisher'] + '.' + metadata['name'] == 'redhat.java'
    prefix = render(f'{version}-r{revision}', b'')
    assert package.read('extension/changelog.md').startswith(prefix)
    assert b'<summary>' not in prefix and b'<details>' not in prefix
    print('Verified single English changelog')
    assert all(c['title'].startswith('%') for c in metadata['contributes']['commands'])
    for catalog in sorted((src/'i18n').glob('*.json')):
        lang = catalog.stem
        translations = json.loads(catalog.read_text('utf8'))
        suffix = '' if lang == 'en' else '.' + lang
        for prefix in ['', 'legacy/']:
            keys = read(prefix+'package.nls.json')
            localized = read(prefix+'package.nls'+suffix+'.json')
            expected = translations['commands'] | translations['manifest']
            assert localized == {k: expected[k] for k in keys}, (lang, prefix)
        assert read(f'l10n/bundle.l10n.{lang}.json') == translations['runtime']
        print(lang, 'OK')
