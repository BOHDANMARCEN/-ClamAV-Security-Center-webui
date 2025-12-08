@echo off
chcp 65001 >nul
cls

echo ================================================
echo   ClamAV Security Center WebUI
echo   Запуск Gradio додатку
echo ================================================
echo.

REM Перевірка наявності Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] ПОМИЛКА: Python не знайдено!
    echo.
    echo Встановіть Python 3.7 або новіший з python.org
    echo Або запустіть install.bat для автоматичного встановлення
    echo.
    pause
    exit /b 1
)

echo [+] Python знайдено
echo.

REM Перевірка наявності pip
pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] ПОМИЛКА: pip не знайдено!
    echo.
    echo Запустіть install.bat для встановлення всіх компонентів
    echo.
    pause
    exit /b 1
)

echo [+] pip знайдено
echo.

REM Перевірка наявності requirements.txt
if not exist "requirements.txt" (
    echo [!] ПОМИЛКА: requirements.txt не знайдено!
    echo.
    echo Переконайтеся, що ви запускаєте скрипт з кореневої
    echo директорії проекту
    echo.
    pause
    exit /b 1
)

REM Перевірка та встановлення залежностей
echo Перевіряю залежності...
pip show gradio >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [*] Gradio не знайдено, встановлюю залежності...
    echo.
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo.
        echo [!] ПОМИЛКА: Не вдалося встановити залежності!
        echo.
        echo Спробуйте запустити install.bat для повної інсталяції
        echo.
        pause
        exit /b 1
    )
    echo.
    echo [+] Залежності встановлено
) else (
    echo [+] Залежності встановлені
)

echo.

REM Перевірка наявності app.py
if not exist "app.py" (
    echo [!] ПОМИЛКА: app.py не знайдено!
    echo.
    echo Переконайтеся, що ви запускаєте скрипт з кореневої
    echo директорії проекту
    echo.
    pause
    exit /b 1
)

echo ================================================
echo   Запускаю ClamAV Security Center WebUI...
echo ================================================
echo.
echo Відкрийте браузер за адресою:
echo   http://localhost:7860
echo.
echo Для зупинки натисніть Ctrl+C
echo.
echo ================================================
echo.

REM Запуск додатку
python app.py

REM Якщо додаток завершився з помилкою
if %errorlevel% neq 0 (
    echo.
    echo [!] Додаток завершився з помилкою
    echo.
    echo Перевірте:
    echo   1. Чи встановлені всі залежності (запустіть install.bat)
    echo   2. Чи налаштований ClamAV (перевірте змінну CLAMAV_DIR)
    echo   3. Чи не зайнятий порт 7860
    echo.
)

pause
