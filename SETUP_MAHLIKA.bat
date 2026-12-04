@echo off
title MAHLIKA Setup
cd /d "%~dp0"
python --version
if errorlevel 1 (echo Python 3 is required. Install it from https://www.python.org/downloads/ and enable Add Python to PATH.& pause & exit /b 1)
echo MAHLIKA requires no pip packages, API keys, subscriptions or payment details for this starter.
echo Setup check complete.
pause
