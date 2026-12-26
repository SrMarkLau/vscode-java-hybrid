param(
    [Parameter(Mandatory=$true)][string]$Vsix,
    [Parameter(Mandatory=$true)][string]$Lab,
    [string]$CodeDir="$HOME\AppData\Local\Programs\Microsoft VS Code"
)
$ErrorActionPreference = 'Stop'
$dir = [IO.Path]::GetFullPath($Lab)
$cli = Join-Path $CodeDir 'bin\code.cmd'
$extensions = "$dir/source-lang-ext"
$install = "$dir/source-lang-install"
$packs = 'es','ko','zh-hans','zh-hant','pt-br' | ForEach-Object { '--install-extension'; "ms-ceintl.vscode-language-pack-$_" }
& $cli --user-data-dir $install --extensions-dir $extensions @packs
if ($LASTEXITCODE) { throw 'Language pack install failed' }
& $cli --user-data-dir $install --extensions-dir $extensions --install-extension (Resolve-Path $Vsix).Path --force
if ($LASTEXITCODE) { throw 'VSIX install failed' }
$run = [Guid]::NewGuid().ToString('N').Substring(0,8)
Write-Output "Locale run $run"
foreach ($language in 'en','pt-br','es','ko','zh-cn','zh-tw') {
    $profile = "$dir/locale-$run-$language"
    $env:HYBRID_LOCALE = $language
    $env:HYBRID_LOCALE_REPORT = "$profile/result.json"
    if (Test-Path $env:HYBRID_LOCALE_REPORT) { throw "Use an empty lab for $language" }
    New-Item -ItemType Directory -Force "$profile/User" | Out-Null
    # Keep the Marketplace entry for redhat.java from replacing local metadata.
    '{"extensions.autoCheckUpdates":false,"extensions.autoUpdate":false}' | Set-Content "$profile/User/settings.json" -Encoding utf8
    if ($language -ne 'en') { Copy-Item "$dir/locale-$run-en/languagepacks.json" $profile }
    $params = @("--locale=$language","--user-data-dir=$profile","--extensions-dir=$extensions",
        "--extensionDevelopmentPath=$PSScriptRoot/probe","--extensionTestsPath=$PSScriptRoot/probe/locales.js",
        '--skip-welcome','--disable-updates','--disable-telemetry')
    Start-Process -FilePath "$CodeDir/Code.exe" -ArgumentList ($params | ForEach-Object { '"' + $_ + '"' }) -WindowStyle Hidden
    $deadline = (Get-Date).AddMinutes(2)
    while (!(Test-Path $env:HYBRID_LOCALE_REPORT)) {
        Start-Sleep -Seconds 2
        if ((Get-Date) -gt $deadline) { throw "Timeout for $language" }
    }
    $result = Get-Content $env:HYBRID_LOCALE_REPORT -Raw -Encoding utf8 | ConvertFrom-Json
    if ($result.error) { throw $result.error }
    Write-Output "$language $($result.tab)"
}
