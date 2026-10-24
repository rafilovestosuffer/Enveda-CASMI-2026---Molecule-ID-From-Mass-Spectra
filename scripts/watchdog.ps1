# SUPERSEDED (24 Oct 10:00 UTC) by scripts/supervisor.sh; kept for reference. Watchdog (24 Oct 2026, D-2026-10-24-13; PowerShell since 09:40 UTC because schtasks.exe called from MSYS bash hung when Task
# Scheduler started the bash watchdog). Task Scheduler EnvedaWatchdog runs this every 10 min (5-min limit, IgnoreNew): for each
# chain in tmp\chains\managed.txt ("name|script args") without tmp\chains\<name>.done, (re)create its task EnvedaCh_<name>
# (bash -l scripts/run_chain.sh <name> <script args>; runs on battery, no time limit) and start it unless it is Running.
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\Rafi\Desktop\ENVEDA-CASMI'
$log = Join-Path $root 'reports\post_reset_push.log'
$bash = 'C:\Users\Rafi\Desktop\Git\usr\bin\bash.exe'
function Say($m) { Add-Content -Path $log -Value ("{0} {1}" -f (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'), $m) -Encoding utf8 }
foreach ($line in Get-Content (Join-Path $root 'tmp\chains\managed.txt')) {
  if (-not $line.Trim()) { continue }
  $n, $cmd = $line.Trim().Split('|', 2)
  if (Test-Path (Join-Path $root "tmp\chains\$n.done")) { continue }
  $tn = "EnvedaCh_$n"
  $t = Get-ScheduledTask -TaskName $tn -ErrorAction SilentlyContinue
  if (-not $t) {
    # hidden launcher (C:\Users\Rafi\.claude\rules\windows-scheduled-tasks.md): a direct bash.exe action opens a console window
    $a = New-ScheduledTaskAction -Execute 'C:\Windows\System32\wscript.exe' -Argument "//B //Nologo C:\Users\Rafi\tools\run-hidden.vbs $bash -l C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/run_chain.sh $n $cmd"
    $s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
    Register-ScheduledTask -TaskName $tn -Action $a -Settings $s -Force | Out-Null
    $t = Get-ScheduledTask -TaskName $tn -ErrorAction SilentlyContinue
  }
  if ($t -and $t.State -ne 'Running') {
    Start-ScheduledTask -TaskName $tn
    Say ("watchdog: started {0} (task {1}, was {2})" -f $n, $tn, $t.State)
  }
}
