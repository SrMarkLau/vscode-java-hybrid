"""Generate VS Code manifest and runtime translations from the English catalog."""
import json, re
from pathlib import Path

def read(path):
    return json.loads(path.read_text('utf8'))

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n','utf8')

def localize(out, package):
    catalogs={f.stem:read(f) for f in (Path(__file__).resolve().parents[1] / 'i18n').glob('*.json')}
    assert {'en','es','pt-br','ko','zh-cn','zh-tw'} <= catalogs.keys()
    en=catalogs['en']
    for lang, catalog in catalogs.items():
        assert set(catalog)==set(en),lang
        for section,base in en.items():
            entries=catalog[section]
            assert entries.keys()==base.keys(),(lang,section,entries.keys() ^ base.keys())
            for k,value in entries.items():
                assert value.strip() and '\ufffd' not in value,(lang,k)
                for literal in ('java.configuration.runtimes','JavaSE-1.7','module-info.java','JUnit 4'):
                    assert base[k].count(literal)==value.count(literal),(lang,k,literal)
    used=set()
    for file in ('hybrid.js','junit.js'):
        used.update(re.findall(r"v\.l10n\.t\('([^']+)'\)",(out/file).read_text('utf8')))
    assert used==set(en['runtime']),used ^ set(en['runtime'])
    for cmd in package['contributes']['commands']:
        if not cmd['title'].startswith('%'):
            key=cmd['command']
            assert en['manifest'].get(key)==cmd['title'],key
            cmd['title']='%'+key+'%'
    package['l10n']='./l10n'
    (out/'l10n').mkdir()
    originals={}
    for folder in (out,out/'legacy'):
        base=read(folder/'package.nls.json')
        originals.update(base)
        for existing in folder.glob('package.nls.*.json'):
            assert existing.name.split('.')[2] in catalogs,existing
        for lang,d in catalogs.items():
            labels={k:d['commands'][k] for k in base}
            if folder==out:
                labels.update(d['manifest'])
                refs=set(re.findall(r'%([\w.-]+)%',json.dumps(package)))
                assert refs<=labels.keys(),refs-labels.keys()
                write(out/'l10n'/('bundle.l10n.'+lang+'.json'),d['runtime'])
            suffix='' if lang=='en' else '.'+lang
            write(folder/f'package.nls{suffix}.json',labels)
    assert originals==en['commands'],'Review upstream command changes and all locales'
    print(f'{len(catalogs)} locales, {len(used)} runtime messages, {len(originals)} upstream labels verified')
