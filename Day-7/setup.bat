@echo off
cd /d "%~dp0"
where python >nul 2>&1 || (echo Install Python 3.12 and add it to PATH. & exit /b 1)
if not exist .venv\Scripts\python.exe python -m venv .venv
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
if not exist .env copy .env.example .env
 echo Setup complete. Edit .env with your Groq API key, then run run.bat.
