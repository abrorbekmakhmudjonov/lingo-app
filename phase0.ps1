# Phase 0 in one command:
#   .\phase0.ps1              full eval (10 topics x 3 levels x pairs in settings)
#   .\phase0.ps1 -Small       cheap first try (2 topics, A1-A2 only)
#   .\phase0.ps1 -Mock        no API calls, placeholder content
# Asks for your API key (hidden input) the first time, runs the eval, writes the
# report, and opens the rating page in your browser.
param([switch]$Small, [switch]$Mock, [switch]$NoOpen)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$py = Join-Path $root "backend\.venv\Scripts\python.exe"
$env:PYTHONIOENCODING = "utf-8"

if (-not (Test-Path $py)) {
    Write-Host "Setting up Python environment..."
    python -m venv (Join-Path $root "backend\.venv")
    & $py -m pip install -q -e (Join-Path $root "backend[dev]")
}

function Get-ApiKey {
    $envFile = Join-Path $root ".env"
    if (-not (Test-Path $envFile)) { return "" }
    $line = Get-Content $envFile | Where-Object { $_ -match '^\s*ANTHROPIC_API_KEY\s*=' } | Select-Object -First 1
    if (-not $line) { return "" }
    return ($line -split '=', 2)[1].Trim().Trim('"').Trim("'")
}

function Edit-ApiKey([string]$why) {
    $envFile = Join-Path $root ".env"
    if (-not (Test-Path $envFile)) { Copy-Item (Join-Path $root ".env.example") $envFile }
    Write-Host ""
    Write-Host "$why Notepad is opening .env:"
    Write-Host "  1. Put your key right after ANTHROPIC_API_KEY=   (one line, no spaces, no quotes)"
    Write-Host "     It starts with sk-ant-api03-  (create one: https://platform.claude.com/settings/keys)"
    Write-Host "  2. Save (Ctrl+S) and close Notepad. The run continues by itself."
    Start-Process notepad.exe -ArgumentList "`"$envFile`"" -Wait
    if (-not (Get-ApiKey)) {
        Write-Host "Still no key in $envFile. Add it and run this script again."
        exit 1
    }
}

if (-not $Mock -and -not (Get-ApiKey)) { Edit-ApiKey "No API key yet." }

for ($try = 1; ; $try++) {
    $runId = (Get-Date -Format "yyyyMMdd-HHmmss") + $(if ($Mock) { "-mock" } else { "" })
    $out = Join-Path $root "evals\runs\$runId"
    $runArgs = @((Join-Path $root "evals\run.py"), "--out", $out)
    if ($Small) { $runArgs += @("--topics", "2", "--levels", "A1-A2") }
    if ($Mock)  { $runArgs += "--mock" }

    & $py @runArgs
    if ($LASTEXITCODE -eq 3 -and $try -lt 3) { Edit-ApiKey "The key was rejected."; continue }
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    break
}
& $py (Join-Path $root "evals\report.py") $out | Out-Null
Write-Host "Report: $out\report.md"

# Serve evals/ for the rating page (reuses the server if it is already running).
$port = 8765
$listening = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
if (-not $listening) {
    Start-Process -WindowStyle Hidden $py -ArgumentList @("-m", "http.server", "$port", "--bind", "127.0.0.1", "--directory", (Join-Path $root "evals"))
    Start-Sleep -Milliseconds 800
}
$url = "http://127.0.0.1:$port/rate.html?results=runs/$runId/results.json"
Write-Host "Rating page: $url"
if (-not $NoOpen) { Start-Process $url }
Write-Host "After rating, save the ratings JSON into $out and run:"
Write-Host "  $py evals\report.py $out"
