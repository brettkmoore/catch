# install.ps1 -- put Catch on a Windows machine.
#
# Right-click the folder this came in, choose "Open in Terminal", then run:
#
#     powershell -ExecutionPolicy Bypass -File .\install.ps1
#     powershell -ExecutionPolicy Bypass -File .\install.ps1 -CatchHome D:\Catch
#
# It creates a Catch folder, copies the engine into it, puts a `catch` command
# on your PATH, and then proves the install by capturing something and reading
# it back off disk. It touches nothing else on the machine.
#
# It will not overwrite a capture, ever. Re-running it on an existing Catch
# folder updates the engine and leaves Inbox\ exactly as it was.

param(
    [string]$CatchHome = "$env:USERPROFILE\Catch"
)

$ErrorActionPreference = "Stop"
$Src = Split-Path -Parent $MyInvocation.MyCommand.Path
$BinDir = "$env:LOCALAPPDATA\Programs\Catch"

Write-Host ""
Write-Host "Catch -- free capture, on your own machine"
Write-Host ""

# ---------------------------------------------------------------------------
# 1. Python. The only thing Catch needs, and the only place an install
#    realistically stops, so it gets a real error and a real fix.
#
#    The `python` on a fresh Windows box is usually a Microsoft Store stub
#    that opens the Store instead of running anything, so presence on PATH
#    proves nothing. Each candidate is made to run and print its version.
# ---------------------------------------------------------------------------

$Py = $null
$cands = @("py -3", "python3", "python",
           "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
           "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe")

foreach ($c in $cands) {
    try {
        $exe, $rest = $c -split " ", 2
        $argv = @()
        if ($rest) { $argv += $rest }
        $argv += @("-c", "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)")
        $null = & $exe @argv 2>$null
        if ($LASTEXITCODE -eq 0) {
            $Py = $c
            break
        }
    } catch { }
}

if (-not $Py) {
    Write-Host "Catch needs Python 3.8 or newer and this machine does not have"
    Write-Host "one that runs."
    Write-Host ""
    Write-Host "Get it from python.org/downloads. On the first screen of the"
    Write-Host "installer, tick 'Add python.exe to PATH' before clicking Install."
    Write-Host "Then close this window, open a new one, and run this again."
    Write-Host ""
    Write-Host "If Windows opens the Microsoft Store when you type python, that"
    Write-Host "is a placeholder rather than Python. The python.org installer"
    Write-Host "replaces it."
    exit 1
}

$pyExe, $pyRest = $Py -split " ", 2
$pyArgs = @()
if ($pyRest) { $pyArgs += $pyRest }
$ver = & $pyExe @pyArgs --version 2>&1
Write-Host "Python      $ver  via $Py"

# ---------------------------------------------------------------------------
# 2. Files. The engine goes under System\. Inbox\ is never touched.
# ---------------------------------------------------------------------------

foreach ($f in @("engine\pad_intake.py", "engine\catch.py", "engine\test_intake.py")) {
    if (-not (Test-Path "$Src\$f")) {
        Write-Error "missing $f next to this installer. Unpack the whole folder and run it from there."
    }
}

New-Item -ItemType Directory -Force -Path "$CatchHome\Inbox" | Out-Null
New-Item -ItemType Directory -Force -Path "$CatchHome\System\engine" | Out-Null
Copy-Item "$Src\engine\pad_intake.py"  "$CatchHome\System\engine\" -Force
Copy-Item "$Src\engine\catch.py"       "$CatchHome\System\engine\" -Force
Copy-Item "$Src\engine\test_intake.py" "$CatchHome\System\engine\" -Force

Write-Host "Folder      $CatchHome"

# ---------------------------------------------------------------------------
# 3. Scaffolding. Create-only: init never overwrites a file that exists.
# ---------------------------------------------------------------------------

$initArgs = $pyArgs + @("$CatchHome\System\engine\catch.py", "init")
& $pyExe @initArgs | Out-Null

# ---------------------------------------------------------------------------
# 4. The launcher. Absolute paths baked in, so it works from any directory and
#    does not care what python is first on PATH later.
# ---------------------------------------------------------------------------

New-Item -ItemType Directory -Force -Path $BinDir | Out-Null
$shim = "@echo off`r`n`"$pyExe`" $pyRest `"$CatchHome\System\engine\catch.py`" %*`r`n"
Set-Content -Path "$BinDir\catch.cmd" -Value $shim -Encoding ASCII -NoNewline

Write-Host "Command     $BinDir\catch.cmd"

# ---------------------------------------------------------------------------
# 5. PATH. The user PATH, appended once. Never the machine PATH: this install
#    needs no administrator and does not ask for one.
# ---------------------------------------------------------------------------

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not $userPath) { $userPath = "" }
$onPath = ($userPath -split ";") -contains $BinDir

if (-not $onPath) {
    $new = if ($userPath.TrimEnd(";")) { $userPath.TrimEnd(";") + ";" + $BinDir } else { $BinDir }
    [Environment]::SetEnvironmentVariable("Path", $new, "User")
    Write-Host "PATH        added for your user account"
} else {
    Write-Host "PATH        already set"
}

# ---------------------------------------------------------------------------
# 6. Prove it. An installer that reports success without capturing anything is
#    the exact failure this whole system was built to stop.
# ---------------------------------------------------------------------------

Write-Host ""
$docArgs = $pyArgs + @("$CatchHome\System\engine\catch.py", "doctor")
& $pyExe @docArgs
if ($LASTEXITCODE -ne 0) {
    Write-Error "the install did not pass its own check. Nothing above is safe to rely on."
}

Write-Host ""
if (-not $onPath) {
    Write-Host "Open a new terminal window, then try:"
} else {
    Write-Host "Try:"
}
Write-Host ""
Write-Host '    catch "the first thing worth keeping"'
Write-Host "    catch status"
Write-Host ""
