@echo off
echo ========================================
echo  NHAI DPR Review System - Setup
echo ========================================

echo.
echo [1/4] Creating data directories...
mkdir data\uploads 2>nul
mkdir data\reports 2>nul
echo Done.

echo.
echo [2/4] Setting up Python backend...
cd backend
python -m venv venv
call venv\Scripts\activate.bat
pip install -r requirements.txt
if not exist .env (
    copy .env.example .env
    echo Created .env from template. Edit it to add API keys.
) else (
    echo .env already exists, skipping.
)
cd ..

echo.
echo [3/4] Setting up React frontend...
cd frontend
call npm install
cd ..

echo.
echo [4/4] Setup complete!
echo.
echo To start the system:
echo   Backend:  cd backend ^& venv\Scripts\activate ^& uvicorn app.main:app --reload --port 8000
echo   Frontend: cd frontend ^& npm run dev
echo.
echo Backend API docs: http://localhost:8000/api/docs
echo Frontend UI:      http://localhost:3000
echo.
pause
