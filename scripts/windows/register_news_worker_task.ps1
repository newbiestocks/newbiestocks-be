[CmdletBinding()]
param(
    [string]$TaskName = "NewbieStocks-News-Worker",
    [string]$Query = "Indonesia saham",
    [ValidateRange(5, 120)] [int]$IntervalMinutes = 15,
    [string[]]$Feed = @(),
    [switch]$StartNow
)

$ErrorActionPreference = "Stop"
$backendRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$python = Join-Path $backendRoot ".venv\Scripts\python.exe"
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

$runner = Join-Path $PSScriptRoot "run_news_worker.ps1"
$powerShell = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
$identity = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$actionParts = @(
    "-NoProfile", "-ExecutionPolicy", "Bypass",
    "-File", ('"' + $runner + '"'),
    "-BackendRoot", ('"' + $backendRoot + '"'),
    "-Query", ('"' + $Query + '"'),
    "-IntervalMinutes", [string]$IntervalMinutes
)
if ($Feed.Count -gt 0) {
    $actionParts += "-Feed"
    foreach ($feedUrl in $Feed) {
        $actionParts += ('"' + $feedUrl + '"')
    }
}
$action = New-ScheduledTaskAction -Execute $powerShell -Argument ($actionParts -join " ") -WorkingDirectory $backendRoot
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $identity
$principal = New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5) -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description "NewbieStocks GDELT/RSS news worker, default interval 15 minutes." -Force | Out-Null
Write-Host "Task terdaftar: $TaskName"
Write-Host "Worker berjalan setiap $IntervalMinutes menit selama sesi login."
Write-Host "Feed RSS/Atom: $($Feed.Count). Pastikan hak penggunaan/redistribusi sudah ditinjau."
Write-Host "Log: $(Join-Path $backendRoot 'logs\news-worker.log')"
if ($StartNow) {
    Start-ScheduledTask -TaskName $TaskName
    Write-Host "Task dimulai. Periksa log untuk status proses."
}
