$ErrorActionPreference='Stop'
$inputsDir=if ($env:HYBRID_INPUTS) { $env:HYBRID_INPUTS } else { "$pwd\inputs" }
$jdk7=(Get-Item "$inputsDir/zulu7*").FullName
$jdk8=(Get-Item "$inputsDir/zulu8*").FullName
$jdk21=if ($env:HYBRID_JDK21) { $env:HYBRID_JDK21 } else { 'C:\Program Files\Java\jdk-21.0.12.1' }
$env:GRADLE_USER_HOME="$pwd\lab\gradle-home"
$env:JAVA_HOME=$jdk7
Push-Location lab/gradle
try {
    & C:\gradle\bin\gradle.bat --offline --no-daemon clean test *> ../gradle-build.log
    if ($LASTEXITCODE) { throw 'Gradle tests failed' }
    & "$jdk7\bin\java.exe" -cp build/classes/java/main demo.App
    if ($LASTEXITCODE) { throw 'Gradle application failed' }
} finally { Pop-Location }
$env:JAVA_HOME=$jdk21
foreach($v in 'maven','jdk8','jdk21','jupiter5','jupiter6'){
    mvn.cmd -B -ntp -f "lab/$v/pom.xml" clean test *> "lab/$v-build.log"
    if ($LASTEXITCODE) { throw "Maven tests failed for $v" }
    $jdk=if($v -eq 'maven'){$jdk7}elseif($v -in 'jdk8','jupiter5'){$jdk8}else{$jdk21}
    & "$jdk\bin\java.exe" -cp "lab/$v/target/classes" demo.App
    if ($LASTEXITCODE) { throw "Application failed for $v" }
}
