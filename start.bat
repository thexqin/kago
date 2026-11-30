@echo off
rem Start kago: local KataGo review page. Everything runs from this folder.
rem First run: creates .venv, downloads KataGo and its networks into engine\ (about 200 MB), and KataGo tunes itself
rem for your GPU. Later runs start in seconds.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Creating local venv in .venv ...
  py -3 -m venv .venv 2>nul || python -m venv .venv || (echo Python 3 not found. Install it from python.org, then run start.bat again. & pause & exit /b 1)
)
".venv\Scripts\python.exe" get_engine.py || (pause & exit /b 1)
".venv\Scripts\python.exe" server.py %*
pause
