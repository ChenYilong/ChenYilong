# Restarts sampler.ps1 when it ends; the GAP line is written by the sampler itself at its start.
# usage: powershell -NoProfile -File sampler-supervisor.ps1   (stop: create <LOGS>\r37\sampler.stop, then end the processes)
while (-not (Test-Path '<LOGS>\r37\sampler.stop')) {
    $p = Start-Process -FilePath powershell -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', '<LOGS>\r37\sampler.ps1' -WindowStyle Hidden -PassThru
    Set-Content -Path '<LOGS>\r37\sampler.pid' -Value $p.Id
    $p.WaitForExit()
    Start-Sleep -Milliseconds 500
}
