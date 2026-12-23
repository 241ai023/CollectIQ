$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$exe = Join-Path $repoRoot '.venv\Scripts\pythonw.exe'
if (!(Test-Path $exe)) { throw 'Run Start.bat first' }
$action = New-ScheduledTaskAction -Execute $exe -Argument '-m collectiq.services.scheduler' -WorkingDirectory $repoRoot
$trigger = New-ScheduledTaskTrigger -Daily -At 9am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'CollectIQ Daily 05' -Action $action -Trigger $trigger -Settings $settings -User ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name)
