[CmdletBinding()]
param(
    [string]$Assets = "C:\Games\Steam\steamapps\common\Sid Meier's Civilization IV Beyond the Sword\Beyond the Sword\Mods\Realism Invictus\Assets",
    [string]$PakBuild = 'D:\210_Projects\25_Civ4_RI\civ4mods-code\realism\bts\trunk\installer\PakBuild\PakBuild.exe'
)

$ErrorActionPreference = 'Stop'
$assetsPath = (Resolve-Path -LiteralPath $Assets).ProviderPath
$archives = @(Get-ChildItem -LiteralPath $assetsPath -Filter '*.fpk' -File)
if ($archives.Count -eq 0) {
    Write-Host "No FPK archives found in $assetsPath"
    return
}

$pakBuildPath = (Get-Item -LiteralPath $PakBuild).FullName
$backup = Join-Path 'D:\temp' ('RI FPK backup ' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $backup | Out-Null
Copy-Item -LiteralPath $archives.FullName -Destination $backup
Write-Host "Original archives backed up at $backup"

$tempRoot = (Resolve-Path -LiteralPath ([IO.Path]::GetTempPath())).ProviderPath
$stage = Join-Path $tempRoot ('RI-unpack-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $stage | Out-Null
try {
    $arguments = '/U /I="' + $backup + '" /O="' + $stage + '"'
    $process = Start-Process -FilePath $pakBuildPath -ArgumentList $arguments -Wait -PassThru -WindowStyle Hidden
    $art = Join-Path $stage 'art'
    if ($process.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $art -PathType Container) -or
        -not (Get-ChildItem -LiteralPath $art -Recurse -File | Select-Object -First 1)) {
        throw "PakBuild did not produce loose art (exit code $($process.ExitCode))."
    }

    $artPath = Join-Path $assetsPath 'Art'
    robocopy $art $artPath /E /XC /XN /XO /R:2 /W:1
    if ($LASTEXITCODE -ge 8) {
        throw 'Copying the loose art failed. The original archives are still in Assets.'
    }

    Remove-Item -LiteralPath $archives.FullName
    Write-Host "Unpacked $($archives.Count) archives into $artPath"
}
finally {
    $stageItem = Get-Item -LiteralPath $stage -ErrorAction SilentlyContinue
    if ($stageItem -and $stageItem.Parent.FullName -eq $tempRoot.TrimEnd('\') -and
        -not ($stageItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        Remove-Item -LiteralPath $stageItem.FullName -Recurse -ErrorAction Continue
    }
}
