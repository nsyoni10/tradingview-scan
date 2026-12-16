@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist leaders_out mkdir leaders_out
python leaders.py run >> leaders_out\log.txt 2>&1
