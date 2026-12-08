$ErrorActionPreference = "Stop"

######################
# Variables to adapt #
######################
$RIVERSION_PREFIX = "RI_381"

##########################
# Variables not to adapt #
##########################
$SCRIPT_FOLDER = $PSScriptRoot
$MOD_PATH = Join-Path $SCRIPT_FOLDER "..\mod"
try {
    $MOD_PATH = (Resolve-Path -Path $MOD_PATH -ErrorAction Stop).Path
} catch {
    throw "Source mod folder not found beside this script: $MOD_PATH"
}

try {
    $LASTEXITCODE = 0
    $revisionOutput = & svn info --show-item revision $MOD_PATH 2>&1
} catch {
    throw "Unable to determine the local SVN revision for '$MOD_PATH'. Ensure SVN is installed and the source folder is a working copy. Details: $($_.Exception.Message)"
}
if ($LASTEXITCODE -ne 0) {
    throw "Unable to determine the local SVN revision for '$MOD_PATH'. SVN reported: $($revisionOutput -join ' ')"
}
$revision = ($revisionOutput | Out-String).Trim()
if ($revision -notmatch '^\d+$') {
    throw "SVN returned an invalid numeric revision for '$MOD_PATH': '$revision'"
}

$RIVERSION = "${RIVERSION_PREFIX}_r${revision}"
$OUT_FOLDER = Join-Path $SCRIPT_FOLDER "Realism Invictus_${RIVERSION}_loose"
$PLAYABLE_MOD_FOLDER = Join-Path $OUT_FOLDER "Realism Invictus"

# Refuse a mixed loose/packed output without deleting existing user files.
if (Test-Path $OUT_FOLDER) {
    $existingArchives = Get-ChildItem -Path $OUT_FOLDER -Filter "*.fpk" -File -Recurse -Force
    if ($existingArchives) {
        throw "Loose output contains existing .fpk archive(s): $($existingArchives.FullName -join ', ')"
    }
}

Write-Host "Create mod folder for civ ri"
if (-not (Test-Path $OUT_FOLDER)) {
    New-Item -ItemType Directory -Path $OUT_FOLDER | Out-Null
}
$null = New-Item -ItemType Directory -Path $PLAYABLE_MOD_FOLDER -Force

# Assemble mod directories and root files, excluding the source Assets and GameCore directories.
$directories = Get-ChildItem -Path $MOD_PATH -Directory | Where-Object { $_.Name -notin @("Assets", "GameCore") }
foreach ($directory in $directories) {
    Copy-Item -Path $directory.FullName -Destination $PLAYABLE_MOD_FOLDER -Recurse -Force
}
Copy-Item -Path (Join-Path $MOD_PATH "*.*") -Destination $PLAYABLE_MOD_FOLDER -Force

# Copy non-Art asset directories and top-level files.
$OUT_FOLDER_ASSETS = Join-Path $PLAYABLE_MOD_FOLDER "Assets"
if (-not (Test-Path $OUT_FOLDER_ASSETS)) {
    New-Item -ItemType Directory -Path $OUT_FOLDER_ASSETS | Out-Null
}
$MOD_RELATIVE_PATH_ASSETS = Join-Path $MOD_PATH "Assets"
$directoriesAssets = Get-ChildItem -Path $MOD_RELATIVE_PATH_ASSETS -Directory | Where-Object { $_.Name -ne "Art" }
foreach ($directory in $directoriesAssets) {
    Copy-Item -Path $directory.FullName -Destination $OUT_FOLDER_ASSETS -Recurse -Force
}
Copy-Item -Path (Join-Path $MOD_RELATIVE_PATH_ASSETS "*.*") -Destination $OUT_FOLDER_ASSETS -Force

# Copy Art contents into the same target path on every run.
$sourceArt = Join-Path $MOD_RELATIVE_PATH_ASSETS "Art"
if (-not (Test-Path $sourceArt)) {
    throw "Source Art directory not found: $sourceArt"
}
$destinationArt = Join-Path $OUT_FOLDER_ASSETS "Art"
if (-not (Test-Path $destinationArt)) {
    New-Item -ItemType Directory -Path $destinationArt | Out-Null
}
Get-ChildItem -Path $sourceArt -Force | Copy-Item -Destination $destinationArt -Recurse -Force

# FILE MODIFICATIONS #
Write-Host "Start replacement of Realism.thm."
$filePath = Join-Path $PLAYABLE_MOD_FOLDER "Resource/Realism.thm"
$content = Get-Content -Path $filePath -Raw
$updatedContent = $content -replace 'Mods/Realism/Resource', 'Mods/Realism Invictus/Resource'
Set-Content -Path $filePath -Value $updatedContent

Write-Host "Start replacement of CIV4ArtDefines_Misc.xml."
$filePath = Join-Path $PLAYABLE_MOD_FOLDER "Assets/XML/Art/CIV4ArtDefines_Misc.xml"
$content = Get-Content -Path $filePath -Raw
$updatedContent = $content -replace 'Mods/Realism/Resource', 'Mods/Realism Invictus/Resource'
Set-Content -Path $filePath -Value $updatedContent
Write-Host "Replacement of CIV4ArtDefines_Misc.xml complete."

# FILE ADDITIONS #
$newFilePath = Join-Path $PLAYABLE_MOD_FOLDER "realism_version_${RIVERSION}.txt"
Set-Content -Path $newFilePath -Value $RIVERSION
Write-Host "File created at $newFilePath with specified content."

$revisionFilePath = Join-Path $PLAYABLE_MOD_FOLDER "RI_VERSION_REVISION.txt"
Set-Content -Path $revisionFilePath -Value $RIVERSION
Write-Host "File created at $revisionFilePath with specified content."
Write-Host "Staged mod ready to copy to BtS Mods: $PLAYABLE_MOD_FOLDER"
