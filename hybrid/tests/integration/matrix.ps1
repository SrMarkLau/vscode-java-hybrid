param([Parameter(Mandatory=$true)][ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Run)
$ErrorActionPreference='Stop'
$here=$PSScriptRoot
foreach ($pair in @('jupiter5,jupiter6','maven,jdk8','gradle,jdk21','modern')) {
    $projects=$pair.Split(',')
    foreach ($project in $projects) {
        if (Test-Path "$pwd\lab\$Run-$project") { throw "Use a fresh profile name: $Run-$project" }
        & "$here\integration.ps1" -Run $Run -Only $project
    }
    $deadline=(Get-Date).AddMinutes(4)
    foreach ($project in $projects) {
        do {
            Start-Sleep -Seconds 3
            $log=Get-ChildItem "$pwd\lab\$Run-$project\logs\*\window1\exthost\exthost.log" -ErrorAction SilentlyContinue
            if ((Get-Date) -gt $deadline) { throw "Timeout $project" }
        } until ($log -and (Select-String -Path $log.FullName -Pattern 'exiting with code'))
        Write-Output "Host finished: $project"
    }
}
