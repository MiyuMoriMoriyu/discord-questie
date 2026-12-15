@echo off
where py >nul 2>nul
if errorlevel 1 (python "%~dp0quest.py") else (py -3 "%~dp0quest.py")
if errorlevel 1 pause
