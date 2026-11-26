[CmdletBinding()]
param(
    [string]$TaskName = "NewbieStocks-Market-Intelligence"
)

$ErrorActionPreference = "Stop"
$task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if (-not $task) {
    Write-Host "Task tidak ditemukan: $TaskName"
    return
}
Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
Write-Host "Task dihapus: $TaskName"
