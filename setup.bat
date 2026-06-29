@echo off
echo ========================================
echo IndiaMART Voice Agent - Quick Setup
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.10 or higher
    pause
    exit /b 1
)

echo [1/5] Installing dependencies...
cd backend
pip install -r requirements.txt

echo.
echo [2/5] Checking API key configuration...
cd ..
if not exist .env (
    echo WARNING: .env file not found
    echo Please create .env file and add your API key:
    echo IM_LLM_API_KEY=your-api-key-here
    echo.
    pause
    exit /b 1
)

echo.
echo [3/5] Ready to generate SOPs...
echo This will analyze call transcripts and create SOPs.
echo It may take a few minutes.
echo.
set /p continue="Generate SOPs now? (y/n): "
if /i "%continue%"=="y" (
    cd backend
    python sop_generator.py
    cd ..
) else (
    echo Skipping SOP generation. You can run it later with:
    echo   cd backend
    echo   python sop_generator.py
)

echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Start the backend:
echo    cd backend
echo    python main.py
echo.
echo 2. Open browser to:
echo    http://localhost:8000
echo.
echo 3. Click microphone and start talking!
echo.
pause
