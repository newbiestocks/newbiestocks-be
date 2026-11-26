[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$UniverseCsv,
    [string]$TaskName = "NewbieStocks-Market-Intelligence",
    [string[]]$Feed = @(),
    [string[]]$ApiSymbol = @(),
    [ValidateRange(1, 20)] [int]$ApiMaxPages = 1,
    [switch]$StartNow
)

$ErrorActionPreference = "Stop"
$backendRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$csvPath = if ([System.IO.Path]::IsPathRooted($UniverseCsv)) {
    $UniverseCsv
} else {
    Join-Path $backendRoot $UniverseCsv
}
if (-not (Test-Path -LiteralPath $csvPath -PathType Leaf)) {
    throw "CSV universe tidak ditemukan: $csvPath"
}
$csvPath = (Resolve-Path -LiteralPath $csvPath).Path

$python = Join-Path $backendRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Python virtual environment tidak ditemukan: $python"
}

$runner = Join-Path $PSScriptRoot "run_market_intelligence_scheduler.ps1"
$powerShell = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
$identity = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

$actionParts = @(
    "-NoProfile",
    "-ExecutionPolicy", "Bypass",
    "-File", ('"' + $runner + '"'),
    "-BackendRoot", ('"' + $backendRoot + '"'),
    "-UniverseCsv", ('"' + $csvPath + '"')
)
if ($ApiSymbol.Count -gt 0) {
    $actionParts += @("-ApiSymbol")
    foreach ($symbol in $ApiSymbol) {
        if ($symbol -notmatch '^[A-Za-z0-9.^-]{1,16}
    $actionParts += "-Feed"
    foreach ($feedUrl in $Feed) {
        $parsedFeed = $null
        if (-not [Uri]::TryCreate($feedUrl, [UriKind]::Absolute, [ref]$parsedFeed) -or $parsedFeed.Scheme -ne "https") {
            throw "RSS/Atom feed harus menggunakan URL HTTPS: $feedUrl"
        }
        $actionParts += ('"' + $feedUrl + '"')
    }
}
$actionArguments = $actionParts -join " "

$action = New-ScheduledTaskAction -Execute $powerShell -Argument $actionArguments -WorkingDirectory $backendRoot
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $identity
$principal = New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5) -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description "NewbieStocks Market Intelligence scheduler (17:00 collection, 20:45 WIB publication)." -Force | Out-Null
Write-Host "Task terdaftar: $TaskName"
Write-Host "Pemicu: saat akun Windows ini login. Task berjalan selama sesi login."
Write-Host "Log: $(Join-Path $backendRoot 'logs\market-intelligence-scheduler.log')"
Write-Host "Catatan: Yahoo Finance tidak diaktifkan. Tanpa sumber harga yang diizinkan, emiten tanpa data akan tetap NO SIGNAL."

if ($StartNow) {
    Start-ScheduledTask -TaskName $TaskName
    Write-Host "Task dimulai. Periksa log untuk status proses."
}
) { throw "Kode saham Api.co.id tidak valid: $symbol" }
        $actionParts += ('"' + $symbol.ToUpperInvariant() + '"')
    }
    $actionParts += @("-ApiMaxPages", [string]$ApiMaxPages)
}
if ($Feed.Count -gt 0) {
    $actionParts += "-Feed"
    foreach ($feedUrl in $Feed) {
        $parsedFeed = $null
        if (-not [Uri]::TryCreate($feedUrl, [UriKind]::Absolute, [ref]$parsedFeed) -or $parsedFeed.Scheme -ne "https") {
            throw "RSS/Atom feed harus menggunakan URL HTTPS: $feedUrl"
        }
        $actionParts += ('"' + $feedUrl + '"')
    }
}
$actionArguments = $actionParts -join " "

$action = New-ScheduledTaskAction -Execute $powerShell -Argument $actionArguments -WorkingDirectory $backendRoot
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $identity
$principal = New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5) -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description "NewbieStocks Market Intelligence scheduler (17:00 collection, 20:45 WIB publication)." -Force | Out-Null
Write-Host "Task terdaftar: $TaskName"
Write-Host "Pemicu: saat akun Windows ini login. Task berjalan selama sesi login."
Write-Host "Log: $(Join-Path $backendRoot 'logs\market-intelligence-scheduler.log')"
Write-Host "Catatan: Yahoo Finance tidak diaktifkan. Tanpa sumber harga yang diizinkan, emiten tanpa data akan tetap NO SIGNAL."

if ($StartNow) {
    Start-ScheduledTask -TaskName $TaskName
    Write-Host "Task dimulai. Periksa log untuk status proses."
}
