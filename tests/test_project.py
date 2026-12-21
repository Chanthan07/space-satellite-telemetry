import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
import app as mod

def test_satellite_telemetry():
    cli = mod.app.test_client()
    assert cli.get("/").status_code == 200
    fault = cli.post("/api/simulate", json={"mode": "low_battery"}).get_json()
    assert fault["health"] == "FAULT" and fault["subsystem_mode"] == "SAFE_MODE"
