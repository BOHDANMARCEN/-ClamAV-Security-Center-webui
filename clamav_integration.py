"""
Модуль для інтеграції з ClamAV
"""
import subprocess
import os
import json
import sys
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Callable
import time

# Шляхи до виконуваних файлів ClamAV
CLAMAV_DIR = Path(os.environ.get("CLAMAV_DIR", r"C:\clamav-1.5.1.win.x64"))
CLAMSCAN_EXE = CLAMAV_DIR / "clamscan.exe"
FRESHCLAM_EXE = CLAMAV_DIR / "freshclam.exe"
DATABASE_DIR = CLAMAV_DIR / "database"
CONFIG_FILE = CLAMAV_DIR / "clamd.conf"

# Файл для збереження налаштувань
SETTINGS_FILE = Path("clamav_settings.json")


def load_settings() -> Dict:
    """Завантажити налаштування з файлу"""
    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {
        "database_dir": str(DATABASE_DIR),
        "max_filesize": None,
        "max_scansize": None,
        "recursive": True,
        "heuristic_alerts": True,
        "official_db_only": False
    }


def save_settings(settings: Dict):
    """Зберегти налаштування у файл"""
    with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)


def check_clamav_status() -> Tuple[bool, str]:
    """Перевірити чи доступний ClamAV"""
    if not CLAMSCAN_EXE.exists():
        return False, f"Помилка: {CLAMSCAN_EXE} не знайдено"
    
    try:
        result = subprocess.run(
            [str(CLAMSCAN_EXE), "--version"],
            capture_output=True,
            text=True,
            timeout=10,
            encoding='utf-8',
            errors='ignore'
        )
        if result.returncode == 0:
            version_info = result.stdout.strip()
            return True, version_info
        else:
            return False, "Не вдалося отримати версію ClamAV"
    except Exception as e:
        return False, f"Помилка: {str(e)}"


def scan_file(file_path: str, options: Optional[Dict] = None, progress_callback: Optional[Callable] = None) -> Tuple[bool, str]:
    """
    Сканувати один файл
    
    Args:
        file_path: Шлях до файлу
        options: Словник з опціями сканування
        progress_callback: Функція для оновлення прогресу (progress, message)
    
    Returns:
        Tuple (успіх, результат)
    """
    if not os.path.exists(file_path):
        error_msg = f"Файл не знайдено: {file_path}"
        print(f"[ERROR] {error_msg}", file=sys.stderr)
        return False, error_msg
    
    print(f"[INFO] Початок сканування файлу: {file_path}")
    if progress_callback:
        progress_callback(0.1, f"Підготовка до сканування: {os.path.basename(file_path)}")
    
    settings = load_settings()
    if options:
        settings.update(options)
    
    cmd = [str(CLAMSCAN_EXE)]
    
    # Додати опції
    if settings.get("database_dir"):
        cmd.extend(["--database", settings["database_dir"]])
    
    if settings.get("max_filesize"):
        cmd.extend(["--max-filesize", str(settings["max_filesize"])])
    
    if settings.get("max_scansize"):
        cmd.extend(["--max-scansize", str(settings["max_scansize"])])
    
    if settings.get("official_db_only"):
        cmd.append("--official-db-only=yes")
    
    if settings.get("heuristic_alerts", True):
        cmd.append("--heuristic-alerts=yes")
    else:
        cmd.append("--heuristic-alerts=no")
    
    cmd.append(file_path)
    
    print(f"[INFO] Команда: {' '.join(cmd)}")
    if progress_callback:
        progress_callback(0.3, "Запуск сканування...")
    
    try:
        output_lines = []
        
        # Запускаємо процес з real-time виводом
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='ignore',
            bufsize=1,
            universal_newlines=True
        )
        
        if progress_callback:
            progress_callback(0.5, "Сканування в процесі...")
        
        # Читаємо вивід в реальному часі
        while True:
            line = process.stdout.readline()
            if not line:
                break
            line = line.strip()
            if line:
                print(f"[SCAN] {line}")
                output_lines.append(line)
                if progress_callback:
                    progress_callback(0.7, f"Обробка: {line[:50]}...")
        
        process.wait()
        returncode = process.returncode
        output = '\n'.join(output_lines)
        
        if progress_callback:
            progress_callback(0.9, "Завершення сканування...")
        
        # Перевірити чи знайдено вірус
        if "FOUND" in output or returncode == 1:
            result_msg = f"⚠️ ЗНАЙДЕНО ЗАГРОЗУ!\n\n{output}"
            print(f"[RESULT] ЗНАЙДЕНО ЗАГРОЗУ в файлі: {file_path}")
            if progress_callback:
                progress_callback(1.0, "Сканування завершено: знайдено загрозу!")
            return True, result_msg
        elif returncode == 0:
            result_msg = f"✅ Файл чистий\n\n{output}"
            print(f"[RESULT] Файл чистий: {file_path}")
            if progress_callback:
                progress_callback(1.0, "Сканування завершено: файл чистий")
            return True, result_msg
        else:
            error_msg = f"Помилка сканування:\n{output}"
            print(f"[ERROR] {error_msg}", file=sys.stderr)
            if progress_callback:
                progress_callback(1.0, "Помилка сканування")
            return False, error_msg
            
    except subprocess.TimeoutExpired:
        error_msg = "Помилка: Час сканування перевищено"
        print(f"[ERROR] {error_msg}", file=sys.stderr)
        if progress_callback:
            progress_callback(1.0, "Помилка: час перевищено")
        return False, error_msg
    except Exception as e:
        error_msg = f"Помилка: {str(e)}"
        print(f"[ERROR] {error_msg}", file=sys.stderr)
        if progress_callback:
            progress_callback(1.0, f"Помилка: {str(e)}")
        return False, error_msg


def scan_directory(dir_path: str, options: Optional[Dict] = None, progress_callback: Optional[Callable] = None) -> Tuple[bool, str]:
    """
    Сканувати директорію

    Args:
        dir_path: Шлях до директорії
        options: Словник з опціями сканування
        progress_callback: Функція для оновлення прогресу (progress, message)

    Returns:
        Tuple (успіх, результат)
    """
    if not os.path.exists(dir_path):
        error_msg = f"Директорія не знайдена: {dir_path}"
        print(f"[ERROR] {error_msg}", file=sys.stderr)
        return False, error_msg

    if not os.path.isdir(dir_path):
        error_msg = f"Шлях не є директорією: {dir_path}"
        print(f"[ERROR] {error_msg}", file=sys.stderr)
        return False, error_msg

    print(f"[INFO] Початок сканування директорії: {dir_path}")
    if progress_callback:
        progress_callback(0.1, f"Підготовка до сканування: {dir_path}")

    settings = load_settings()
    if options:
        settings.update(options)

    cmd = [str(CLAMSCAN_EXE)]

    # Додати опції
    if settings.get("database_dir"):
        cmd.extend(["--database", settings["database_dir"]])

    if settings.get("max_filesize"):
        cmd.extend(["--max-filesize", str(settings["max_filesize"])])

    if settings.get("max_scansize"):
        cmd.extend(["--max-scansize", str(settings["max_scansize"])])

    if settings.get("recursive", True):
        cmd.append("--recursive")

    if settings.get("official_db_only"):
        cmd.append("--official-db-only=yes")

    if settings.get("heuristic_alerts", True):
        cmd.append("--heuristic-alerts=yes")
    else:
        cmd.append("--heuristic-alerts=no")

    cmd.append(dir_path)

    print(f"[INFO] Команда: {' '.join(cmd)}")
    if progress_callback:
        progress_callback(0.2, "Запуск сканування директорії...")

    try:
        output_lines = []
        file_count = 0
        infected_count = 0
        start_time = time.time()
        timestamps = []  # tuples (processed_count, elapsed_seconds)

        # Запускаємо процес з real-time виводом
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='ignore',
            bufsize=1,
            universal_newlines=True
        )

        if progress_callback:
            progress_callback(0.3, "Сканування в процесі...")

        # Читаємо вивід в реальному часі
        while True:
            line = process.stdout.readline()
            if not line:
                break
            line = line.strip()
            if line:
                print(f"[SCAN] {line}")
                output_lines.append(line)

                # Підрахунок файлів
                if "FOUND" in line:
                    infected_count += 1
                if "OK" in line or "FOUND" in line:
                    file_count += 1

                # Сбор временных меток для расчета скорости
                elapsed = time.time() - start_time
                timestamps.append((file_count, elapsed))

                # Оновлюємо прогрес
                if progress_callback and file_count > 0:
                    progress = min(0.3 + (file_count * 0.6 / max(file_count, 1)), 0.95)
                    status = f"Оброблено файлів: {file_count}"
                    if infected_count > 0:
                        status += f" | Загроз: {infected_count}"
                    progress_callback(progress, status)

        process.wait()
        returncode = process.returncode
        output = '\n'.join(output_lines)

        # Расчет скорости сканирования
        speed_points = []
        last_count, last_t = 0, 0.0
        for count, t in timestamps:
            if last_t == 0.0:
                inst = count / (t if t>0 else 1)
            else:
                delta_files = count - last_count
                delta_t = t - last_t if (t - last_t) > 0 else 0.0001
                inst = delta_files / delta_t
            speed_points.append((t, inst))
            last_count, last_t = count, t

        # Подрахунок результатів
        infected_count = output.count("FOUND")
        clean_count = output.count("OK")

        summary = f"\n{'='*50}\n"
        summary += f"Підсумок сканування:\n"
        summary += f"Заражених файлів: {infected_count}\n"
        summary += f"Чистих файлів: {clean_count}\n"
        summary += f"Всього оброблено: {file_count}\n"
        summary += f"{'='*50}\n\n"

        print(f"[RESULT] Сканування завершено. Загроз: {infected_count}, Чистих: {clean_count}")

        if progress_callback:
            progress_callback(1.0, f"Загроз: {infected_count}, Чистих: {clean_count}")

        if infected_count > 0:
            return True, f"⚠️ ЗНАЙДЕНО ЗАГРОЗИ!\n{summary}{output}", speed_points
        else:
            return True, f"✅ Сканування завершено. Загроз не знайдено.\n{summary}{output}", speed_points

    except subprocess.TimeoutExpired:
        error_msg = "Помилка: Час сканування перевищено (30 хвилин)"
        print(f"[ERROR] {error_msg}", file=sys.stderr)
        if progress_callback:
            progress_callback(1.0, "Помилка: час перевищено")
        return False, error_msg, []
    except Exception as e:
        error_msg = f"Помилка: {str(e)}"
        print(f"[ERROR] {error_msg}", file=sys.stderr)
        if progress_callback:
            progress_callback(1.0, f"Помилка: {str(e)}")
        return False, error_msg, []


def update_databases(progress_callback: Optional[Callable] = None) -> Tuple[bool, str]:
    """
    Оновити бази даних ClamAV
    
    Args:
        progress_callback: Функція для оновлення прогресу (progress, message)
    
    Returns:
        Tuple (успіх, результат)
    """
    if not FRESHCLAM_EXE.exists():
        error_msg = f"Помилка: {FRESHCLAM_EXE} не знайдено"
        print(f"[ERROR] {error_msg}", file=sys.stderr)
        return False, error_msg
    
    print(f"[INFO] Початок оновлення баз даних ClamAV")
    if progress_callback:
        progress_callback(0.1, "Підготовка до оновлення баз...")
    
    settings = load_settings()
    db_dir = settings.get("database_dir", str(DATABASE_DIR))
    
    cmd = [str(FRESHCLAM_EXE)]
    
    if db_dir:
        cmd.extend(["--datadir", db_dir])
    
    print(f"[INFO] Команда: {' '.join(cmd)}")
    if progress_callback:
        progress_callback(0.2, "Запуск оновлення...")
    
    try:
        output_lines = []
        
        # Запускаємо процес з real-time виводом
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='ignore',
            bufsize=1,
            universal_newlines=True
        )
        
        if progress_callback:
            progress_callback(0.3, "Оновлення баз даних...")
        
        # Читаємо вивід в реальному часі
        while True:
            line = process.stdout.readline()
            if not line:
                break
            line = line.strip()
            if line:
                print(f"[UPDATE] {line}")
                output_lines.append(line)
                
                # Оновлюємо прогрес на основі ключових слів
                if progress_callback:
                    if "downloading" in line.lower() or "завантаження" in line.lower():
                        progress_callback(0.5, f"Завантаження: {line[:50]}...")
                    elif "testing" in line.lower() or "тестування" in line.lower():
                        progress_callback(0.7, f"Тестування: {line[:50]}...")
                    elif "done" in line.lower() or "готово" in line.lower():
                        progress_callback(0.9, "Завершення оновлення...")
                    else:
                        progress_callback(0.6, f"Обробка: {line[:50]}...")
        
        process.wait()
        returncode = process.returncode
        output = '\n'.join(output_lines)
        
        if progress_callback:
            progress_callback(0.95, "Фіналізація...")
        
        if returncode == 0:
            result_msg = f"✅ Бази даних успішно оновлено!\n\n{output}"
            print(f"[RESULT] Бази даних успішно оновлено")
            if progress_callback:
                progress_callback(1.0, "Оновлення завершено успішно!")
            return True, result_msg
        else:
            error_msg = f"Помилка оновлення баз:\n{output}"
            print(f"[ERROR] {error_msg}", file=sys.stderr)
            if progress_callback:
                progress_callback(1.0, "Помилка оновлення")
            return False, error_msg
            
    except subprocess.TimeoutExpired:
        error_msg = "Помилка: Час оновлення перевищено"
        print(f"[ERROR] {error_msg}", file=sys.stderr)
        if progress_callback:
            progress_callback(1.0, "Помилка: час перевищено")
        return False, error_msg
    except Exception as e:
        error_msg = f"Помилка: {str(e)}"
        print(f"[ERROR] {error_msg}", file=sys.stderr)
        if progress_callback:
            progress_callback(1.0, f"Помилка: {str(e)}")
        return False, error_msg


def get_database_info() -> Dict:
    """
    Отримати інформацію про бази даних
    
    Returns:
        Словник з інформацією про бази
    """
    settings = load_settings()
    db_dir = Path(settings.get("database_dir", str(DATABASE_DIR)))
    
    info = {
        "database_dir": str(db_dir),
        "databases": [],
        "total_size": 0,
        "exists": db_dir.exists()
    }
    
    if not db_dir.exists():
        return info
    
    # Пошук файлів баз даних (.cvd файли)
    cvd_files = list(db_dir.glob("*.cvd"))
    
    for cvd_file in cvd_files:
        stat = cvd_file.stat()
        size_mb = stat.st_size / (1024 * 1024)
        modified = datetime.fromtimestamp(stat.st_mtime)
        
        info["databases"].append({
            "name": cvd_file.name,
            "size_mb": round(size_mb, 2),
            "modified": modified.strftime("%Y-%m-%d %H:%M:%S")
        })
        info["total_size"] += stat.st_size
    
    info["total_size_mb"] = round(info["total_size"] / (1024 * 1024), 2)
    info["database_count"] = len(info["databases"])
    
    return info

