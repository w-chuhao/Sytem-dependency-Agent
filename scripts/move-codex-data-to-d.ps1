[CmdletBinding()]
param(
    [string]$TargetRoot = "D:\Codex",
    [string]$UserProfilePath = $env:USERPROFILE
)

$ErrorActionPreference = "Stop"

function New-DirectoryIfMissing {
    param([string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        New-Item -ItemType Directory -Path $Path | Out-Null
    }
}

function Test-ReparsePoint {
    param([string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        return $false
    }

    $item = Get-Item -LiteralPath $Path -Force
    return [bool]($item.Attributes -band [IO.FileAttributes]::ReparsePoint)
}

function Assert-DirectoryReadyForLink {
    param([string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        return
    }

    $remaining = Get-ChildItem -LiteralPath $Path -Force -ErrorAction Stop | Select-Object -First 1
    if ($remaining) {
        throw "Source still contains files after move: $Path. Close Codex and any terminals using it, then rerun this script."
    }
}

function Move-DirectoryContentsAndLinkBack {
    param(
        [string]$Source,
        [string]$Target
    )

    if (Test-ReparsePoint -Path $Source) {
        Write-Host "Already linked: $Source"
        return
    }

    if (-not (Test-Path -LiteralPath $Source)) {
        Write-Host "Source does not exist, skipping: $Source"
        return
    }

    New-DirectoryIfMissing -Path $Target

    Write-Host "Moving contents $Source -> $Target"
    & robocopy $Source $Target /E /MOVE /COPY:DAT /DCOPY:DAT /R:3 /W:2 /NFL /NDL /NP
    $robocopyExitCode = $LASTEXITCODE
    if ($robocopyExitCode -ge 8) {
        throw "Robocopy failed with exit code $robocopyExitCode. Close Codex and rerun this script."
    }

    Assert-DirectoryReadyForLink -Path $Source
    Remove-Item -LiteralPath $Source -Force

    Write-Host "Creating junction $Source -> $Target"
    New-Item -ItemType Junction -Path $Source -Target $Target | Out-Null
}

if (-not (Test-Path -LiteralPath "D:\")) {
    throw "D: drive is not available."
}

New-DirectoryIfMissing -Path $TargetRoot

$codexHomeSource = Join-Path $UserProfilePath ".codex"
$codexHomeTarget = Join-Path $TargetRoot ".codex"
$cacheSourceRoot = Join-Path $UserProfilePath ".cache"
$cacheTargetRoot = Join-Path $TargetRoot ".cache"

Move-DirectoryContentsAndLinkBack -Source $codexHomeSource -Target $codexHomeTarget

New-DirectoryIfMissing -Path $cacheSourceRoot
New-DirectoryIfMissing -Path $cacheTargetRoot

foreach ($cacheChild in @("codex-runtimes", "pkg")) {
    $source = Join-Path $cacheSourceRoot $cacheChild
    $target = Join-Path $cacheTargetRoot $cacheChild
    Move-DirectoryContentsAndLinkBack -Source $source -Target $target
}

[Environment]::SetEnvironmentVariable("CODEX_HOME", $codexHomeTarget, "User")
[Environment]::SetEnvironmentVariable("XDG_CACHE_HOME", $cacheTargetRoot, "User")

Write-Host ""
Write-Host "Migration complete."
Write-Host "CODEX_HOME=$codexHomeTarget"
Write-Host "XDG_CACHE_HOME=$cacheTargetRoot"
Write-Host ""
Write-Host "Restart Codex and open a new terminal so the updated user environment is loaded."
