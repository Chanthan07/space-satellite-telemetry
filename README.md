<p align="center"><img src="./assets/banner.svg" alt="Space Technology – Satellite Telemetry & Health Monitoring Simulator" width="100%" /></p>

# Space Technology – Satellite Telemetry & Health Monitoring Simulator

Wokwi ESP32 CubeSat • Battery • Solar Power • Thermal Bus • Ground Station

## Download & Run Locally (Standalone)

**1. Download ZIP** from GitHub (`<> Code` → `Download ZIP`) and extract, or clone:
```powershell
git clone https://github.com/Chanthan07/space-satellite-telemetry.git
cd space-satellite-telemetry
```

**2. Install & Run:**
```powershell
pip install -r requirements.txt
python backend/app.py
```
*(Or run `.\start.ps1` directly on Windows)* — then open **`http://127.0.0.1:5003`**

## Wokwi Simulation
- Paste `wokwi/sketch.ino` and `wokwi/diagram.json` into **https://wokwi.com**.
- Optional live MQTT bridge: set `$env:ENABLE_MQTT = "1"` before running `python backend/app.py`.

## Run Automated Test
```powershell
python -m pytest tests/test_project.py -v
```
