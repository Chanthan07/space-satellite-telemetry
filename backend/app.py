"""Satellite Telemetry & Health Monitoring Simulator — Ground Station Backend."""

from __future__ import annotations

import json
import os
import random
import threading
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request, send_from_directory

STATIC_DIR = Path(__file__).resolve().parent / "static"
app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="")

LOCK = threading.Lock()
PACKETS: deque[dict[str, Any]] = deque(maxlen=120)
FAULTS: deque[dict[str, Any]] = deque(maxlen=60)
STATE = {
    "sat_id": "SAT-TN-01",
    "mqtt_connected": False,
    "mqtt_topic": os.getenv("MQTT_TOPIC", "space/sat-tn-01/telemetry"),
    "seq": 1,
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def process_telemetry(pkt: dict[str, Any]) -> dict[str, Any]:
    batt_v = float(pkt.get("battery_v", 7.8))
    solar_w = float(pkt.get("solar_w", 18.4))
    temp_c = float(pkt.get("temp_c", 24.0))
    rssi = int(pkt.get("rssi_dbm", -76))

    soc = max(0, min(100, int(((batt_v - 6.0) / 2.4) * 100)))
    orbit = str(pkt.get("orbit") or ("SUNLIT" if solar_w > 4.0 else "ECLIPSE"))

    faults: list[str] = []
    health = "NOMINAL"
    subsystem_mode = "SCIENCE_ACTIVE"

    if batt_v < 6.6:
        faults.append(f"LOW BATTERY VOLTAGE: {batt_v:.2f}V (SOC {soc}%) — Switching to Safe Mode")
        health = "FAULT"
        subsystem_mode = "SAFE_MODE"
    if temp_c > 55.0:
        faults.append(f"THERMAL OVERHEAT: Bus temp {temp_c:.1f}°C > 55.0°C")
        health = "FAULT"
    elif temp_c < -15.0:
        faults.append(f"THERMAL UNDERCOOL: Bus temp {temp_c:.1f}°C < -15.0°C — Heaters Active")
        health = "WARNING" if health == "NOMINAL" else health
    if rssi < -105:
        faults.append(f"WEAK S-BAND LINK: RSSI {rssi} dBm")
        health = "WARNING" if health == "NOMINAL" else health

    with LOCK:
        seq = int(pkt.get("seq") or STATE["seq"])
        STATE["seq"] = seq + 1
        rec = {
            "timestamp": pkt.get("timestamp") or utc_now(),
            "sat_id": str(pkt.get("sat_id") or STATE["sat_id"]),
            "seq": seq,
            "orbit": orbit,
            "battery_v": round(batt_v, 2),
            "battery_soc": soc,
            "solar_w": round(solar_w, 2),
            "temp_c": round(temp_c, 1),
            "rssi_dbm": rssi,
            "subsystem_mode": subsystem_mode,
            "health": health,
            "faults": faults,
            "raw_hex": f"0x{seq:04X}{int(batt_v*100):04X}{int(solar_w*10):04X}",
        }
        PACKETS.appendleft(rec)
        for f in faults:
            FAULTS.appendleft({"timestamp": rec["timestamp"], "seq": seq, "health": health, "message": f})
    return rec


def seed_initial() -> None:
    if not PACKETS:
        process_telemetry({"battery_v": 7.9, "solar_w": 19.2, "temp_c": 22.4, "rssi_dbm": -74, "orbit": "SUNLIT"})


def start_mqtt_if_enabled() -> None:
    if os.getenv("ENABLE_MQTT", "0") != "1":
        return
    try:
        import paho.mqtt.client as mqtt

        def on_connect(c, _u, _f, rc, _p=None):
            STATE["mqtt_connected"] = rc == 0
            if rc == 0:
                c.subscribe(STATE["mqtt_topic"])

        def on_message(_c, _u, msg):
            try:
                process_telemetry(json.loads(msg.payload.decode("utf-8")))
            except Exception:
                pass

        cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        cli.on_connect = on_connect
        cli.on_message = on_message
        cli.connect_async(os.getenv("MQTT_BROKER", "broker.hivemq.com"), 1883, 60)
        cli.loop_start()
    except Exception:
        STATE["mqtt_connected"] = False


@app.get("/")
def index():
    return send_from_directory(str(STATIC_DIR), "index.html")


@app.get("/favicon.ico")
def favicon():
    return ("", 204)


@app.get("/api/dashboard")
def dashboard():
    seed_initial()
    with LOCK:
        return jsonify({"state": STATE, "latest": PACKETS[0], "packets": list(PACKETS)[:30], "faults": list(FAULTS)[:25]})


@app.post("/api/simulate")
def simulate():
    body = request.get_json(force=True, silent=True) or {}
    mode = body.get("mode", "sunlit")
    presets = {
        "sunlit": {"battery_v": round(random.uniform(7.8, 8.3), 2), "solar_w": round(random.uniform(17.5, 23.0), 2), "temp_c": round(random.uniform(20, 32), 1), "rssi_dbm": -72, "orbit": "SUNLIT"},
        "eclipse": {"battery_v": 7.1, "solar_w": 0.0, "temp_c": -18.5, "rssi_dbm": -84, "orbit": "ECLIPSE"},
        "thermal_fault": {"battery_v": 7.9, "solar_w": 23.8, "temp_c": 61.4, "rssi_dbm": -79, "orbit": "SUNLIT"},
        "low_battery": {"battery_v": 6.32, "solar_w": 0.8, "temp_c": 8.0, "rssi_dbm": -108, "orbit": "ECLIPSE"},
    }
    return jsonify(process_telemetry(presets.get(mode, presets["sunlit"])))


@app.post("/api/clear")
def clear():
    with LOCK:
        FAULTS.clear()
    return jsonify({"ok": True})


if __name__ == "__main__":
    seed_initial()
    start_mqtt_if_enabled()
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5003")), debug=False)
