[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$BackendRoot,
    [Parameter(Mandatory = $true)]
    [string]$UniverseCsv,
    [string[]]$Feed = @(),
    [string[]]$ApiSymbol = @(),
    [ValidateRange(1, 20)] [int]$ApiMaxPages = 1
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
foreach ($symbol in $ApiSymbol) {
    if ($symbol -notmatch '^[A-Za-z0-9.^-]{1,16}
$logDirectory = Join-Path $BackendRoot "logs"
New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
$logFile = Join-Path $logDirectory "market-intelligence-scheduler.log"
if ((Test-Path -LiteralPath $logFile) -and (Get-Item -LiteralPath $logFile).Length -gt 10MB) {
    $archive = "$logFile.$(Get-Date -Format yyyyMMdd-HHmmss)"
    Move-Item -LiteralPath $logFile -Destination $archive
    Get-ChildItem -LiteralPath $logDirectory -Filter "market-intelligence-scheduler.log.*" |
        Sort-Object LastWriteTime -Descending |
        Select-Object -Skip 5 |
        Remove-Item -Force
}

$pythonArgs = @(
    "-m",
    "scripts.market.run_market_intelligence_nightly",
    "--universe-csv", $csvPath,
    "--source-url", "https://www.idx.co.id/id/data-pasar/data-saham/daftar-saham",
    "--schedule"
)
foreach ($symbol in $ApiSymbol) {
    $pythonArgs += @("--api-symbol", $symbol.ToUpperInvariant())
}
if ($ApiSymbol.Count -gt 0) {
    $pythonArgs += @("--api-max-pages", [string]$ApiMaxPages)
}
foreach ($feedUrl in $Feed) {
    $parsedFeed = $null
    if (-not [Uri]::TryCreate($feedUrl, [UriKind]::Absolute, [ref]$parsedFeed) -or $parsedFeed.Scheme -ne "https") {
        throw "RSS/Atom feed harus menggunakan URL HTTPS: $feedUrl"
    }
    $pythonArgs += @("--feed", $feedUrl)
}

"[$(Get-Date -Format o)] Starting NewbieStocks Market Intelligence scheduler." | Out-File -FilePath $logFile -Append -Encoding utf8
& $python @pythonArgs *>> $logFile
$exitCode = $LASTEXITCODE
"[$(Get-Date -Format o)] Scheduler exited with code $exitCode." | Out-File -FilePath $logFile -Append -Encoding utf8
exit $exitCode
) { throw "Kode saham Api.co.id tidak valid: $symbol" }
}

$logDirectory = Join-Path $BackendRoot "logs"
New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
$logFile = Join-Path $logDirectory "market-intelligence-scheduler.log"
if ((Test-Path -LiteralPath $logFile) -and (Get-Item -LiteralPath $logFile).Length -gt 10MB) {
    $archive = "$logFile.$(Get-Date -Format yyyyMMdd-HHmmss)"
    Move-Item -LiteralPath $logFile -Destination $archive
    Get-ChildItem -LiteralPath $logDirectory -Filter "market-intelligence-scheduler.log.*" |
        Sort-Object LastWriteTime -Descending |
        Select-Object -Skip 5 |
        Remove-Item -Force
}

$pythonArgs = @(
    "-m",
    "scripts.market.run_market_intelligence_nightly",
    "--universe-csv", $csvPath,
    "--source-url", "https://www.idx.co.id/id/data-pasar/data-saham/daftar-saham",
    "--schedule"
)
foreach ($feedUrl in $Feed) {
    $parsedFeed = $null
    if (-not [Uri]::TryCreate($feedUrl, [UriKind]::Absolute, [ref]$parsedFeed) -or $parsedFeed.Scheme -ne "https") {
        throw "RSS/Atom feed harus menggunakan URL HTTPS: $feedUrl"
    }
    $pythonArgs += @("--feed", $feedUrl)
}

"[$(Get-Date -Format o)] Starting NewbieStocks Market Intelligence scheduler." | Out-File -FilePath $logFile -Append -Encoding utf8
& $python @pythonArgs *>> $logFile
$exitCode = $LASTEXITCODE
"[$(Get-Date -Format o)] Scheduler exited with code $exitCode." | Out-File -FilePath $logFile -Append -Encoding utf8
exit $exitCode
