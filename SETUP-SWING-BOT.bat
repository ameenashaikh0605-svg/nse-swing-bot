@echo off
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
echo Installing the Python packages the swing bot needs (one time)...
if "%PY%"=="py -3" (py -3 -m pip install -r requirements.txt) else ("%PY%" -m pip install -r requirements.txt)
if "%PY%"=="py -3" (py -3 run_local.py setup) else ("%PY%" run_local.py setup)
echo.
set /p AUTO=Start the swing bot automatically when Windows starts? (Y/N): 
if /i "%AUTO%"=="Y" (
  powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup')+'\Swing Trade bot.lnk'); $s.TargetPath='%~dp0START-SWING-BOT.bat'; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7; $s.Save()"
  echo Added to Startup.
)
echo Now double-click START-SWING-BOT.bat.
pause
