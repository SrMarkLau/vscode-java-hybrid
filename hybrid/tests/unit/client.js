const assert = require('node:assert/strict');
const path = require('node:path');
const { execFileSync } = require('node:child_process');

const root = path.resolve(__dirname, '../../..');
execFileSync(process.execPath, [
  path.join(root, 'node_modules/typescript/bin/tsc'),
  '-p', path.join(root, 'hybrid/tsconfig.json')
], { cwd: root, stdio: 'inherit' });

const {detect,choose} = require('../../../out/hybrid/detect');
const cases = [
 ['pom.xml','<maven.compiler.source>1.7</maven.compiler.source>',[7]],
 ['pom.xml','<java.version>7</java.version><maven.compiler.release>21</maven.compiler.release>',[21]],
 ['pom.xml','<plugin><artifactId>maven-compiler-plugin</artifactId><source>'+'$'+'{level}</source></plugin><level>1.7</level>',[7]],
 ['pom.xml','<!-- <java.version>7</java.version> -->',[]],
 ['build.gradle','sourceCompatibility = JavaVersion.VERSION_1_7',[7]],
 ['build.gradle.kts','options.release.set(7)',[7]],
 ['build.gradle','sourceCompatibility = "1.8"',[8]],
 ['build.gradle','languageVersion = JavaLanguageVersion.of(17)',[17]],
 ['.classpath','x/JavaSE-1.7',[7]],
 ['org.eclipse.jdt.core.prefs','org.eclipse.jdt.core.compiler.compliance=1.7',[7]]
];
for(const [file,data,want] of cases) assert.deepEqual(detect(file,data),want);
assert.equal(choose('auto',[7,21]),'legacy');
assert.equal(choose('auto',[],'JavaSE-1.7'),'legacy');
assert.equal(choose('modern',[7]),'modern');
assert.equal(choose('auto',[8,17,21]),'modern');
assert.equal(choose('legacy',[]),'legacy');
const {detectWorkspace}=require('../../../out/hybrid/detect');
for (let n=7;n<=27;n++) {
  const values=detect('pom.xml','<maven.compiler.release>'+n+'</maven.compiler.release>');
  assert.deepEqual(values,[n]);
  assert.equal(choose('auto',values),n===7?'legacy':'modern');
}
const scan=o=>detectWorkspace(new Map(Object.entries(o))).map(pair=>pair[1]);
assert.deepEqual(scan({'.java-version':'1.7.0_352'}),[7]);
assert.deepEqual(scan({'.sdkmanrc':'java=21.0.5-tem'}),[21]);
assert.deepEqual(scan({'.tool-versions':'nodejs 20\njava temurin-8.0.422+5'}),[8]);
assert.deepEqual(scan({'pom.xml':'<java.version>11</java.version>','.java-version':'7'}),[11]);
assert.deepEqual(scan({'gradle.properties':'jdk=1.7','sub/build.gradle':'sourceCompatibility = jdk'}),[7]);
assert.deepEqual(scan({'pom.xml':'<java.version>${jdk}</java.version><jdk>${level}</jdk><level>7</level>','sub/pom.xml':'<parent/>'}),[7]);
assert.deepEqual(scan({'pom.xml':'<java.version>${java.version}</java.version>'}),[]);
assert.equal(choose('auto',[],undefined),'modern');
console.log('Detector OK: Maven, Gradle, Eclipse, runtime hints, Java 7 to 27 and overrides');

const { resolveHybridExtensions } = require('../../../out/hybrid/bundleResolver');
const fs = require('node:fs');
const dir = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'java-hybrid-'));
try {
  const original = ['server/original.jar'];
  const debug = 'vscjava.vscode-java-debug';
  const test = 'vscjava.vscode-java-test';
  assert.equal(resolveHybridExtensions(debug, original, dir), original);
  const routes = path.join(dir, 'routes.json');
  fs.writeFileSync(routes, JSON.stringify({[debug]: ['debug.jar'], [test]: ['test.jar', 'support.jar']}));
  assert.equal(resolveHybridExtensions('other.extension', original, dir), original);
  assert.equal(resolveHybridExtensions(test, undefined, dir), undefined);
  assert.deepEqual(resolveHybridExtensions(debug, original, dir), [path.join(dir,'debug.jar')]);
  assert.deepEqual(resolveHybridExtensions(test, original, dir), ['test.jar', 'support.jar'].map(n => path.join(dir,n)));
  fs.writeFileSync(routes, JSON.stringify({[debug]: ['../escape.jar']}));
  assert.throws(() => resolveHybridExtensions(debug, original, dir), /Invalid/);
  assert.throws(() => resolveHybridExtensions(test, original, dir), /Missing/);
  console.log('Bundle routing OK');
} finally {
  fs.rmSync(dir, {recursive: true, force: true});
}
