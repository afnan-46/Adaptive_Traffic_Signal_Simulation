# Adaptive Traffic Signal Simulation

[![Python](https://img.shields.io/badge/python-3.8%2B-blue)]() [![License](https://img.shields.io/badge/license-MIT-blue)]() [![CI](https://img.shields.io/badge/ci-none-lightgrey)]()

Adaptive Traffic Signal Simulation — a Python-based simulation for adaptive traffic control to reduce wait times and improve flow. Useful for researchers, students, and traffic simulation experiments.

## Demo

![simulation screenshot 1](https://github.com/user-attachments/assets/b17bb4a0-9279-41a4-b869-84e461054eba)
![simulation screenshot 2](https://github.com/user-attachments/assets/7b846ce7-2ce6-43ec-88e8-6ce4799507cc)

## Quick Start

1. Clone the repository:
```bash
git clone https://github.com/afnan-46/Adaptive_Traffic_Signal_Simulation.git
cd Adaptive_Traffic_Signal_Simulation
```

2. Create and activate a virtual environment:
```bash
python3 -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows (PowerShell)
# .\.venv\Scripts\Activate.ps1
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the default simulation (replace the script/config names if your repo uses different filenames):
```bash
python run_simulation.py --config configs/default.yaml
```

Notes
- If your entry point is a different file (e.g., `main.py` or `simulation.py`), replace `run_simulation.py` above.
- Add `docs/screenshot.png` or GIF files to your `docs/` folder and update the image links if needed.
