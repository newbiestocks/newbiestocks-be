[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$BackendRoot,
    [Parameter(Mandatory = $true)]
    [string]$UniverseCsv
)

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $BackendRoot

$python = Join-Path $BackendRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Python virtual environment tidak ditemukan: $python"
}

$csvPath = if ([System.IO.Path]::IsPathRooted($UniverseCsv)) {
    $UniverseCsv
} else {
    Join-Path $BackendRoot $UniverseCsv
}
if (-not (Test-Path -LiteralPath $csvPath -PathType Leaf)) {
    throw "CSV universe tidak ditemukan: $csvPath"
}
$csvPath = (Resolve-Path -LiteralPath $csvPath).Path

$logDirectory = Join-Path $BackendRoot "logs"
New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
$logFile = Join-Path $logDirectory "market-intelligence-scheduler.log"

$pythonArgs = @(
    "-m",
    "scripts.market.run_market_intelligence_nightly",
    "--universe-csv", $csvPath,
    "--source-url", "https://www.idx.co.id/id/data-pasar/data-saham/daftar-saham",
    "--schedule"
)

"[$(Get-Date -Format o)] Starting NewbieStocks Market Intelligence scheduler." | Out-File -FilePath $logFile -Append -Encoding utf8
& $python @pythonArgs *>> $logFile
$exitCode = $LASTEXITCODE
"[$(Get-Date -Format o)] Scheduler exited with code $exitCode." | Out-File -FilePath $logFile -Append -Encoding utf8
exit $exitCode
