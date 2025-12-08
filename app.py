"""
Гравіо веб-інтерфейс для ClamAV з повноцінним меню
"""
import gradio as gr
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import time
import shutil
from pathlib import Path
import json
import os
from clamav_integration import (
    scan_file, scan_directory, update_databases,
    get_database_info, check_clamav_status,
    load_settings, save_settings
)


# Функції для обробки подій
def handle_file_scan(file, recursive, heuristic, official_db_only, progress=gr.Progress()):
    """Обробити сканування файлу"""
    if file is None:
        return "⚠️ Будь ласка, виберіть файл для сканування"

    options = {
        "recursive": recursive,
        "heuristic_alerts": heuristic,
        "official_db_only": official_db_only
    }

    def progress_callback(prog, msg):
        progress(prog, desc=msg)

    success, result = scan_file(file.name, options, progress_callback)
    return result


def handle_directory_scan(directory_path, recursive, heuristic, official_db_only, progress=gr.Progress()):
    """Обробити сканування директорії і оновити всі виходи"""
    if not directory_path or not directory_path.strip():
        empty_plot = create_speed_plot([], "speed_plot.png")
        error_msg = "⚠️ Будь ласка, введіть шлях до директорії"
        return error_msg, error_msg, empty_plot, "", {}, {}, {}

    options = {
        "recursive": recursive,
        "heuristic_alerts": heuristic,
        "official_db_only": official_db_only
    }

    def progress_callback(prog, msg):
        progress(prog, desc=msg)

    try:
        # Припускаємо, що scan_directory повертає (success, result_text, speed_points)
        success, result, speed_points = scan_directory(directory_path.strip(), options, progress_callback)
    except Exception as e:
        # Якщо scan_directory не повертає speed_points, обробляємо помилку
        result = f"Помилка під час сканування: {e}"
        success = False
        speed_points = []


    # Створення графіка швидкості
    speed_img_path = create_speed_plot(speed_points, "speed_plot.png")

    # AI аналіз
    parsed = parse_clamscan_output(result)
    analysis = heuristic_ai_analysis(parsed)

    return result, result, speed_img_path, analysis["summary_text"], analysis, parsed, analysis


def handle_export_json(parsed, analysis):
    """Обработчик экспорта в JSON"""
    try:
        filename = export_json(parsed, analysis)
        return f"JSON збережено: {filename}"
    except Exception as e:
        return f"Помилка експорту JSON: {str(e)}"


def handle_export_txt(parsed, analysis):
    """Обработчик экспорта в TXT"""
    try:
        filename = export_txt(parsed, analysis)
        return f"TXT збережено: {filename}"
    except Exception as e:
        return f"Помилка експорту TXT: {str(e)}"

def parse_clamscan_output(output: str) -> dict:
    """Парсит вывод clamscan в структурированный формат"""
    lines = output.split('\n')
    files = []
    for line in lines:
        if ': ' in line:
            parts = line.split(': ', 1)
            if len(parts) == 2:
                path = parts[0].strip()
                result_extra = parts[1].strip()
                if ' ' in result_extra:
                    result, extra = result_extra.split(' ', 1)
                else:
                    result, extra = result_extra, ""
                files.append({
                    "path": path,
                    "result": result,
                    "extra": extra
                })
    return {"files": files, "raw_output": output}


def handle_update_databases(progress=gr.Progress()):
    """Обробити оновлення баз даних"""
    def progress_callback(prog, msg):
        progress(prog, desc=msg)

    success, result = update_databases(progress_callback)
    return result


def handle_save_settings(db_dir, max_filesize, max_scansize, recursive, heuristic, official_db_only):
    """Зберегти налаштування"""
    settings = {
        "database_dir": db_dir if db_dir else str(Path(r"C:\clamav-1.5.1.win.x64\database")),
        "max_filesize": int(max_filesize) if max_filesize else None,
        "max_scansize": int(max_scansize) if max_scansize else None,
        "recursive": recursive,
        "heuristic_alerts": heuristic,
        "official_db_only": official_db_only
    }

    save_settings(settings)
    return "✅ Налаштування збережено!"


def load_settings_ui():
    """Завантажити налаштування для відображення в UI"""
    settings = load_settings()
    return (
        settings.get("database_dir", ""),
        settings.get("max_filesize", ""),
        settings.get("max_scansize", ""),
        settings.get("recursive", True),
        settings.get("heuristic_alerts", True),
        settings.get("official_db_only", False)
    )


def get_statistics():
    """Отримати статистику для відображення"""
    status_ok, status_msg = check_clamav_status()
    db_info = get_database_info()

    result = f"## Статус ClamAV\n\n"
    result += f"{'✅' if status_ok else '❌'} {status_msg}\n\n"
    result += f"---\n\n"
    result += f"## Бази даних\n\n"

    if db_info["exists"]:
        result += f"**Директорія:** {db_info['database_dir']}\n\n"
        result += f"**Кількість баз:** {db_info['database_count']}\n\n"
        result += f"**Загальний розмір:** {db_info['total_size_mb']} MB\n\n"

        if db_info["databases"]:
            result += f"### Список баз:\n\n"
            for db in db_info["databases"]:
                result += f"- **{db['name']}** - {db['size_mb']} MB (оновлено: {db['modified']})\n"
        else:
            result += "⚠️ Бази даних не знайдено\n"
    else:
        result += f"⚠️ Директорія баз даних не існує: {db_info['database_dir']}\n"

    return result

def create_speed_plot(speed_points: list, out_path: str) -> str:
    """Створює PNG графіка швидкості (files/sec). Повертає шлях до збереженого файлу."""
    if not speed_points:
        plt.figure(figsize=(6,3))
        plt.text(0.5, 0.5, 'Немає даних для графіка', ha='center', va='center')
        plt.savefig(out_path, dpi=150)
        plt.close()
        return out_path
    times = [p[0] for p in speed_points]
    speeds = [p[1] for p in speed_points]
    plt.figure(figsize=(6,3))
    plt.plot(times, speeds, linewidth=2)
    plt.xlabel('Час (s)')
    plt.ylabel('Файли/сек')
    plt.title('Швидкість сканування (файли/сек)')
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    return out_path

def heuristic_ai_analysis(parsed: dict) -> dict:
    """Генерирует AI-стильное резюме на основе результатов сканирования"""
    total = len(parsed.get("files", []))
    infected = sum(1 for f in parsed.get("files", []) if f.get("result") == "FOUND")
    if total == 0:
        summary = "Не знайдено файлів для аналізу."
    elif infected > 0:
        summary = f"Увага: знайдено {infected} загроз(и). Рекомендовано перевірити ці файли."
    else:
        summary = "Загроз не виявлено. Система безпечна."
    notes = []
    # прості евристики
    for f in parsed.get("files", []):
        pname = f.get("path", "").lower()
        if any(k in pname for k in ["password", "secret", "wallet", "credit", "key"]):
            notes.append({"path": f.get("path"), "note": "Підозріла назва файлу"})
        if pname.count('.') > 2:
            notes.append({"path": f.get("path"), "note": "Нестандартна назва (багато крапок)"})
    return {"summary_text": summary, "notes": notes, "total_files": total, "infected": infected}

def export_json(parsed: dict, analysis: dict) -> str:
    """Экспортирует результаты сканирования в JSON формат"""
    now = time.strftime('%Y%m%d_%H%M%S')
    fname = f"clamav_report_{now}.json"
    payload = {"parsed": parsed, "analysis": analysis}
    with open(fname, 'w', encoding='utf-8') as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    return fname

def export_txt(parsed: dict, analysis: dict) -> str:
    """Экспортирует результаты сканирования в текстовый формат"""
    now = time.strftime('%Y%m%d_%H%M%S')
    fname = f"clamav_report_{now}.txt"
    with open(fname, 'w', encoding='utf-8') as fh:
        fh.write(analysis.get('summary_text', '') + "\n\n")
        fh.write('--- Parsed results ---\n')
        for item in parsed.get('files', []):
            fh.write(f"{item.get('path')} : {item.get('result')} {item.get('extra', '')}\n")
    return fname

# Кастомний CSS для стилізації під Windows Defender
custom_css = """
/* Windows Defender стиль */
:root {
    --wd-blue: #0078D4;
    --wd-blue-dark: #005A9E;
    --wd-blue-light: #E3F2FD;
    --wd-green: #107C10;
    --wd-red: #D13438;
    --wd-orange: #FF8C00;
    --wd-gray-light: #F3F3F3;
    --wd-gray: #E1E1E1;
    --wd-gray-dark: #6B6B6B;
    --wd-text: #323130;
    --wd-text-light: #605E5C;
}

/* Основний контейнер - темний фон Windows Defender */
.gradio-container {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif !important;
    background: #1E1E1E !important;
    background-image: linear-gradient(135deg, #1E1E1E 0%, #2D2D2D 100%) !important;
    min-height: 100vh !important;
    color: #FFFFFF !important;
}

/* Основний контент */
.main {
    background: transparent !important;
}

/* Всі текстові елементи за замовчуванням */
body,
.gr-markdown,
.gr-textbox,
.gr-label {
    color: #E1E1E1 !important;
}

/* Заголовок */
h1 {
    color: #0078D4 !important;
    font-weight: 600 !important;
    margin-bottom: 8px !important;
}

h2, h3 {
    color: #FFFFFF !important;
    font-weight: 600 !important;
}

h4 {
    color: #E1E1E1 !important;
    font-weight: 500 !important;
}

/* Картки - темний Windows Defender стиль */
.card,
.gr-group.elem_classes-card,
.gr-group[class*="card"],
.gr-box.elem_classes-card,
div[class*="card"] {
    background: #2D2D2D !important;
    border-radius: 8px !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
    padding: 24px !important;
    margin: 12px 0 !important;
    border: 1px solid #404040 !important;
}

/* Групи як картки */
.gr-group {
    background: transparent !important;
}

.gr-group.elem_classes-card,
.gr-group[class*="card"] {
    background: #2D2D2D !important;
    border-radius: 8px !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
    padding: 24px !important;
    margin: 12px 0 !important;
    border: 1px solid #404040 !important;
}

/* Колонки з картками */
.gr-column {
    background: transparent !important;
}

/* Кнопки */
button.primary,
button[class*="primary"],
.gr-button.primary {
    background: var(--wd-blue) !important;
    color: white !important;
    border: none !important;
    border-radius: 4px !important;
    padding: 10px 24px !important;
    font-weight: 500 !important;
    transition: all 0.2s !important;
    box-shadow: 0 2px 4px rgba(0, 120, 212, 0.2) !important;
}

button.primary:hover,
button[class*="primary"]:hover,
.gr-button.primary:hover {
    background: var(--wd-blue-dark) !important;
    box-shadow: 0 4px 12px rgba(0, 120, 212, 0.3) !important;
    transform: translateY(-1px) !important;
}

/* Текстові поля та інпути - темний стиль */
.gr-textbox,
textarea,
input[type="text"],
.gr-textbox textarea,
.gr-textbox input {
    background: #1E1E1E !important;
    border: 1px solid #404040 !important;
    border-radius: 4px !important;
    padding: 10px 12px !important;
    color: #E1E1E1 !important;
    font-size: 14px !important;
}

.gr-textbox:focus-within,
textarea:focus,
input[type="text"]:focus {
    border-color: #0078D4 !important;
    box-shadow: 0 0 0 2px rgba(0, 120, 212, 0.2) !important;
    outline: none !important;
    background: #252525 !important;
}

/* Файловий інпут - темний стиль */
.gr-file,
.gr-file-upload,
.gr-file-upload-area {
    background: #1E1E1E !important;
    border: 2px dashed #404040 !important;
    border-radius: 8px !important;
    padding: 20px !important;
    color: #E1E1E1 !important;
}

.gr-file:hover,
.gr-file-upload:hover,
.gr-file-upload-area:hover {
    border-color: #0078D4 !important;
    background: rgba(0, 120, 212, 0.1) !important;
}

/* Статус індикатори */
.status-safe {
    color: #4CAF50 !important;
    font-weight: 600 !important;
}

.status-warning {
    color: #FF9800 !important;
    font-weight: 600 !important;
}

.status-danger {
    color: #F44336 !important;
    font-weight: 600 !important;
}

/* Вкладки - темний стиль */
.gr-tabs {
    background: #252525 !important;
    border-radius: 8px 8px 0 0 !important;
    padding: 0 !important;
}

.gr-tabs button {
    color: #B0B0B0 !important;
    font-weight: 500 !important;
    padding: 12px 20px !important;
    border-bottom: 3px solid transparent !important;
    transition: all 0.2s !important;
    background: transparent !important;
}

.gr-tabs button.selected {
    color: #0078D4 !important;
    border-bottom: 3px solid #0078D4 !important;
    background: transparent !important;
}

.gr-tabs button:hover {
    background: rgba(0, 120, 212, 0.1) !important;
    color: #FFFFFF !important;
}

/* Чекбокси */
input[type="checkbox"] {
    accent-color: var(--wd-blue) !important;
    width: 18px !important;
    height: 18px !important;
    cursor: pointer !important;
}

/* Прогрес бар */
.progress-bar {
    background: var(--wd-blue-light) !important;
    border-radius: 4px !important;
    height: 8px !important;
}

.progress-bar-fill {
    background: var(--wd-blue) !important;
    border-radius: 4px !important;
}

/* Інформаційні блоки - темний стиль */
.info-box {
    background: rgba(0, 120, 212, 0.15) !important;
    border-left: 4px solid #0078D4 !important;
    padding: 16px 20px !important;
    border-radius: 4px !important;
    margin: 16px 0 !important;
    color: #E1E1E1 !important;
}

/* Графіки - темний стиль */
.plot-container,
.gr-group.elem_classes-plot-container {
    background: #2D2D2D !important;
    border-radius: 8px !important;
    padding: 20px !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
    border: 1px solid #404040 !important;
}

/* Accordion - темний стиль */
.gr-accordion {
    background: #1E1E1E !important;
    border: 1px solid #404040 !important;
    border-radius: 4px !important;
    margin: 12px 0 !important;
}

.gr-accordion-header {
    background: #252525 !important;
    padding: 12px 16px !important;
    border-radius: 4px 4px 0 0 !important;
    color: #E1E1E1 !important;
}

.gr-accordion-header:hover {
    background: rgba(0, 120, 212, 0.2) !important;
}

.gr-accordion-content {
    background: #1E1E1E !important;
    color: #E1E1E1 !important;
}

/* Markdown блоки */
.gr-markdown {
    background: transparent !important;
}

/* Ряди та колонки */
.gr-row {
    margin: 8px 0 !important;
}

.gr-column {
    padding: 8px !important;
}

/* Заголовки секцій */
h3 {
    margin-top: 0 !important;
    margin-bottom: 16px !important;
    color: var(--wd-text) !important;
}

/* Покращення видимості елементів */
.gr-component {
    background: transparent !important;
}

/* JSON компонент - темний стиль */
.gr-json {
    background: #1E1E1E !important;
    border: 1px solid #404040 !important;
    border-radius: 4px !important;
    padding: 16px !important;
    color: #E1E1E1 !important;
}

/* Image компонент - темний стиль */
.gr-image {
    background: #2D2D2D !important;
    border-radius: 8px !important;
    padding: 8px !important;
}

/* Прибрати темний фон з компонентів */
.gr-box:not(.elem_classes-card):not(.elem_classes-plot-container) {
    background: transparent !important;
}

/* Покращення контрасту тексту - темний стиль */
label,
.gr-label {
    color: #E1E1E1 !important;
    font-weight: 500 !important;
    margin-bottom: 8px !important;
    font-size: 14px !important;
}

/* Покращення відображення Number компонентів - темний стиль */
.gr-number input {
    background: #1E1E1E !important;
    border: 1px solid #404040 !important;
    border-radius: 4px !important;
    padding: 10px 12px !important;
    color: #E1E1E1 !important;
}

.gr-number input:focus {
    border-color: #0078D4 !important;
    box-shadow: 0 0 0 2px rgba(0, 120, 212, 0.2) !important;
    outline: none !important;
    background: #252525 !important;
}

/* Покращення відображення Markdown - темний стиль */
.gr-markdown {
    color: #E1E1E1 !important;
}

.gr-markdown h3 {
    margin-top: 0 !important;
    margin-bottom: 16px !important;
    padding-bottom: 8px !important;
    border-bottom: 2px solid #404040 !important;
    color: #FFFFFF !important;
}

.gr-markdown p,
.gr-markdown li {
    color: #E1E1E1 !important;
}

/* Покращення відображення вкладок - темний стиль */
.gr-tabs {
    background: #252525 !important;
    border-radius: 8px 8px 0 0 !important;
}

.gr-tabs-content {
    background: #1E1E1E !important;
    border-radius: 0 0 8px 8px !important;
    padding: 20px !important;
    min-height: 400px !important;
}

/* Покращення відображення кнопок */
.gr-button {
    border-radius: 4px !important;
    font-weight: 500 !important;
    transition: all 0.2s ease !important;
}

.gr-button.secondary {
    background: #2D2D2D !important;
    color: #E1E1E1 !important;
    border: 1px solid #404040 !important;
}

.gr-button.secondary:hover {
    background: #404040 !important;
    border-color: #0078D4 !important;
    color: #0078D4 !important;
}

/* Покращення відображення Accordion - темний стиль */
.gr-accordion-content {
    background: #1E1E1E !important;
    padding: 16px !important;
    color: #E1E1E1 !important;
}

/* Покращення відображення File компонента - темний стиль */
.gr-file-upload-area {
    background: #1E1E1E !important;
    border: 2px dashed #404040 !important;
    border-radius: 8px !important;
    padding: 40px 20px !important;
    text-align: center !important;
    transition: all 0.2s ease !important;
    color: #E1E1E1 !important;
}

.gr-file-upload-area:hover {
    border-color: #0078D4 !important;
    background: rgba(0, 120, 212, 0.1) !important;
}

/* Покращення відображення Image компонента - темний стиль */
.gr-image img {
    border-radius: 8px !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4) !important;
    background: #2D2D2D !important;
}

/* Загальний стиль для всіх компонентів у картках */
.card .gr-component,
.card .gr-textbox,
.card .gr-button,
.card .gr-checkbox,
.card .gr-accordion {
    margin-bottom: 12px !important;
}

.card .gr-button:last-child {
    margin-bottom: 0 !important;
}

/* Покращення відображення State компонентів */
.gr-state {
    display: none !important;
}

/* Додаткові стилі для темної теми */
* {
    box-sizing: border-box !important;
}

/* Покращення відображення всіх текстових елементів */
p, span, div, li {
    color: #E1E1E1 !important;
}

/* Покращення відображення strong та em */
strong, b {
    color: #FFFFFF !important;
    font-weight: 600 !important;
}

/* Покращення відображення посилань */
a {
    color: #0078D4 !important;
}

a:hover {
    color: #40A9FF !important;
}

/* Покращення відображення таблиць */
table {
    background: #2D2D2D !important;
    color: #E1E1E1 !important;
}

th {
    background: #252525 !important;
    color: #FFFFFF !important;
}

td {
    border-color: #404040 !important;
}

/* Покращення відображення списків */
ul, ol {
    color: #E1E1E1 !important;
}

/* Покращення відображення кодових блоків */
code, pre {
    background: #1E1E1E !important;
    color: #E1E1E1 !important;
    border: 1px solid #404040 !important;
}

/* Покращення відображення горизонтальних ліній */
hr {
    border-color: #404040 !important;
}

/* Покращення відображення блоків цитат */
blockquote {
    border-left-color: #0078D4 !important;
    background: rgba(0, 120, 212, 0.1) !important;
    color: #E1E1E1 !important;
}
"""

# Створення інтерфейсу
with gr.Blocks(
    title="ClamAV Security Center",
    theme=None
) as app:
    # Вставляємо CSS через HTML для гарантованого застосування
    gr.HTML(f"<style>{custom_css}</style>")
    
    # Заголовок з іконкою
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown(
                """
                <div style="display: flex; align-items: center; gap: 20px; padding: 24px 0; flex-wrap: nowrap;">
                    <div style="font-size: 56px; line-height: 1; display: flex; align-items: center; justify-content: center; width: 64px; height: 64px; flex-shrink: 0;">🛡️</div>
                    <div style="flex: 1; min-width: 0;">
                        <h1 style="margin: 0; color: #0078D4; font-size: 36px; line-height: 1.2; font-weight: 600;">ClamAV Security Center</h1>
                        <p style="margin: 6px 0 0 0; color: #B0B0B0; font-size: 15px; line-height: 1.4;">Захист від вірусів та шкідливого ПЗ</p>
                    </div>
                </div>
                """,
                elem_classes="header-section"
            )
    
    # Статус панель
    with gr.Row():
        with gr.Column():
            status_panel = gr.Markdown(
                """
                <div class="info-box" style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <strong>Статус захисту:</strong> 
                        <span class="status-safe">Активний</span>
                    </div>
                    <div style="font-size: 12px; color: #B0B0B0;">
                        Останнє оновлення: Завантажується...
                    </div>
                </div>
                """,
                elem_classes="status-panel"
            )

    # Визначення компонентів та стану, які використовуються в кількох місцях
    scan_state = gr.State()
    analysis_state = gr.State()
    
    # Змінні для збереження посилань на компоненти з вкладки "Сканування"
    # Визначаємо їх тут, щоб вони були доступні в інших вкладках
    dir_scan_btn_ref = None
    dir_input_ref = None
    dir_recursive_ref = None
    dir_heuristic_ref = None
    dir_official_ref = None
    dir_output_ref = None
    
    # Створення вкладок
    with gr.Tabs() as tabs:

        # Вкладка 1: Сканування
        with gr.Tab("🔍 Сканування", elem_id="scan-tab"):
            gr.Markdown(
                """
                <div class="info-box">
                    <strong>Швидке сканування</strong> - виберіть файл або директорію для перевірки на наявність загроз
                </div>
                """,
                elem_classes="info-section"
            )
            
            with gr.Row():
                # Ліва колонка - Сканування файлу
                with gr.Column(scale=1):
                    with gr.Group(elem_classes="card"):
                        gr.Markdown("### 📄 Сканування файлу")
                        
                        file_input = gr.File(
                            label="Виберіть файл",
                            file_types=None
                        )
                        
                        with gr.Accordion("Параметри сканування", open=False):
                            file_recursive = gr.Checkbox(
                                label="Рекурсивно (для архівів)",
                                value=True
                            )
                            file_heuristic = gr.Checkbox(
                                label="Евристичне сканування",
                                value=True
                            )
                            file_official = gr.Checkbox(
                                label="Тільки офіційні бази",
                                value=False
                            )
                        
                        file_scan_btn = gr.Button(
                            "🔍 Сканувати файл",
                            variant="primary",
                            size="lg"
                        )
                        
                        file_output = gr.Textbox(
                            label="Результат",
                            lines=12,
                            max_lines=20,
                            interactive=False,
                            show_copy_button=True
                        )

                # Права колонка - Сканування директорії
                with gr.Column(scale=1):
                    with gr.Group(elem_classes="card"):
                        gr.Markdown("### 📁 Сканування директорії")
                        
                        dir_input = gr.Textbox(
                            label="Шлях до директорії",
                            placeholder="C:\\Users\\Username\\Documents",
                            value=""
                        )
                        
                        with gr.Accordion("Параметри сканування", open=False):
                            dir_recursive = gr.Checkbox(
                                label="Рекурсивно (всі підпапки)",
                                value=True
                            )
                            dir_heuristic = gr.Checkbox(
                                label="Евристичне сканування",
                                value=True
                            )
                            dir_official = gr.Checkbox(
                                label="Тільки офіційні бази",
                                value=False
                            )
                        
                        dir_scan_btn = gr.Button(
                            "🔍 Сканувати директорію",
                            variant="primary",
                            size="lg"
                        )
                        
                        dir_output = gr.Textbox(
                            label="Результат",
                            lines=12,
                            max_lines=20,
                            interactive=False,
                            show_copy_button=True
                        )

            # Обробники подій для сканування
            file_scan_btn.click(
                fn=handle_file_scan,
                inputs=[file_input, file_recursive, file_heuristic, file_official],
                outputs=file_output
            )

            # Обробник для сканування директорії буде налаштовано після визначення компонентів у вкладці "Результати"
            # Зберігаємо посилання на компоненти для подальшого використання
            dir_scan_btn_ref = dir_scan_btn
            dir_input_ref = dir_input
            dir_recursive_ref = dir_recursive
            dir_heuristic_ref = dir_heuristic
            dir_official_ref = dir_official
            dir_output_ref = dir_output
        
        # Вкладка 2: Результати та аналіз
        with gr.Tab("📊 Результати", elem_id="results-tab"):
            gr.Markdown("### Детальний аналіз результатів сканування")
            
            with gr.Row():
                with gr.Column(scale=2):
                    with gr.Group(elem_classes="card"):
                        scan_result_output = gr.Textbox(
                            label="📋 Результати сканування",
                            lines=15,
                            max_lines=30,
                            interactive=False,
                            show_copy_button=True
                        )
                
                with gr.Column(scale=1):
                    with gr.Group(elem_classes="card"):
                        ai_summary_output = gr.Textbox(
                            label="🤖 AI Резюме",
                            lines=8,
                            interactive=False
                        )
                        
                        with gr.Row():
                            export_json_btn = gr.Button("💾 Експорт JSON", variant="secondary", size="sm")
                            export_txt_btn = gr.Button("📄 Експорт TXT", variant="secondary", size="sm")
                        
                        export_status_output = gr.Textbox(
                            label="Статус експорту",
                            lines=2,
                            interactive=False,
                            visible=False
                        )
            
            with gr.Row():
                with gr.Column(scale=1):
                    with gr.Group(elem_classes="plot-container"):
                        speed_plot_output = gr.Image(
                            label="📈 Графік швидкості сканування",
                            type="filepath",
                            interactive=False
                        )
                
                with gr.Column(scale=1):
                    with gr.Group(elem_classes="card"):
                        ai_details_output = gr.JSON(
                            label="🔍 Деталі AI аналізу"
                        )
            
            # Обробник для сканування директорії з оновленням всіх компонентів результатів
            # Тепер компоненти визначені, можемо налаштувати обробник
            # Використовуємо збережені посилання на компоненти з вкладки "Сканування"
            dir_scan_btn_ref.click(
                fn=handle_directory_scan,
                inputs=[dir_input_ref, dir_recursive_ref, dir_heuristic_ref, dir_official_ref],
                outputs=[dir_output_ref, scan_result_output, speed_plot_output, ai_summary_output, ai_details_output, scan_state, analysis_state]
            )
            
            # Обробники кнопок експорту
            export_json_btn.click(
                fn=handle_export_json,
                inputs=[scan_state, analysis_state],
                outputs=export_status_output
            )

            export_txt_btn.click(
                fn=handle_export_txt,
                inputs=[scan_state, analysis_state],
                outputs=export_status_output
            )

        # Вкладка 3: Налаштування
        with gr.Tab("⚙️ Налаштування", elem_id="settings-tab"):
            gr.Markdown("### Конфігурація системи захисту")
            
            gr.Markdown(
                """
                <div class="info-box">
                    Налаштуйте параметри сканування та роботи ClamAV відповідно до ваших потреб
                </div>
                """,
                elem_classes="info-section"
            )
            
            with gr.Row():
                with gr.Column(scale=1):
                    with gr.Group(elem_classes="card"):
                        gr.Markdown("#### 📂 Шляхи та директорії")
                        
                        db_dir_input = gr.Textbox(
                            label="Директорія баз даних",
                            placeholder="C:\\clamav-1.5.1.win.x64\\database",
                            value=""
                        )
                
                with gr.Column(scale=1):
                    with gr.Group(elem_classes="card"):
                        gr.Markdown("#### 📏 Обмеження розміру")
                        
                        max_filesize_input = gr.Number(
                            label="Максимальний розмір файлу (MB)",
                            value=None,
                            precision=0
                        )

                        max_scansize_input = gr.Number(
                            label="Максимальний розмір сканування (MB)",
                            value=None,
                            precision=0
                        )
            
            with gr.Row():
                with gr.Column(scale=1):
                    with gr.Group(elem_classes="card"):
                        gr.Markdown("#### 🔧 Параметри сканування")
                        
                        settings_recursive = gr.Checkbox(
                            label="Рекурсивне сканування за замовчуванням",
                            value=True
                        )

                        settings_heuristic = gr.Checkbox(
                            label="Евристичне сканування за замовчуванням",
                            value=True
                        )

                        settings_official = gr.Checkbox(
                            label="Використовувати тільки офіційні бази",
                            value=False
                        )
                
                with gr.Column(scale=1):
                    with gr.Group(elem_classes="card"):
                        gr.Markdown("#### 💾 Управління налаштуваннями")
                        
                        with gr.Row():
                            save_btn = gr.Button("💾 Зберегти", variant="primary")
                            load_btn = gr.Button("📂 Завантажити", variant="secondary")
                        
                        settings_output = gr.Textbox(
                            label="Статус операції",
                            interactive=False,
                            lines=2
                        )

            save_btn.click(
                fn=handle_save_settings,
                inputs=[
                    db_dir_input, max_filesize_input, max_scansize_input,
                    settings_recursive, settings_heuristic, settings_official
                ],
                outputs=settings_output
            )

            load_btn.click(
                fn=load_settings_ui,
                inputs=None,
                outputs=[
                    db_dir_input, max_filesize_input, max_scansize_input,
                    settings_recursive, settings_heuristic, settings_official
                ]
            )

        # Вкладка 4: Статистика
        with gr.Tab("📊 Статистика", elem_id="stats-tab"):
            gr.Markdown("### Інформація про систему захисту")
            
            with gr.Row():
                with gr.Column(scale=1):
                    refresh_stats_btn = gr.Button(
                        "🔄 Оновити статистику",
                        variant="primary",
                        size="lg"
                    )
            
            with gr.Group(elem_classes="card"):
                stats_output = gr.Markdown()

            refresh_stats_btn.click(
                fn=get_statistics,
                inputs=None,
                outputs=stats_output
            )

            # Завантажити статистику при відкритті
            app.load(
                fn=get_statistics,
                inputs=None,
                outputs=stats_output
            )

        # Вкладка 5: Оновлення баз
        with gr.Tab("🔄 Оновлення баз", elem_id="update-tab"):
            gr.Markdown("### Оновлення баз даних вірусів")
            
            gr.Markdown(
                """
                <div class="info-box">
                    <strong>Важливо:</strong> Регулярне оновлення баз даних забезпечує захист від нових загроз.
                    Процес оновлення може зайняти кілька хвилин залежно від швидкості інтернет-з'єднання.
                </div>
                """,
                elem_classes="info-section"
            )
            
            with gr.Row():
                with gr.Column(scale=1):
                    with gr.Group(elem_classes="card"):
                        update_btn = gr.Button(
                            "🔄 Оновити бази даних",
                            variant="primary",
                            size="lg"
                        )
                        
                        update_output = gr.Textbox(
                            label="Результат оновлення",
                            lines=20,
                            max_lines=30,
                            interactive=False,
                            show_copy_button=True
                        )

            update_btn.click(
                fn=handle_update_databases,
                inputs=None,
                outputs=update_output
            )

        # Вкладка 6: Допомога
        with gr.Tab("❓ Допомога", elem_id="help-tab"):
            gr.Markdown(
                """
                ## Довідка по використанню ClamAV Web Interface

                ### Сканування файлів
                1. Перейдіть на вкладку **Сканування**
                2. Виберіть файл або введіть шлях до директорії
                3. Налаштуйте опції сканування (рекурсивно, евристика)
                4. Натисніть кнопку **Сканувати**
                5. Перегляньте результати в полі виводу

                ### Налаштування
                - **Директорія баз даних**: Шлях до папки з базами даних ClamAV
                - **Максимальний розмір файлу**: Файли більші за цей розмір будуть пропущені
                - **Максимальний розмір сканування**: Максимальна кількість даних для сканування в контейнерах
                - **Рекурсивне сканування**: Сканувати всі підпапки та архіви
                - **Евристичне сканування**: Використовувати евристичні методи виявлення
                - **Тільки офіційні бази**: Використовувати тільки офіційні підписи ClamAV

                ### Оновлення баз
                - Регулярно оновлюйте бази даних для захисту від нових загроз
                - Оновлення може зайняти кілька хвилин
                - Переконайтеся, що є активне інтернет-з'єднання

                ### Статистика
                - Переглядайте інформацію про версію ClamAV
                - Перевіряйте статус баз даних
                - Оновлюйте статистику для актуальної інформації

                ---

                ## FAQ

                **Q: Чому сканування займає багато часу?**
                A: Сканування великих директорій або файлів може зайняти час. Використовуйте опції обмеження розміру для прискорення.

                **Q: Як інтерпретувати результати сканування?**
                A: "FOUND" означає виявлення загрози, "OK" - файл чистий. Перевіряйте детальну інформацію в результатах.

                **Q: Що робити, якщо знайдено загрозу?**
                A: Ізолюйте файл, перевірте його детальніше, і при необхідності видаліть або відновіть з резервної копії.

                **Q: Як часто оновлювати бази?**
                A: Рекомендується оновлювати бази щодня або налаштувати автоматичне оновлення через freshclam.

                ---

                ## Корисні посилання

                - [Офіційна документація ClamAV](https://docs.clamav.net/)
                - [ClamAV GitHub](https://github.com/Cisco-Talos/clamav)
                - [ClamAV FAQ](https://docs.clamav.net/faq/faq.html)

                ---

                ## Версія

                ClamAV Web Interface v1.0
                """
            )


if __name__ == "__main__":
    # Перевірка статусу ClamAV при запуску
    status_ok, status_msg = check_clamav_status()
    if not status_ok:
        print(f"Попередження: {status_msg}")

    # Запуск додатку
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        show_error=True
    )

