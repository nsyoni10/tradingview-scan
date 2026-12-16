@echo off
chcp 65001 >nul
cd /d "%~dp0"
python clean_green.py clean
pause
