from pathlib import Path
import json, os, shutil
root=Path.cwd()
inputs=Path(os.environ.get('HYBRID_INPUTS', root/'inputs')).resolve()
j21=Path(os.environ.get('HYBRID_JDK21','C:/Program Files/Java/jdk-21.0.12.1'))
modern=Path(__file__).resolve().parent/'modern'
shutil.copytree(modern, root/'lab/modern', dirs_exist_ok=True, ignore=shutil.ignore_patterns('bin','.metadata'))
libs=inputs
for kind in ['maven','gradle','jdk8','jdk21']:
 jdk=next(inputs.glob('zulu8*')) if kind=='jdk8' else j21 if kind=='jdk21' else next(inputs.glob('zulu7*'))
 level={'jdk8':'1.8','jdk21':'21'}.get(kind,'1.7')
 p=root/'lab'/kind
 def write(f,s):
    q=p/f
    q.parent.mkdir(parents=True,exist_ok=True)
    if f=='pom.xml': s=s.replace('>1.7<','>'+level+'<').replace('hybrid-maven','hybrid-'+kind)
    if f.endswith('AppTest.java'):
        s=s.replace('"1.7"','"'+level+'"').replace('public void runtime() {','public void runtime() throws Exception {')
        s=s.replace('        assertEquals("'+level+'"', '''        if (System.getProperty("sun.java.command", "").contains("RemoteTestRunner")) {
            java.nio.file.Files.write(java.nio.file.Paths.get("'''+(p/'native-result.txt').as_posix()+'''"),
                System.getProperty("java.version").getBytes("UTF-8"));
        }
        assertEquals("'''+level+'"')
    q.write_text(s,encoding='utf8')
 write('src/main/java/demo/App.java','''package demo;
public class App {
    public static int twice(int n) { return n*2; }
    public static void main(String[] args) {
        int answer = twice(21);
        System.out.println("HYBRID " + answer + " JVM " + System.getProperty("java.version"));
    }
}
''')
 write('src/test/java/demo/AppTest.java','''package demo;
import org.junit.Test;
import static org.junit.Assert.assertEquals;
public class AppTest {
    @Test public void answer() { assertEquals(42, App.twice(21)); }
    @Test public void runtime() {
        System.out.println("JUNIT JVM " + System.getProperty("java.version"));
        assertEquals("1.7", System.getProperty("java.specification.version"));
    }
}
''')
 settings={'java.configuration.runtimes':[{'name':'JavaSE-1.7','path':str(jdk),'default':True},{'name':'JavaSE-21','path':str(j21)}],'java.server.launchMode':'Standard','java.configuration.updateBuildConfiguration':'automatic','java.debug.settings.forceBuildBeforeLaunch':False}
 if kind=='jdk8': settings['java.configuration.runtimes'][0]['name']='JavaSE-1.8'
 if kind=='jdk21': settings['java.configuration.runtimes']=[{'name':'JavaSE-21','path':str(j21),'default':True}]
 if kind=='gradle':
    settings.update({'java.import.gradle.java.home':str(next(inputs.glob('zulu8*'))),'java.import.gradle.home':'C:\\gradle','java.import.gradle.wrapper.enabled':False,'java.import.gradle.offline.enabled':True,'java.gradle.buildServer.enabled':False})
    write('settings.gradle',"rootProject.name = 'hybrid-gradle'\n")
    write('build.gradle',"""apply plugin: 'java'
sourceCompatibility = '1.7'
targetCompatibility = '1.7'
dependencies { testImplementation fileTree(dir: 'lib', include: '*.jar') }
tasks.withType(JavaCompile) {
    options.fork = true
    options.forkOptions.executable = 'JDK7/bin/javac.exe'
}
test { executable = 'JDK7/bin/java.exe' }
test { testLogging { events 'passed', 'failed', 'standardOut' } }
""".replace("JDK7",jdk.as_posix()))
    (p/'lib').mkdir(exist_ok=True)
    for name in ['junit-4.13.2.jar','hamcrest-core-1.3.jar']: shutil.copy(libs/name,p/'lib')
 else:
    write('pom.xml','''<project xmlns="http://maven.apache.org/POM/4.0.0">
<modelVersion>4.0.0</modelVersion><groupId>demo</groupId><artifactId>hybrid-maven</artifactId><version>1.0</version>
<properties><maven.compiler.source>1.7</maven.compiler.source><maven.compiler.target>1.7</maven.compiler.target><project.build.sourceEncoding>UTF-8</project.build.sourceEncoding></properties>
<dependencies><dependency><groupId>junit</groupId><artifactId>junit</artifactId><version>4.13.2</version><scope>test</scope></dependency></dependencies>
<build><plugins>
<plugin><artifactId>maven-compiler-plugin</artifactId><version>3.10.1</version><configuration><fork>true</fork><executable>JDK7/bin/javac.exe</executable></configuration></plugin>
<plugin><artifactId>maven-surefire-plugin</artifactId><version>2.22.2</version><configuration><jvm>JDK7/bin/java.exe</jvm></configuration></plugin>
</plugins></build></project>'''.replace('JDK7',jdk.as_posix()))
 write('.vscode/settings.json',json.dumps(settings,indent=2))

# Exercise the modern JUnit 5 and 6 discovery paths with the same official client.
for kind,base,ver in [('jupiter5','jdk8','5.14.4'),('jupiter6','jdk21','6.0.1')]:
 original=root/'lab'/base
 p=root/'lab'/kind
 for file in ['src/main/java/demo/App.java','src/test/java/demo/AppTest.java','.vscode/settings.json','pom.xml']:
    s=(original/file).read_text('utf8').replace('hybrid-'+base,'hybrid-'+kind).replace('/lab/'+base+'/', '/lab/'+kind+'/')
    if file=='pom.xml':
        s=s.replace('<groupId>junit</groupId><artifactId>junit</artifactId><version>4.13.2</version>',
                    '<groupId>org.junit.jupiter</groupId><artifactId>junit-jupiter</artifactId><version>'+ver+'</version>').replace('2.22.2','3.5.6')
    if file.endswith('AppTest.java'):
        s=s.replace('org.junit.Test','org.junit.jupiter.api.Test').replace('org.junit.Assert','org.junit.jupiter.api.Assertions')
    (p/file).parent.mkdir(parents=True,exist_ok=True)
    (p/file).write_text(s,encoding='utf8')
