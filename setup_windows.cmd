@echo off
setlocal
cd /d "%~dp0"
py -3.11 --version >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.11 from python.org and enable the Python launcher.
  exit /b 1
)
where npm >nul 2>&1
if errorlevel 1 (
  echo Install Node.js 22 LTS or a compatible Node.js 20 LTS release.
  exit /b 1
)
if not exist .venv\Scripts\python.exe py -3.11 -m venv .venv
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements-next.txt
if errorlevel 1 exit /b 1
if not exist .env copy .env.example .env >nul
pushd frontend
call npm install
if errorlevel 1 (popd & exit /b 1)
call npm run build
if errorlevel 1 (popd & exit /b 1)
popd
.venv\Scripts\python.exe -m pytest -q
if errorlevel 1 exit /b 1
echo Setup complete. Configure GROQ_API_KEY locally, build the semantic index, then run the two servers.
