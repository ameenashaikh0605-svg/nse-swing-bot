@echo off
title Swing Trade bot
cd /d "%~dp0"
set "PY="
for /d %%D in ("%LOCALAPPDATA%\Python\pythoncore-3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
if not defined PY for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" set "PY=%%D\python.exe"
if not defined PY (py -3 --version >nul 2>nul && set "PY=py -3")
if not defined PY (
  echo Could not find Python on this laptop.
  pause
  exit /b 1
)
if "%PY%"=="py -3" (py -3 run_local.py) else ("%PY%" run_local.py)
pause
