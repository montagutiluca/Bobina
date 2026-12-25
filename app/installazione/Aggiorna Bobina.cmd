@echo off
title Aggiornamento di Bobina
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0installa.ps1" -Aggiorna
echo.
pause
