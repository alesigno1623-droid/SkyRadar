$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Eseguire prima AVVIA_SKI_RADAR.bat' }
$action = New-ScheduledTaskAction -Execute $python -Argument ('"' + (Join-Path $root 'collector.py') + '"') -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Friday -At 8am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'SkiRadarWeekly' -Action $action -Trigger $trigger -Settings $settings -Force
Write-Host 'Ski Radar: scansione settimanale registrata.'
