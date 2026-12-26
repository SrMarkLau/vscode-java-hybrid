"""Build the two OSGi bundles from pinned sources against the oldest supported JDT."""
import json, os, shutil, subprocess, zipfile
from pathlib import Path

HYBRID = Path(__file__).resolve().parents[1]
SOURCES = {
    'java-debug': ('microsoft/java-debug', 'ad0df739f5fd3eb5f7c63296cd85b0d3e59ff0df',
                   ['com.microsoft.java.debug.core', 'com.microsoft.java.debug.plugin','LICENSE.txt','ThirdPartyNotices.txt']),
    'vscode-java-test': ('microsoft/vscode-java-test', '4ad2329340000a9e94251cbed1e4fadfbc97d62e',
                         ['java-extension/com.microsoft.java.test.plugin','LICENSE.txt','ThirdPartyNotices.txt']),
    'eclipse-junit': ('eclipse-jdt/eclipse.jdt.ui','8903f4da997dd22508c09a90c4adc1330a6a957d',
                      ['org.eclipse.jdt.junit.runtime','org.eclipse.jdt.junit4.runtime','LICENSE','NOTICE'])
}

def checkout(name, cache):
    repo,commit,paths=SOURCES[name]
    local=cache.parent/name
    if not (local/'.git').exists():
        local=cache/'sources'/name
        if not (local/'.git').exists():
            subprocess.run(['git','init','-q',local],check=True)
        if subprocess.run(['git','-C',local,'cat-file','-e',commit],stderr=subprocess.DEVNULL).returncode:
            subprocess.run(['git','-C',local,'fetch','--depth=1','https://github.com/'+repo+'.git',commit],check=True)
    archive=Path(name+'.zip')
    subprocess.run(['git','-C',local,'archive','--format=zip','-o',archive.resolve(),commit,'--',*paths],check=True)
    dest=Path('sources')/name
    with zipfile.ZipFile(archive) as z: z.extractall(dest)
    patch=HYBRID/'patches'/(name+'.patch')
    subprocess.run(['git','init','-q',dest],check=True)
    subprocess.run(['git','-C',dest,'-c','core.autocrlf=false','apply','--ignore-space-change',patch],check=True)
    return dest

def compile_java(exe, name, roots, jars, options):
    output=Path('classes')/name
    output.mkdir(parents=True)
    files=sorted(f for root in roots for f in root.rglob('*.java'))
    args=Path(name+'.args')
    args.write_text('-classpath "'+';'.join(f.as_posix() for f in jars)+'"\n' +
                    '\n'.join('"'+f.as_posix()+'"' for f in files),encoding='utf8')
    subprocess.run([exe,'-encoding','UTF-8','-proc:none','-g',*options,'-d',output,'@'+str(args)],check=True)
    for root in roots:
        for f in root.rglob('*.properties'):
            target=output/f.relative_to(root)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy(f,target)
    print(name, len(files), 'sources compiled',flush=True)
    return output

def pack(path, files, manifest='Manifest-Version: 1.0'):
    # OSGi manifests consist of UTF-8 headers folded at 72 bytes.
    lines=[]
    for line in manifest.strip().splitlines():
        assert line.isascii()
        while len(line)>70:
            lines.append(line[:70])
            line=' '+line[70:]
        lines.append(line)
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('META-INF/MANIFEST.MF','\r\n'.join(lines)+'\r\n\r\n')
        for f,n in files:
            z.write(f,n)

def tree(folder):
    return [(f,f.relative_to(folder).as_posix()) for f in sorted(folder.rglob('*')) if f.is_file()]

def build(out, cache):
    cache=Path(cache)
    dest=out/'backends'
    dest.mkdir()
    roots={n:checkout(n,cache) for n in SOURCES}
    for n,root in roots.items():
        docs=dest/'licenses'/n
        docs.mkdir(parents=True)
        for f in SOURCES[n][2][-2:]: shutil.copy(root/f,docs)
    # Distribute the exact source used to build our local bundles, including the runner.
    with zipfile.ZipFile(dest/'sources.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f,n in tree(Path('sources')):
            if '.git' not in f.parts and not n.endswith('.jar'): z.write(f,n)
    inputs={}
    for kind,ver in [('debug','0.60.1'),('test','0.47.0')]:
        with zipfile.ZipFile(cache/f'vscode-java-{kind}-{ver}.vsix') as z:
            meta=json.loads(z.read('extension/package.json'))
            assert meta['version']==ver
            files=meta['contributes']['javaExtensions']
            for f in files:
                path='extension/'+f.removeprefix('./')
                assert path.startswith('extension/server/') and '..' not in path
                z.extract(path,'client-'+kind)
            inputs[kind]=[Path('client-'+kind)/'extension'/x for x in files]
            for doc in ['LICENSE.txt','ThirdPartyNotices.txt']:
                (dest/'licenses'/('vscode-java-'+kind+'-'+doc)).write_bytes(z.read('extension/'+doc))
    with zipfile.ZipFile(inputs['debug'][0]) as z:
        for name in ('commons-io-2.19.0.jar','reactive-streams-1.0.4.jar','rxjava-2.2.21.jar'):
            z.extract('lib/'+name,'deps')
    deps=sorted(Path('deps/lib').glob('*.jar'))
    libs=out/'legacy/server/plugins'
    jdt=sorted(libs.glob('*.jar'))
    with zipfile.ZipFile(next(libs.glob('org.eclipse.jdt.debug_*.jar'))) as z:
        for name in z.namelist():
            if name.endswith('.jar'):jdt.append(Path(z.extract(name,'nested')))
    support=[f for f in inputs['test'] if not f.name.startswith('com.microsoft.')]
    for f in support: shutil.copy(f,dest)
    jdk=os.environ.get('HYBRID_JDK21') or os.environ.get('JAVA_HOME')
    javac=Path(jdk)/'bin/javac.exe' if jdk else shutil.which('javac')
    if not javac: raise RuntimeError('Set HYBRID_JDK21 to a JDK 21 installation')
    debug=roots['java-debug']/'com.microsoft.java.debug.plugin'
    core=roots['java-debug']/'com.microsoft.java.debug.core'
    test=roots['vscode-java-test']/'java-extension/com.microsoft.java.test.plugin'
    classes=compile_java(javac,'debug',[core/'src/main/java',debug/'src/main/java'],jdt+deps,['--release','21'])
    test_classes=compile_java(javac,'test',[test/'src/main/java'],jdt+support,['--release','17'])
    core_jar=Path('com.microsoft.java.debug.core-0.53.2.jar')
    pack(core_jar,[(f,n) for f,n in tree(classes) if n.startswith('com/microsoft/java/debug/core/')])
    dbg_files=[(f,n) for f,n in tree(classes) if not n.startswith('com/microsoft/java/debug/core/')]
    dbg_files.extend((f,'lib/'+f.name) for f in [*deps,core_jar])
    routes={}
    for kind,plugin,files,version in [('debug',debug,dbg_files,'0.53.2'),('test',test,tree(test_classes),'0.43.1')]:
        manifest=(plugin/'META-INF/MANIFEST.MF').read_text('utf8')
        assert 'Bundle-Version: '+version in manifest
        manifest=manifest.replace('Bundle-Vendor: Microsoft','Bundle-Vendor: Java Hybrid local fork')
        manifest=manifest.strip()+ '\nHybrid-Backend: '+kind+'-r1'
        jar=dest/f'com.microsoft.java.{kind}.plugin-{version}-hybrid.jar'
        pack(jar,files+[(plugin/'plugin.xml','plugin.xml')],manifest)
        routes['vscjava.vscode-java-'+kind]=[jar.name]+([f.name for f in support] if kind=='test' else [])
    ec=roots['eclipse-junit']
    with zipfile.ZipFile(cache/'jdk7.zip') as z: z.extractall('toolchain')
    javac7=next(Path('toolchain').glob('zulu7*/bin/javac.exe'))
    runner=compile_java(javac7,'runner',list(ec.glob('org.eclipse.jdt.junit*.runtime/src')),
                        [cache/'junit-4.13.2.jar',cache/'hamcrest-core-1.3.jar'],['-source','7','-target','7'])
    assert all(int.from_bytes(f.read_bytes()[6:8],'big')==51 for f in runner.rglob('*.class'))
    pack(dest/'hybrid-junit7.jar',tree(runner))
    (dest/'routes.json').write_text(json.dumps(routes,indent=2),'utf8')
    (dest/'sources.json').write_text(json.dumps({n:[repo,rev] for n,(repo,rev,_) in SOURCES.items()},indent=2),'utf8')
