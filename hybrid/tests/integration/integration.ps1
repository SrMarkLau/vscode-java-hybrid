param([string]$Run='release',[string]$Version='',[string]$Only='both',[string]$Profile=$Run,[int]$Stress=0,[int]$RevisionOverride=0,[switch]$Hook)
$ErrorActionPreference='Stop'
$here=$PWD.Path
$tests=Split-Path $PSScriptRoot
$pin=Join-Path (Split-Path $tests) 'base.json'
if (!$Version) { $Version=(Get-Content -Raw $pin | ConvertFrom-Json).version }
$revision=(Get-Content -Raw $pin | ConvertFrom-Json).revision
if($RevisionOverride){$revision=$RevisionOverride}
$env:HYBRID_COUNT="$Stress"
$env:HYBRID_EXIT_TEST=if($Hook){'1'}else{'0'}
if ($Hook -and $Stress -le 0) { throw 'Supply a positive stress count for the hook test' }
if ($Stress -and $Only -notin 'both','maven','gradle') { throw 'Stress tests require Java 7 fixtures' }
$hash=(Get-FileHash "$here\java-hybrid-$Version-r$revision-win32-x64.vsix").Hash.Substring(0,12)
$env:HYBRID_RUN=$Run
$env:GRADLE_USER_HOME="$here\lab\gradle-home"
$env:JAVA_HOME=if ($env:HYBRID_JDK21) { $env:HYBRID_JDK21 } else { 'C:\Program Files\Java\jdk-21.0.12.1' }
$codeDir="$HOME\AppData\Local\Programs\Microsoft VS Code"
$dir="$here\lab\pack-$Version-$hash"
if (!(Test-Path "$dir\redhat.java-$Version")) {
 & "$codeDir\bin\code.cmd" --user-data-dir "$here\lab\install" --extensions-dir "$here\lab\installed-$Version-$hash" --install-extension "$here\java-hybrid-$Version-r$revision-win32-x64.vsix" --force
 if ($LASTEXITCODE) { throw 'VSIX install failed' }
 New-Item -ItemType Directory -Force $dir | Out-Null
 Copy-Item "$here\lab\installed-$Version-$hash\redhat.java-$Version" $dir -Recurse
 Get-ChildItem "$HOME\.vscode\extensions" -Directory | Where-Object Name -Match '^vscjava\.vscode-(gradle|java-debug|java-dependency|java-pack|java-test|maven)-\d' | ForEach-Object { Copy-Item $_.FullName $dir -Recurse }
}
$pt=Get-ChildItem "$HOME\.vscode\extensions" -Directory -Filter 'ms-ceintl.vscode-language-pack-pt-br-*' | Select-Object -First 1
if($pt -and !(Test-Path "$dir\$($pt.Name)")) { Copy-Item $pt.FullName $dir -Recurse }
foreach ($v in 'maven','gradle','modern','jdk8','jdk21','jupiter5','jupiter6') {
 if ($Only -ne 'both' -and $Only -ne $v) {continue}
 $project="$here\lab\$v"
 if($Stress -and $v -notin 'maven','gradle'){continue}
 if($Hook){
   $copy="$here\lab\repeat\$v"
   if(!(Test-Path $copy)){
     New-Item -ItemType Directory -Path $copy -Force | Out-Null
     foreach($item in '.vscode','src','lib','build.gradle','settings.gradle','pom.xml'){
       if(Test-Path "$project\$item"){Copy-Item "$project\$item" $copy -Recurse}
     }
   }
   Copy-Item (Join-Path $tests 'fixtures/legacy/ExitApp.java') "$copy\src\main\java\demo\ExitApp.java"
   $project=$copy
 }
 $script="$PSScriptRoot\probe\integration.js"
 if($Stress){$script="$tests\stress\stress.js"}
 if($v -eq 'modern') { $script="$PSScriptRoot\probe\test.js" }
 $locale=if($v -in 'modern','jdk8','jdk21','jupiter5','jupiter6'){'en'}else{'pt-br'}
 if ($locale -eq 'pt-br' -and !(Test-Path "$here\lab\$Profile-$v\languagepacks.json")) {
   & "$codeDir\bin\code.cmd" --user-data-dir "$here\lab\$Profile-$v" --extensions-dir $dir --list-extensions | Out-Null
 }
 $params=@("--locale=$locale","--user-data-dir=$here\lab\$Profile-$v","--extensions-dir=$dir","--extensionDevelopmentPath=$PSScriptRoot\probe","--extensionTestsPath=$script","--disable-workspace-trust","--skip-welcome","--disable-updates","--disable-telemetry","$project")
 Start-Process -FilePath "$codeDir\Code.exe" -ArgumentList ($params | ForEach-Object { '"' + $_ + '"' }) -WindowStyle Hidden
}
