Write-Host "Installing dependencies & starting Space Technology – Satellite Telemetry & Health Monitoring Simulator on http://127.0.0.1:5003 ..." -ForegroundColor Cyan
pip install -r requirements.txt
Start-Process "http://127.0.0.1:5003"
python backend/app.py
