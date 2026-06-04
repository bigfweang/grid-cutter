param(
    [string]$RuntimeRootOverride = "",
    [switch]$NoPauseOnError
)

$ErrorActionPreference = "Stop"

function Text {
    param([string]$Base64)
    return [System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($Base64))
}

function Show-ErrorAndExit {
    param(
        [string]$Message,
        [int]$Code = 1
    )

    Write-Host ""
    Write-Host (Text "R3JpZCBDdXR0ZXIg5ZCv5Yqo5aSx6LSl77ya") -ForegroundColor Red
    Write-Host $Message -ForegroundColor Yellow
    Write-Host ""
    if (-not $NoPauseOnError) {
        Write-Host (Text "5oyJ5Lu75oSP6ZSu5YWz6Zet56qX5Y+jLi4u")
        $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
    }
    exit $Code
}

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
if ($RuntimeRootOverride) {
    $RuntimeRoot = $RuntimeRootOverride
} else {
    $RuntimeRoot = Join-Path $ProjectRoot ".runtime"
}
$TclLibrary = Join-Path $RuntimeRoot "python-tcl\tcl8.6"
$TkLibrary = Join-Path $RuntimeRoot "python-tcl\tk8.6"
$BundledPython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$MainScript = Join-Path $ProjectRoot "main.py"

if (-not (Test-Path $MainScript)) {
    Show-ErrorAndExit (Text "5om+5LiN5YiwIG1haW4ucHnjgILor7fnoa7orqTlkK/liqjmlofku7bku43mlL7lnKggR3JpZCBDdXR0ZXIg6aG555uu5qC555uu5b2V44CC")
}

$PythonCommand = $null
$PythonArgs = @()
$UsesBundledPython = $false

if (Test-Path $BundledPython) {
    $PythonCommand = $BundledPython
    $UsesBundledPython = $true
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $PythonCommand = "python"
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $PythonCommand = "py"
    $PythonArgs = @("-3")
} else {
    Show-ErrorAndExit (Text "5rKh5pyJ5om+5Yiw5Y+v55So55qEIFB5dGhvbuOAguivt+WuieijhSBQeXRob27vvIzmiJblnKggQ29kZXgg6YeM6YeN5paw5YeG5aSH6L+Q6KGM546v5aKD44CC")
}

if ($UsesBundledPython) {
    if (-not (Test-Path $TclLibrary) -or -not (Test-Path $TkLibrary)) {
        $message = (Text "5om+5LiN5YiwIFRraW50ZXIg6L+Q6KGM6LWE5rqQ55uu5b2V77ya") + "$RuntimeRoot\python-tcl" + (Text "44CC6K+35LiN6KaB55u05o6l6L+Q6KGMIG1haW4ucHnvvJvpnIDopoHlhYjmgaLlpI0gLnJ1bnRpbWUg6L+Q6KGM6LWE5rqQ44CC")
        Show-ErrorAndExit $message
    }

    $env:TCL_LIBRARY = $TclLibrary
    $env:TK_LIBRARY = $TkLibrary
}

Set-Location $ProjectRoot

try {
    & $PythonCommand @PythonArgs "-c" "import tkinter, PIL, numpy"
    if ($LASTEXITCODE -ne 0) {
        Show-ErrorAndExit (Text "UHl0aG9uIOS+nei1luajgOafpeWksei0peOAguivt+ehruiupOW3suWuieijhSByZXF1aXJlbWVudHMudHh0IOmHjOeahOS+nei1luOAgg==")
    }

    & $PythonCommand @PythonArgs $MainScript
    if ($LASTEXITCODE -ne 0) {
        $message = (Text "56iL5bqP5bey6YCA5Ye677yM6YCA5Ye656CB77ya") + $LASTEXITCODE + (Text "44CC")
        Show-ErrorAndExit $message
    }
} catch {
    Show-ErrorAndExit $_.Exception.Message
}
