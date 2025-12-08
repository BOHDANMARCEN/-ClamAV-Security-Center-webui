"""
Гравіо веб-інтерфейс для ClamAV з повноцінним меню та покращеним експортом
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
    """Обробник експорту в JSON з поверненням файлу для завантаження"""
    try:
        filename = export_json(parsed, analysis)
        return filename, f"✅ JSON створено: {filename}"
    except Exception as e:
        return None, f"❌ Помилка експорту JSON: {str(e)}"


def handle_export_txt(parsed, analysis):
    """Обробник експорту в TXT з поверненням файлу для завантаження"""
    try:
        filename = export_txt(parsed, analysis)
        return filename, f"✅ TXT створено: {filename}"
    except Exception as e:
        return None, f"❌ Помилка експорту TXT: {str(e)}"


def handle_export_html(parsed, analysis):
    """Обробник експорту в HTML з поверненням файлу для завантаження"""
    try:
        filename = export_html(parsed, analysis)
        return filename, f"✅ HTML створено: {filename}"
    except Exception as e:
        return None, f"❌ Помилка експорту HTML: {str(e)}"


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
        summary = f"⚠️ Увага: знайдено {infected} загроз(и). Рекомендовано перевірити ці файли."
    else:
        summary = "✅ Загроз не виявлено. Система безпечна."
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
    payload = {"parsed": parsed, "analysis": analysis, "timestamp": now}
    with open(fname, 'w', encoding='utf-8') as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    return fname

def export_txt(parsed: dict, analysis: dict) -> str:
    """Экспортирует результаты сканирования в текстовый формат"""
    now = time.strftime('%Y%m%d_%H%M%S')
    fname = f"clamav_report_{now}.txt"
    with open(fname, 'w', encoding='utf-8') as fh:
        fh.write("=" * 60 + "\n")
        fh.write("ЗВІТ СКАНУВАННЯ CLAMAV\n")
        fh.write("=" * 60 + "\n\n")
        fh.write(f"Дата та час: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        fh.write("РЕЗЮМЕ:\n")
        fh.write("-" * 60 + "\n")
        fh.write(analysis.get('summary_text', '') + "\n\n")
        fh.write(f"Всього файлів: {analysis.get('total_files', 0)}\n")
        fh.write(f"Інфіковано: {analysis.get('infected', 0)}\n\n")
        
        if analysis.get('notes'):
            fh.write("ПРИМІТКИ:\n")
            fh.write("-" * 60 + "\n")
            for note in analysis.get('notes', []):
                fh.write(f"• {note.get('path')}: {note.get('note')}\n")
            fh.write("\n")
        
        fh.write("ДЕТАЛІ СКАНУВАННЯ:\n")
        fh.write("-" * 60 + "\n")
        for item in parsed.get('files', []):
            status = "❌ ЗАГРОЗА" if item.get('result') == 'FOUND' else "✓ Чисто"
            fh.write(f"{status}: {item.get('path')}\n")
            if item.get('extra'):
                fh.write(f"  Деталі: {item.get('extra')}\n")
        fh.write("\n" + "=" * 60 + "\n")
    return fname


def export_html(parsed: dict, analysis: dict) -> str:
    """Экспортирует результаты в красивый HTML формат"""
    now = time.strftime('%Y%m%d_%H%M%S')
    fname = f"clamav_report_{now}.html"
    
    infected = analysis.get('infected', 0)
    total = analysis.get('total_files', 0)
    
    html_content = f"""<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Звіт сканування ClamAV</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }}
        .container {{
            background: white;
            border-radius: 10px;
            padding: 30px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #667eea;
            padding-bottom: 10px;
        }}
        .summary {{
            background: {'#ffebee' if infected > 0 else '#e8f5e9'};
            border-left: 5px solid {'#f44336' if infected > 0 else '#4caf50'};
            padding: 20px;
            margin: 20px 0;
            border-radius: 5px;
        }}
        .summary h2 {{
            margin-top: 0;
            color: {'#c62828' if infected > 0 else '#2e7d32'};
        }}
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }}
        .stat-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }}
        .stat-number {{
            font-size: 36px;
            font-weight: bold;
            margin: 10px 0;
        }}
        .stat-label {{
            font-size: 14px;
            opacity: 0.9;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }}
        th {{
            background: #667eea;
            color: white;
            padding: 12px;
            text-align: left;
        }}
        td {{
            padding: 10px;
            border-bottom: 1px solid #ddd;
        }}
        tr:hover {{
            background: #f5f5f5;
        }}
        .threat {{
            background: #ffebee;
        }}
        .clean {{
            background: #e8f5e9;
        }}
        .badge {{
            display: inline-block;
            padding: 5px 10px;
            border-radius: 3px;
            font-size: 12px;
            font-weight: bold;
        }}
        .badge-danger {{
            background: #f44336;
            color: white;
        }}
        .badge-success {{
            background: #4caf50;
            color: white;
        }}
        .notes {{
            background: #fff3cd;
            border-left: 5px solid #ffc107;
            padding: 15px;
            margin: 20px 0;
            border-radius: 5px;
        }}
        .timestamp {{
            color: #666;
            font-size: 14px;
            margin-top: 20px;
            text-align: center;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🛡️ Звіт сканування ClamAV</h1>
        
        <div class="summary">
            <h2>Резюме</h2>
            <p>{analysis.get('summary_text', '')}</p>
        </div>
        
        <div class="stats">
            <div class="stat-card">
                <div class="stat-label">Всього файлів</div>
                <div class="stat-number">{total}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Інфіковано</div>
                <div class="stat-number">{infected}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Чистих файлів</div>
                <div class="stat-number">{total - infected}</div>
            </div>
        </div>
"""
    
    if analysis.get('notes'):
        html_content += """
        <div class="notes">
            <h3>⚠️ Примітки</h3>
            <ul>
"""
        for note in analysis.get('notes', []):
            html_content += f"                <li><strong>{note.get('path')}</strong>: {note.get('note')}</li>\n"
        html_content += """
            </ul>
        </div>
"""
    
    html_content += """
        <h2>Деталі сканування</h2>
        <table>
            <thead>
                <tr>
                    <th>Статус</th>
                    <th>Файл</th>
                    <th>Деталі</th>
                </tr>
            </thead>
            <tbody>
"""
    
    for item in parsed.get('files', []):
        is_threat = item.get('result') == 'FOUND'
        row_class = 'threat' if is_threat else 'clean'
        badge_class = 'badge-danger' if is_threat else 'badge-success'
        badge_text = '❌ ЗАГРОЗА' if is_threat else '✓ Чисто'
        
        html_content += f"""
                <tr class="{row_class}">
                    <td><span class="badge {badge_class}">{badge_text}</span></td>
                    <td>{item.get('path', '')}</td>
                    <td>{item.get('extra', '-')}</td>
                </tr>
"""
    
    html_content += f"""
            </tbody>
        </table>
        
        <div class="timestamp">
            Згенеровано: {time.strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>
</body>
</html>
"""
    
    with open(fname, 'w', encoding='utf-8') as fh:
        fh.write(html_content)
    return fname


# Створення інтерфейсу
with gr.Blocks(title="ClamAV Web Interface", theme=gr.themes.Soft()) as app:
    gr.Markdown(
        """
        # 🛡️ ClamAV Web Interface
        ### Веб-інтерфейс для антивірусного сканера ClamAV

        ---
        """
    )

    # Визначення компонентів та стану, які використовуються в кількох місцях
    with gr.Tab("📊 Результати"):
        gr.Markdown("### Результати сканування та аналіз")

        # Елементи для відображення результатів
        scan_result_output = gr.Textbox(
            label="Результати сканування",
            lines=15,
            max_lines=30,
            interactive=False
        )

        speed_plot_output = gr.Image(
            label="Графік швидкості сканування",
            type="filepath",
            interactive=False
        )

        ai_summary_output = gr.Textbox(
            label="AI Резюме",
            lines=5,
            interactive=False
        )

        ai_details_output = gr.JSON(
            label="Деталі AI аналізу"
        )

        # Стан для зберігання даних
        scan_state = gr.State()
        analysis_state = gr.State()

        gr.Markdown("### 📥 Експорт звітів")
        
        with gr.Row():
            with gr.Column():
                export_json_btn = gr.Button("📄 Експорт в JSON", variant="secondary")
                json_download = gr.File(label="Завантажити JSON", interactive=False, visible=True)
                json_status = gr.Textbox(label="Статус JSON", interactive=False, lines=1)
            
            with gr.Column():
                export_txt_btn = gr.Button("📝 Експорт в TXT", variant="secondary")
                txt_download = gr.File(label="Завантажити TXT", interactive=False, visible=True)
                txt_status = gr.Textbox(label="Статус TXT", interactive=False, lines=1)
            
            with gr.Column():
                export_html_btn = gr.Button("🌐 Експорт в HTML", variant="secondary")
                html_download = gr.File(label="Завантажити HTML", interactive=False, visible=True)
                html_status = gr.Textbox(label="Статус HTML", interactive=False, lines=1)

        # Обробники кнопок експорту
        export_json_btn.click(
            fn=handle_export_json,
            inputs=[scan_state, analysis_state],
            outputs=[json_download, json_status]
        )

        export_txt_btn.click(
            fn=handle_export_txt,
            inputs=[scan_state, analysis_state],
            outputs=[txt_download, txt_status]
        )
        
        export_html_btn.click(
            fn=handle_export_html,
            inputs=[scan_state, analysis_state],
            outputs=[html_download, html_status]
        )

    # Створення вкладок
    with gr.Tabs() as tabs:
        # Вкладка 1: Сканування
        with gr.Tab("🔍 Сканування"):
            gr.Markdown("### Сканування файлів та директорій на наявність загроз")

            with gr.Row():
                with gr.Column():
                    gr.Markdown("#### Сканування файлу")
                    file_input = gr.File(
                        label="Виберіть файл для сканування",
                        file_types=None
                    )

                    with gr.Row():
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

                    file_scan_btn = gr.Button("Сканувати файл", variant="primary")
                    file_output = gr.Textbox(
                        label="Результат сканування",
                        lines=15,
                        max_lines=30,
                        interactive=False
                    )

                with gr.Column():
                    gr.Markdown("#### Сканування директорії")
                    dir_input = gr.Textbox(
                        label="Шлях до директорії",
                        placeholder="C:\\Users\\Username\\Documents",
                        value=""
                    )

                    with gr.Row():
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

                    dir_scan_btn = gr.Button("Сканувати директорію", variant="primary")
                    dir_output = gr.Textbox(
                        label="Результат сканування",
                        lines=15,
                        max_lines=30,
                        interactive=False
                    )

            # Обробники подій для сканування
            file_scan_btn.click(
                fn=handle_file_scan,
                inputs=[file_input, file_recursive, file_heuristic, file_official],
                outputs=file_output
            )

            dir_scan_btn.click(
                fn=handle_directory_scan,
                inputs=[dir_input, dir_recursive, dir_heuristic, dir_official],
                outputs=[dir_output, scan_result_output, speed_plot_output, ai_summary_output, ai_details_output, scan_state, analysis_state]
            )

        # Вкладка 2: Налаштування
        with gr.Tab("⚙️ Налаштування"):
            gr.Markdown("### Налаштування ClamAV")

            with gr.Row():
                with gr.Column():
                    db_dir_input = gr.Textbox(
                        label="Директорія баз даних",
                        placeholder="C:\\clamav-1.5.1.win.x64\\database",
                        value=""
                    )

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

                    save_btn = gr.Button("Зберегти налаштування", variant="primary")
                    load_btn = gr.Button("Завантажити налаштування", variant="secondary")
                    settings_output = gr.Textbox(
                        label="Статус",
                        interactive=False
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

        # Вкладка 3: Статистика
        with gr.Tab("📊 Статистика"):
            gr.Markdown("### Інформація про ClamAV та бази даних")

            stats_output = gr.Markdown()
            refresh_stats_btn = gr.Button("Оновити статистику", variant="primary")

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

        # Вкладка 4: Оновлення баз
        with gr.Tab("🔄 Оновлення баз"):
            gr.Markdown("### Оновлення баз даних ClamAV")
            gr.Markdown(
                """
                Натисніть кнопку нижче для оновлення баз даних вірусів.

                Це може зайняти деякий час залежно від швидкості інтернет-з'єднання.
                """
            )

            update_btn = gr.Button("Оновити бази даних", variant="primary", size="lg")
            update_output = gr.Textbox(
                label="Результат оновлення",
                lines=20,
                max_lines=30,
                interactive=False
            )

            update_btn.click(
                fn=handle_update_databases,
                inputs=None,
                outputs=update_output
            )

        # Вкладка 5: Допомога
        with gr.Tab("❓ Допомога"):
            gr.Markdown(
                """
                ## Довідка по використанню ClamAV Web Interface

                ### Сканування файлів та директорій
                1. Перейдіть на вкладку **Сканування**.
                2. Для сканування одного файлу, виберіть його та натисніть "Сканувати файл".
                3. Для сканування директорії, введіть шлях та натисніть "Сканувати директорію".
                4. Налаштуйте опції: рекурсивне сканування, евристичний аналіз та використання тільки офіційних баз.
                5. Результат сканування директорії з'явиться в полі виводу на вкладці "Сканування", а детальний аналіз - на вкладці "Результати".

                ### Експорт звітів
                1. Після сканування директорії перейдіть на вкладку **Результати**.
                2. У секції **Експорт звітів** натисніть на одну з кнопок: "Експорт в JSON", "Експорт в TXT", або "Експорт в HTML".
                3. Згенерований файл звіту буде доступний для завантаження у відповідному полі.

                ### Налаштування
                На вкладці **Налаштування** ви можете змінити параметри сканування за замовчуванням та вказати шлях до баз даних ClamAV.

                ### Статистика та Оновлення
                - Вкладка **Статистика** показує інформацію про версію ClamAV та стан баз даних.
                - Вкладка **Оновлення баз** дозволяє запустити процес оновлення вірусних сигнатур.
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
        share=False,
        show_error=True
    )