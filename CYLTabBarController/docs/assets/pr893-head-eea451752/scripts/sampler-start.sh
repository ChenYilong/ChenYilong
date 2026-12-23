#!/usr/bin/env bash
# host only, no lock needed: starts the CPU sampler (one line per 5 s into <LOGS>/r43/cpu-sampler-eea451752.txt). Start it ~4 min before the first lock (idle check needs 3 min of samples).
rm -f <LOGS>/r43/sampler.stop
powershell -NoProfile -Command "Start-Process -FilePath powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','<LOGS>\r43\sampler-supervisor.ps1' -WindowStyle Hidden"
sleep 12; tail -n 2 <LOGS>/r43/cpu-sampler-eea451752.txt
