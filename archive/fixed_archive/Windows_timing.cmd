@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv-win\Scripts\python.exe" py -3.12 -m venv .venv-win
if errorlevel 1 goto failed
set "PY=.venv-win\Scripts\python.exe"
"%PY%" -m pip install -r requirements-long.txt
if errorlevel 1 goto failed
"%PY%" replicate.py smoke --host win2
if errorlevel 1 goto failed
"%PY%" replicate.py timing --host win2
if errorlevel 1 goto failed
echo Results saved to scratch\live_win2.zip
pause
exit /b 0
:failed
echo Check Python 3.12 and compatible dependencies. For the full experiment use WSL2.
pause
exit /b 1
