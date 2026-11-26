[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$BackendRoot,
    [string]$Query = "Indonesia saham",
    [ValidateRange(5, 120)] [int]$IntervalMinutes = 15,
    [string[]]$Feed = @()
)

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $BackendRoot
$python = Join-Path $BackendRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Python virtual environment tidak ditemukan: $python"
}
if ($Query.Trim().Length -lt 2 -or $Query.Trim().Length -gt 200) {
    throw "Query GDELT harus 2–200 karakter."
}
foreach ($feedUrl in $Feed) {
    $parsedFeed = $null
    if (-not [Uri]::TryCreate($feedUrl, [UriKind]::Absolute, [ref]$parsedFeed) -or $parsedFeed.Scheme -ne "https") {
        throw "RSS/Atom feed harus menggunakan URL HTTPS: $feedUrl"
    }
}

$logDirectory = Join-Path $BackendRoot "logs"
New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
$logFile = Join-Path $logDirectory "news-worker.log"
if ((Test-Path -LiteralPath $logFile) -and (Get-Item -LiteralPath $logFile).Length -gt 10MB) {
    $archive = "$logFile.$(Get-Date -Format yyyyMMdd-HHmmss)"
    Move-Item -LiteralPath $logFile -Destination $archive
    Get-ChildItem -LiteralPath $logDirectory -Filter "news-worker.log.*" |
        Sort-Object LastWriteTime -Descending |
        Select-Object -Skip 5 |
        Remove-Item -Force
}

$pythonArgs = @("-m", "scripts.news.news_worker", "--query", $Query, "--interval-minutes", [string]$IntervalMinutes)
foreach ($feedUrl in $Feed) {
    $pythonArgs += @("--feed", $feedUrl)
}
"[$(Get-Date -Format o)] Starting NewbieStocks news worker." | Out-File -FilePath $logFile -Append -Encoding utf8
& $python @pythonArgs *>> $logFile
$exitCode = $LASTEXITCODE
"[$(Get-Date -Format o)] News worker exited with code $exitCode." | Out-File -FilePath $logFile -Append -Encoding utf8
exit $exitCode
