# Emergency stop of the load, only if controller43.py died without cleaning up. Ends a pid ONLY if it is in the START lines of the pid file without an
# END line, is python.exe with the command line 'while True: pass', and was created after the START time minus 10 s. Prints every decision.
param([string]$Label)
$pf = "<LOGS>\r43\controller-pids-$Label-eea451752.txt"
$lines = Get-Content $pf
$starts = (at){}; foreach ($l in $lines) { if ($l -match '^(\S+) START pid=(\d+)') { $starts[[int]$Matches[2]] = [datetime]$Matches[1] } elseif ($l -match 'END pid=(\d+)') { $starts.Remove([int]$Matches[1]) } }
foreach ($id in $starts.Keys) {
  $p = Get-CimInstance Win32_Process -Filter "ProcessId=$id" -ErrorAction SilentlyContinue
  if ($p -and $p.Name -eq 'python.exe' -and $p.CommandLine -match 'while True: pass' -and $p.CreationDate -ge $starts[$id].AddSeconds(-10)) { Stop-Process -Id $id -Force; "ENDED pid=$id" ; Add-Content $pf ("{0} END pid={1} (load-kill43)" -f (Get-Date -Format o), $id) }
  else { "LEFT ALONE pid=$id (not alive or not matching)" }
}
