# Restarts sampler-E.ps1 when it ends; the GAP line is written by the sampler itself at its start.
# usage: powershell -NoProfile -File sampler-E-supervisor.ps1   (stop: create <LOGS>\r43\sampler-E.stop, then end the processes)
while (-not (Test-Path '<LOGS>\r43\sampler-E.stop')) {
    $p = Start-Process -FilePath powershell -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', '<LOGS>\r43\sampler-E.ps1' -WindowStyle Hidden -PassThru
    Set-Content -Path '<LOGS>\r43\sampler.pid' -Value $p.Id
    $p.WaitForExit()
    Start-Sleep -Milliseconds 500
}
