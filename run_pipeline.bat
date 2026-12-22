@echo off
cd /d "%~dp0"
if not exist logs mkdir logs
echo ===== %date% %time% ===== >> logs\pipeline.log
call .venv\Scripts\activate.bat
python -m etl.run >> logs\pipeline.log 2>&1
set CODE=%errorlevel%
echo exit code %CODE% >> logs\pipeline.log
exit /b %CODE%
