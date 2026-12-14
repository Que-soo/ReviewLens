@echo off
title ReviewLens - McDonalds Dashboard
setlocal
set "XAMPP_HOME=%XAMPP_HOME%"
if "%XAMPP_HOME%"=="" set "XAMPP_HOME=C:\xampp"
set "REVIEWLENS_DB_NAME=reviewlens_central"
set "PY=%~dp0.venv\Scripts\python.exe"
cd /D "%~dp0"

echo ============================================================
echo  ReviewLens - McDonalds edition
echo ============================================================

netstat -ano | findstr ":3306" | findstr "LISTENING" >nul
if errorlevel 1 (
    if exist "%XAMPP_HOME%\mysql\bin\mysqld.exe" (
        start "" /min "%XAMPP_HOME%\mysql\bin\mysqld.exe" --defaults-file="%XAMPP_HOME%\mysql\bin\my.ini" --standalone
        timeout /t 6 /nobreak >nul
    ) else (
        echo Start MySQL from the XAMPP Control Panel and retry.
        pause
        exit /b 1
    )
)

echo.
echo Preparing the central reviewlens_central database ...
"%PY%" "%~dp0dashboard\setup_central.py"
if errorlevel 1 ( pause & exit /b 1 )

echo.
echo Starting the McDonalds dashboard at http://localhost:8504 ...
"%PY%" -m streamlit run "%~dp0dashboard\app.py" --server.port 8504
