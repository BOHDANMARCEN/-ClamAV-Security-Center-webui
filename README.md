🛡️ **ClamAV Security Center WebUI**

![ClamAV Security Center WebUI Banner](assets/banner.png)

**Modern Web Interface for ClamAV • Real-Time Scanning • AI Analysis • Performance Graphs • Windows Security–Inspired UI**

The **ClamAV Security Center WebUI** transforms the classic ClamAV antivirus into a full-featured, modern security dashboard.
It provides real-time scanning, interactive results visualization, AI-powered analysis, performance metrics, system statistics, and one-click virus database updates — all inside a polished Windows Security–style dark interface.

This project brings enterprise-grade usability to one of the most trusted open-source antivirus engines.

---

## 📸 **Screenshots**

![Screenshot 1](screenshots/1.jpeg)
![Screenshot 2](screenshots/2.jpeg)
![Screenshot 3](screenshots/3.jpeg)
![Screenshot 4](screenshots/4.jpeg)
![Screenshot 5](screenshots/5.jpeg)

---

## 🚀 **Features**

### 🔍 Real-Time Scanning

* Live streamed output from `clamscan`
* Progress indicators (processed files, elapsed time)
* Highlighting of OK, WARNING, and FOUND results
* Recursive directory scanning support

### 🧠 AI-Assisted Analysis

* Heuristic inspection of filenames, directories, and anomalies
* Natural-language summary after each scan
* Suspicious pattern detection (multi-ext filenames, unusual paths, executables in Downloads, etc.)
* Exportable detailed AI output in JSON format

### 📊 Scan Performance Metrics

* Automatic speed graph (files per second)
* Visualization of throughput over time
* Ideal for analyzing large directory scans or performance tuning

### 🔧 Configuration Center

Configure ClamAV behavior directly from the UI:

* Scan recursion
* File size limits
* Database paths
* Heuristic analysis toggle
* Default scan policies

### 🔄 Virus Database Management

* One-click `freshclam` execution
* Real-time update log viewer
* Database version details and timestamps

### 💾 Exportable Reports

Export security reports in multiple formats:

* **JSON** — structured output + AI analysis
* **TXT** — human-readable summary

### 🎨 Modern Windows Security–Style UI

* Custom dark theme
* Fluent-style buttons and cards
* Clean typography & accessibility
* Layout optimized for clarity and usability

---

## 📦 **Project Structure**

```
.
├── app.py                     # Main WebUI application
├── style.css                  # UI styling (optional external file)
├── ai_analysis.py             # AI heuristic analysis module
├── scan_speed_*.png           # Auto-generated scan speed graphs
├── clamav_report_*.json       # Exported JSON reports
└── clamav_report_*.txt        # Exported TXT reports
```

---

## 🛠 **Installation**

### 1. Install Python dependencies

```
pip install -r requirements.txt
```

Required packages:

* `gradio`
* `matplotlib`
* `python-dotenv`

### 2. Install ClamAV

Ensure `clamscan` and `freshclam` are installed on your system.

If not in PATH, set environment variables:

```
CLAMSCAN_EXE=C:\path\to\clamscan.exe
FRESHCLAM_EXE=C:\path\to\freshclam.exe
```

### 3. Start the WebUI

```
python app.py
```

### 4. Open in browser

```
http://localhost:7860
```

---

## 🧠 **AI Heuristic Engine**

The AI module performs safe, metadata-only analysis:

* Suspicious filenames
* Deeply nested paths
* Multiple extensions
* Unusual patterns
* Executables in risky directories

No files are opened or modified.
All analysis is non-invasive and compliant with security practices.

---

## 💡 Why Use This Instead of Raw ClamAV?

| Feature                          | ClamAV CLI | Security Center WebUI |
| -------------------------------- | ---------- | --------------------- |
| Real-time streaming UI           | ❌          | ✔                     |
| Windows Defender–style dashboard | ❌          | ✔                     |
| AI post-scan analysis            | ❌          | ✔                     |
| Performance graphs               | ❌          | ✔                     |
| JSON/TXT export                  | ❌          | ✔                     |
| Configurable visual interface    | ❌          | ✔                     |
| Database management panel        | ❌          | ✔                     |
| Ideal for beginners              | ❌          | ✔ ✔ ✔                 |

---

## 📥 **Exportable Reports**

This WebUI generates two types of security reports:

### ✔ JSON Report

Includes:

* Parsed scan structure
* AI analysis
* All file results

### ✔ TXT Summary

Human-readable, formatted antivirus-style summary.

---

## 👨‍💻 **Author**

Created by **Bogdan Martsenyuk** — AI tools developer focused on practical machine learning, security automation, and intelligent systems.

---

## 📄 License

This interface is open-source.
ClamAV is licensed under GPLv2.

---

## ⭐ Support the Project

If you like this project, consider leaving a ⭐ on GitHub — it helps others discover it.

---