@echo off
REM Batch file to run wipe_windows.ps1 in PowerShell
powershell -ExecutionPolicy Bypass -File "%~dp0wipe_windows.ps1" -DevicePath "%1" -MediaType "%2"