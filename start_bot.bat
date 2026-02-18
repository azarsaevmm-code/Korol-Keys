@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ===================================
echo     Запуск Telegram-бота...
echo ===================================
python main.py
echo.
echo ----------- ОШИБКА (если есть) -----------
pause
