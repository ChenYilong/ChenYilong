#!/usr/bin/env bash
# host only, no lock needed: starts the CPU sampler (one line per 5 s into <LOGS>/r43/cpu-sampler-E-eea451752.txt). Start it ~4 min before the first lock (idle check needs 3 min of samples).
rm -f <LOGS>/r43/sampler-E.stop
powershell -NoProfile -Command "Start-Process -FilePath powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','<LOGS>\r43\sampler-E-supervisor.ps1' -WindowStyle Hidden"
sleep 12; tail -n 2 <LOGS>/r43/cpu-sampler-E-eea451752.txt
