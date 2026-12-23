# usage: powershell -NoProfile -File load.ps1 start <N> | stop | list      deliberate load for run D: N busy-loop python processes at Normal priority.
# Only the processes started here are touched: their pids are written to load-pids-cf3713ebc.txt and stop ends exactly those pids (and only if they are still python.exe).
param([string]$Action, [int]$N = 0)
$pf = '<LOGS>\r37\load-pids-cf3713ebc.txt'
$py = '<HOME>\AppData\Local\Programs\Python\Python312\python.exe'
switch ($Action) {
  'start' { for ($i = 0; $i -lt $N; $i++) { $p = Start-Process -FilePath $py -ArgumentList '-c', '"while True: pass"' -WindowStyle Hidden -PassThru; Add-Content $pf ('{0} START pid={1} {2}' -f (Get-Date -Format 'yyyy-MM-ddTHH:mm:ss.fffzzz'), $p.Id, $p.PriorityClass) } }
  'stop'  { foreach ($l in (Get-Content $pf | Where-Object { $_ -match 'START pid=(\d+)' })) { $null = $l -match 'pid=(\d+)'; $id = [int]$Matches[1]
              $pr = Get-Process -Id $id -ErrorAction SilentlyContinue
              if ($pr -and $pr.ProcessName -eq 'python') { Stop-Process -Id $id -Force; Add-Content $pf ('{0} STOP pid={1}' -f (Get-Date -Format 'yyyy-MM-ddTHH:mm:ss.fffzzz'), $id) } } }
  'list'  { foreach ($l in (Get-Content $pf | Where-Object { $_ -match 'START pid=(\d+)' })) { $null = $l -match 'pid=(\d+)'; $id = [int]$Matches[1]; $pr = Get-Process -Id $id -ErrorAction SilentlyContinue; '{0} alive={1}' -f $id, [bool]$pr } }
}

