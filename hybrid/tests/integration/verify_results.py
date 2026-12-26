"""Check evidence from the installed VSIX, language servers, DAP and test JVMs."""
from pathlib import Path
import hashlib, json, sys, zipfile, io
if not __debug__: raise RuntimeError("Checks must be enabled")
run,version=sys.argv[1:3]
legacy_run=sys.argv[3] if len(sys.argv)>3 else run
pin=Path(__file__).resolve().parents[2]/'base.json'
revision=json.loads(pin.read_text('utf8'))['revision']
pkg=Path(f'java-hybrid-{version}-r{revision}-win32-x64.vsix')
digest=hashlib.sha256(pkg.read_bytes()).hexdigest()
assert digest==pkg.with_suffix('.sha256').read_text().split()[0]
label=f'Java Hybrid - {version} - r{revision}'
lab=Path('lab')
installed=lab/f'pack-{version}-{digest[:12].upper()}'/f'redhat.java-{version}'
with zipfile.ZipFile(pkg) as archive:
    assert archive.read('extension/changelog.md') == (installed/'changelog.md').read_bytes()
    backends=[n for n in archive.namelist() if n.endswith('-hybrid.jar')]
    assert len(backends)==2
    for name in backends:
        assert archive.read(name)==(installed/name.removeprefix('extension/')).read_bytes()
    debug=next(n for n in backends if '.debug.plugin-' in n)
    with zipfile.ZipFile(io.BytesIO(archive.read(debug))) as bundle:
        core=next(n for n in bundle.namelist() if 'com.microsoft.java.debug.core-' in n and n.endswith('.jar'))
        with zipfile.ZipFile(io.BytesIO(bundle.read(core))) as classes:
            assert 'com/microsoft/java/debug/core/Java7Shutdown.class' in classes.namelist()
    with zipfile.ZipFile(io.BytesIO(archive.read('extension/backends/hybrid-junit7.jar'))) as runner:
        versions={int.from_bytes(runner.read(f)[6:8],'big') for f in runner.namelist() if f.endswith('.class')}
        assert versions=={51}

def check_server(tool,legacy):
    state=lab/f'{run}-{tool}'/'User'/'workspaceStorage'
    paths=list(state.glob('*/redhat.java/'+('hybrid-legacy/' if legacy else '')+'jdt_ws/.metadata/.log'))
    assert len(paths)==1,(tool,paths)
    log=paths[0].read_text('utf8',errors='replace')
    for jar in backends:
        assert any('Started reference:' in line and '/backends/'+Path(jar).name in line for line in log.splitlines()),(tool,jar)
    for error in ['NoSuchMethodError','NoSuchFieldError','UnsupportedClassVersionError','BundleException','NullPointerException','IllegalAccessError']:
        assert error not in log,(tool,error)
    print(tool,'loaded both hybrid plug-ins via', 'legacy' if legacy else 'modern','JDT')

for tool,level,jvm,kind in [
 ('maven','1.7','1.7.0_352',1),('gradle','1.7','1.7.0_352',1),
 ('jdk8','1.8','1.8.0_422',1),('jdk21','21','21.0.12.1',1),
 ('jupiter5','1.8','1.8.0_422',0),('jupiter6','21','21.0.12.1',3)]:
    batch=legacy_run if level=='1.7' else run
    print('Checking',tool,batch)
    s=(lab/f'{tool}-{batch}.txt').read_text('utf8')
    if level=='1.7' and legacy_run!=run:
        pt=json.loads((pin.parent/'i18n/pt-br.json').read_text('utf8'))
        assert 'locale pt-br ' in s and pt['manifest']['hybrid.select'] in s
        assert 'localized message ' + pt['runtime']['Open a Java test class.'] in s
    elif level!='1.7':
        assert 'locale en ' in s and 'Java Hybrid: Select Engine' in s
    s=s.replace('OK\noutput (2 tests)','OK (2 tests)')
    for key in [str(installed),label,'ready true','"org.eclipse.jdt.core.compiler.source":"'+level+'"',
                'diagnostics []','stopped breakpoint','line 6 answer 42','HYBRID 42 JVM '+jvm,
                'JUNIT JVM '+jvm,'org.eclipse.jdt.internal.junit.runner.RemoteTestRunner',
                'native JVM '+jvm,'finished true']:
        assert key in s,(tool,key)
    if kind==1: assert 'OK (2 tests)' in s,tool
    items=json.loads(next(x[10:] for x in s.splitlines() if x.startswith('discovery ')))
    assert items[0]['testKind']==kind and len(items[0]['children'])==2,tool
    for key in ['failed ',' error ','FAILURES!!!','JDWP exit error','ERROR: JDWP','AGENT_ERROR_NO_JNI_ENV','JVMTI_ERROR_WRONG_PHASE']:
        assert key not in s,(tool,key)
    build=(lab/f'{tool}-build.log').read_text('utf8',errors='replace')
    assert 'BUILD SUCCESS' in build and 'JUNIT JVM '+jvm in build,tool
    assert ('Tests run: 2, Failures: 0, Errors: 0, Skipped: 0' in build if tool!='gradle' else build.count(' PASSED')==2)
    output='build/classes/java/main' if tool=='gradle' else 'target/classes'
    assert int.from_bytes((lab/tool/output/'demo/App.class').read_bytes()[6:8],'big')==int(level.split('.')[-1])+44
    check_server(tool,level=='1.7')
s=(lab/'modern.log').read_text('utf8')
assert str(installed) in s
s=s.split(str(installed))[-1]
assert 'locale en '+label in s and 'Java Hybrid: Select Engine' in s and 'localized message Open a Java test class.' in s
assert 'ready true' in s and '["Main"]' in s and s.strip().endswith('[]')
prefs=(lab/'modern/.settings/org.eclipse.jdt.core.prefs').read_text('utf8')
target=next(line.split('=',1)[1] for line in prefs.splitlines()
            if line.startswith('org.eclipse.jdt.core.compiler.codegen.targetPlatform='))
assert int.from_bytes((lab/'modern/bin/Main.class').read_bytes()[6:8],'big')==int(target)+44
check_server('modern',False)
print('PASS',pkg,digest)
