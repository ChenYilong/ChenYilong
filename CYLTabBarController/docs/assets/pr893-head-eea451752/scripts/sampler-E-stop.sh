#!/usr/bin/env bash
# ends only the supervisor and sampler whose command line names <LOGS>\r43
touch <LOGS>/r43/sampler-E.stop
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { \$_.Name -eq 'powershell.exe' -and \$_.CommandLine -match 'r43.(sampler-E|sampler-E-supervisor)\.ps1' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force; 'ended ' + \$_.ProcessId }"
