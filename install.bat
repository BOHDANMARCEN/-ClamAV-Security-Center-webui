@echo off
chcp 65001 >nul
cls

echo ================================================
echo   ClamAV Security Center WebUI - Інсталятор
echo ================================================
echo.
echo Цей скрипт встановить всі необхідні компоненти
echo для роботи ClamAV Security Center WebUI
echo.
pause

REM ================================================
REM Перевірка наявності Python
REM ================================================
echo [1/6] Перевірка Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [!] ПОМИЛКА: Python не знайдено!
    echo.
    echo Встановіть Python 3.7 або новіший з python.org
    echo Під час встановлення обов'язково оберіть "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

python --version
echo [+] Python знайдено
echo.

REM ================================================
REM Перевірка наявності pip
REM ================================================
echo [2/6] Перевірка pip...
pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [!] ПОМИЛКА: pip не знайдено!
    echo.
    echo pip повинен бути встановлений разом з Python
    echo Спробуйте перевстановити Python
    echo.
    pause
    exit /b 1
)

pip --version
echo [+] pip знайдено
echo.

REM ================================================
REM Оновлення pip
REM ================================================
echo [3/6] Оновлення pip до останньої версії...
python -m pip install --upgrade pip --quiet
if %errorlevel% neq 0 (
    echo [!] Попередження: Не вдалося оновити pip, продовжуємо...
) else (
    echo [+] pip оновлено
)
echo.

REM ================================================
REM Перевірка наявності requirements.txt
REM ================================================
echo [4/6] Перевірка файлу залежностей...
if not exist "requirements.txt" (
    echo.
    echo [!] ПОМИЛКА: requirements.txt не знайдено!
    echo.
    echo Переконайтеся, що ви запускаєте скрипт з кореневої
    echo директорії проекту
    echo.
    pause
    exit /b 1
)
echo [+] requirements.txt знайдено
echo.

REM ================================================
REM Встановлення залежностей
REM ================================================
echo [5/6] Встановлення Python залежностей...
echo.
echo Встановлюю:
echo   - gradio (веб-інтерфейс)
echo   - matplotlib (графіки)
echo.

pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo [!] ПОМИЛКА: Не вдалося встановити залежності!
    echo.
    echo Спробуйте встановити вручну:
    echo   pip install gradio matplotlib
    echo.
    pause
    exit /b 1
)

echo.
echo [+] Залежності встановлено успішно
echo.

REM ================================================
REM Перевірка наявності ClamAV
REM ================================================
echo [6/6] Перевірка ClamAV...
echo.

REM Перевірка змінної середовища
if defined CLAMAV_DIR (
    set "CLAMAV_PATH=%CLAMAV_DIR%"
    echo [+] Знайдено змінну середовища CLAMAV_DIR: %CLAMAV_DIR%
) else (
    REM Спробувати знайти в поточній директорії
    if exist "clamscan.exe" (
        set "CLAMAV_PATH=%~dp0"
        echo [+] Знайдено ClamAV у поточній директорії
    ) else (
        REM Спробувати стандартний шлях
        if exist "C:\clamav-1.5.1.win.x64\clamscan.exe" (
            set "CLAMAV_PATH=C:\clamav-1.5.1.win.x64"
            echo [+] Знайдено ClamAV у стандартному місці
        ) else (
            echo [!] Попередження: ClamAV не знайдено автоматично
            echo.
            echo Для повної функціональності необхідно:
            echo   1. Встановити ClamAV для Windows
            echo   2. Встановити змінну середовища CLAMAV_DIR
            echo      або розмістити файли у поточній директорії
            echo.
            set "CLAMAV_PATH="
        )
    )
)

if defined CLAMAV_PATH (
    if exist "%CLAMAV_PATH%\clamscan.exe" (
        echo [+] clamscan.exe знайдено
    ) else (
        echo [!] Попередження: clamscan.exe не знайдено
    )
    
    if exist "%CLAMAV_PATH%\freshclam.exe" (
        echo [+] freshclam.exe знайдено
    ) else (
        echo [!] Попередження: freshclam.exe не знайдено
    )
)

echo.

REM ================================================
REM Створення ярлика для запуску (опційно)
REM ================================================
echo Створення ярлика для запуску...
if exist "start_gradio_app.bat" (
    echo [+] Скрипт запуску знайдено: start_gradio_app.bat
) else (
    echo [!] Скрипт запуску не знайдено
)

echo.

REM ================================================
REM Підсумок
REM ================================================
echo ================================================
echo   Інсталяція завершена!
echo ================================================
echo.
echo Встановлено:
echo   [+] Python та pip
echo   [+] Gradio (веб-інтерфейс)
echo   [+] Matplotlib (графіки)
echo.

if defined CLAMAV_PATH (
    echo ClamAV:
    echo   [+] Знайдено за адресою: %CLAMAV_PATH%
    echo.
) else (
    echo ClamAV:
    echo   [!] Не знайдено - встановіть вручну
    echo.
)

echo Для запуску додатку використовуйте:
echo   start_gradio_app.bat
echo.
echo або
echo   python app.py
echo.
echo Після запуску відкрийте браузер:
echo   http://localhost:7860
echo.
echo ================================================
echo.

REM Запит на запуск додатку
set /p RUN_APP="Запустити додаток зараз? (Y/N): "
if /i "%RUN_APP%"=="Y" (
    echo.
    echo Запускаю додаток...
    echo.
    echo Відкрийте браузер за адресою: http://localhost:7860
    echo Для зупинки натисніть Ctrl+C
    echo.
    python app.py
) else (
    echo.
    echo Інсталяція завершена. Можете запустити додаток пізніше.
    echo.
)

pause

