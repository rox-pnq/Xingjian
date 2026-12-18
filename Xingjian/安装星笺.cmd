@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
python -I -B "%~dp0install.py"
pause
