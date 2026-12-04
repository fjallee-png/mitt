<#
BucketGen installer for Windows (engine + Fusion 360 add-in).

Run from the unpacked BucketGen folder (the one that contains bucketgen\ and fusion_addin\):
    powershell -ExecutionPolicy Bypass -File install\install_windows.ps1
    powershell -ExecutionPolicy Bypass -File install\install_windows.ps1 -OutRoot "G:\My Drive\Arbete\Skopor\builds"

What it does (no admin rights needed):
  1. finds Python 3.12 (py launcher), or installs it for this user with winget
  2. creates the engine's own Python environment in %LOCALAPPDATA%\BucketGen\venv and installs the pinned packages
     (cadquery-ocp, numpy, scipy, shapely, ezdxf, matplotlib, PyYAML) - Fusion's own Python is never touched
  3. links the add-in into Fusion's AddIns folder (a junction, so a newer BucketGen folder only needs this script again)
  4. writes fusion_addin\BucketGen\settings.json (python, engine folder, output folder)
  5. runs a quick engine check
Re-running is safe: it updates the environment and the settings.
#>
param(
    [string]$OutRoot = "$env:USERPROFILE\Documents\BucketGen builds",
    [string]$Python = ""
)
$ErrorActionPreference = 'Stop'
# Paths on a Swedish PC hold the letters a-ring, a-umlaut and o-umlaut (a user folder, a drawings folder ...). Windows
# PowerShell 5 reads a program's output in the console code page (850) while Python writes in 1252, so o-umlaut came back
# as a division sign and the Python path was wrong. Make both sides UTF-8 for this session; files below are written as UTF-8 without a BOM.
# (Keep this script ASCII-only: Windows PowerShell 5 reads a .ps1 without a BOM in the ANSI code page.)
$Utf8 = New-Object System.Text.UTF8Encoding $false
[Console]::OutputEncoding = $Utf8
$OutputEncoding = $Utf8
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if (-not (Test-Path (Join-Path $Root 'bucketgen\__main__.py'))) { throw "Run this script from the BucketGen folder (bucketgen\ not found in $Root)" }
$Home_ = Join-Path $env:LOCALAPPDATA 'BucketGen'
$Venv = Join-Path $Home_ 'venv'
New-Item -ItemType Directory -Force -Path $Home_ | Out-Null

function Find-Python312 {
    if ($Python -and (Test-Path $Python)) { return $Python }
    try {
        $p = & py -3.12 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $p -and (Test-Path -LiteralPath $p.Trim())) { return $p.Trim() }
    } catch {}
    foreach ($c in @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe", "C:\Program Files\Python312\python.exe")) {
        if (Test-Path $c) { return $c }
    }
    return $null
}

Write-Host "== 1/5 Python 3.12"
$py = Find-Python312
if (-not $py) {
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        Write-Host "   installing Python 3.12 for this user with winget ..."
        winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
        $py = Find-Python312
    }
}
if (-not $py) { throw "Python 3.12 not found. Install it from python.org (64-bit, 'for this user'), then run this script again." }
Write-Host "   $py"

Write-Host "== 2/5 engine environment in $Venv"
if (-not (Test-Path (Join-Path $Venv 'Scripts\python.exe'))) { & $py -m venv $Venv }
$vpy = Join-Path $Venv 'Scripts\python.exe'
& $vpy -m pip install --upgrade pip --quiet
Write-Host "   downloading and installing the engine's packages (about 150 MB, mostly the CAD kernel): 5-15 minutes ..."
& $vpy -m pip install -r (Join-Path $Root 'requirements.txt') --progress-bar on
if ($LASTEXITCODE -ne 0) { throw "pip install failed (see above)" }

Write-Host "== 3/5 Fusion add-in"
$AddIns = Join-Path $env:APPDATA 'Autodesk\Autodesk Fusion 360\API\AddIns'
New-Item -ItemType Directory -Force -Path $AddIns | Out-Null
$Src = Join-Path $Root 'fusion_addin\BucketGen'
$Dst = Join-Path $AddIns 'BucketGen'
if (Test-Path $Dst) {
    $item = Get-Item $Dst -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { $item.Delete() } else { Remove-Item -Recurse -Force $Dst }
}
try { New-Item -ItemType Junction -Path $Dst -Target $Src | Out-Null; Write-Host "   linked $Dst -> $Src" }
catch { Copy-Item -Recurse $Src $Dst; Write-Host "   copied to $Dst (junction not possible); re-run this script after updates" }
# Not made by this script: a BucketGen folder directly under API (not API\AddIns), and add-ins added by hand with '+'
# in Scripts and Add-Ins. A second BucketGen in Fusion's list runs older code next to this one.
$Stray = Join-Path $env:APPDATA 'Autodesk\Autodesk Fusion 360\API\BucketGen'
if (Test-Path -LiteralPath $Stray) {
    Write-Host "   NOTE: $Stray exists and was not made by this script. If Fusion lists it, remove that entry."
}
Write-Host "   In Fusion keep only the BucketGen entry in $Dst (remove any other BucketGen entry), then restart Fusion."

Write-Host "== 4/5 settings.json"
New-Item -ItemType Directory -Force -Path $OutRoot | Out-Null
$settings = [ordered]@{ python = $vpy; engine_root = $Root; out_root = (Resolve-Path $OutRoot).Path; open_folder_after_build = $true }
$json = $settings | ConvertTo-Json
foreach ($d in @($Src, $Dst)) { if (Test-Path -LiteralPath $d) { [IO.File]::WriteAllText((Join-Path $d 'settings.json'), $json, $Utf8) } }
Write-Host "   builds go to $($settings.out_root)"

Write-Host "== 5/5 engine check"
Push-Location $Root
& $vpy -m bucketgen presets
& $vpy -m bucketgen check --preset PL1800_S70 | Out-Null
$ok = ($LASTEXITCODE -eq 0)
Pop-Location
if (-not $ok) { throw "engine check failed (see above)" }
Write-Host ""
Write-Host "Done. In Fusion: Utilities > Add-Ins > Scripts and Add-Ins > Add-Ins tab > BucketGen > Run (tick 'Run on Startup')."
Write-Host "Then Utilities > Add-ins > 'BucketGen: New bucket'."
