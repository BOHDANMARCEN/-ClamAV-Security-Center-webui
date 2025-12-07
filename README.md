🛡️ ClamAV Security Center WebUI — a modern, elegant antivirus dashboard with real-time scanning, AI summary, speed graphs, and one-click database updates.

Modern Web Interface for ClamAV with Real-Time Scanning, AI Analysis & Windows Security-Style UI

ClamAV Security Center is a fully-featured, modern web interface for the ClamAV antivirus engine.
It provides a beautiful Windows Defender–inspired design, real-time scanning logs, AI-powered heuristic analysis, performance metrics (files/sec graph), and exportable security reports — all inside a clean and intuitive Gradio-based dashboard.

This project transforms the raw ClamAV command-line output into a professional security console suitable for power users, developers, and forensic analysts.

✨ Key Features

🔍 Real-Time File & Directory Scanning

Live streaming of clamscan output

Progress updates: processed files, elapsed time

Colored status indicators (OK / WARNING / FOUND)

Parseable, structured scan results


🧠 AI-Enhanced Security Analysis

The system includes a heuristic “AI-style" analysis module that:

Summarizes scan results in natural language

Flags suspicious filenames & patterns

Highlights high-risk items

Provides a human-readable security verdict


Example:

> No threats detected. Your system is safe.
94 files scanned. Some unusual filenames detected in Downloads.



📊 Performance Metrics — Scan Speed Graph

After every scan, the app generates a real-time performance graph showing:

Files processed per second

Time-based speed curve

Useful for performance tuning or large directory diagnostics


💾 Exportable Reports (JSON & TXT)

Generate professional security reports containing:

Parsed scan results

AI/heuristic analysis summary

All findings and metadata


🎨 Windows Defender-Style UI (Custom CSS)

A polished, modern interface:

Fluent-style layout

Dark theme

Badge indicators

Clean typography

Smooth shadows and gradients


🔄 Database Update Panel (freshclam)

Update ClamAV virus definitions with a single click

View update results in real time




📦 Project Structure

.
├── app.py                     # Main application (Gradio UI + logic)
├── style.css                  # Windows Defender–style custom UI (optional external)
├── ai_analysis.py             # AI heuristic analysis module (optional)
├── scan_speed_*.png           # Auto-generated scan performance graphs
├── clamav_report_*.json       # Exported JSON reports
└── clamav_report_*.txt        # Exported TXT summaries



🚀 Installation

1. Install Requirements

pip install -r requirements.txt

Minimum required packages:

gradio

matplotlib

python-dotenv (optional)


2. Install ClamAV

Ensure clamscan and freshclam are installed and available in PATH.

On Windows, you may need to manually define:

set CLAMSCAN_EXE=C:\clamav\clamscan.exe
set FRESHCLAM_EXE=C:\clamav\freshclam.exe

3. Launch the App

python app.py

4. Open in Browser

Visit:
http://localhost:7860



🧠 AI Heuristic Engine (Overview)

The built-in AI module performs non-invasive metadata analysis:

Suspicious naming patterns

Multi-extension file anomalies

Executables in risky directories (e.g., Downloads)

Behavioral flags


No file contents are read — analysis is purely metadata-based and fully safe.



📝 Example Output

Scanning: C:\Users\User\Downloads
Files scanned: 95
Time: 73.6s
No infected files found.

AI Summary:
No threats detected. Your system is safe.
Some unusual filenames were identified.

Graph example (auto-generated):

scan_speed_20251207_233012.png



🛠 Exporting Reports

The application supports generating two types of reports:

✔ JSON

Includes:

Parsed scan results

AI analysis

Metadata


✔ TXT

Human-readable formatted report.



🔧 Optional Enhancements

The architecture allows extending the system with:

Local LLM integration

File classification heuristics

Directory structure visualization

Threat correlation logic




📜 License

This project uses ClamAV, licensed under GPLv2.
Your UI layer and AI enhancements may be licensed under your preferred open-source terms.



👨‍💻 Author

Developed with ❤️ to enhance ClamAV usability and bring modern security UX to open-source antivirus tooling.
