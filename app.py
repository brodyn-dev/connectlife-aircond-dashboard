"""Local dashboard to monitor and control Hisense ConnectLife air conditioners.

Run: venv/Scripts/python.exe app.py
Open: http://127.0.0.1:5000
"""

import datetime as dt
import json
import socket
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, jsonify, request
from waitress import serve

import cl_client
import usage_log

app = Flask(__name__)

# Mapping raw ConnectLife property values <-> label mesra manusia.
# Sumber: connectlife-ha mappings/009.yaml + 009-199.yaml + 009-105.yaml
# (air conditioner base mapping + per-feature-code override, confirm dari
# fetch GitHub repo oyvindwe/connectlife-ha — lihat PROGRESS.md).
WORK_MODE = {0: "fan_only", 1: "heat", 2: "cool", 3: "dry", 4: "auto"}
FAN_SPEED = {0: "auto", 5: "low", 6: "middle_low", 7: "medium", 8: "middle_high", 9: "high"}
SWING_ANGLE = {0: "swing", 1: "auto", 2: "bottom", 3: "low", 4: "mid_low", 5: "mid_high", 6: "high", 7: "top"}
SLEEP_MODE = {0: "off", 1: "general", 2: "for_old", 3: "for_young", 4: "for_kid"}
TEMP_UNIT = {0: "celsius", 1: "fahrenheit"}

WORK_MODE_REV = {v: k for k, v in WORK_MODE.items()}
FAN_SPEED_REV = {v: k for k, v in FAN_SPEED.items()}
SWING_ANGLE_REV = {v: k for k, v in SWING_ANGLE.items()}
SLEEP_MODE_REV = {v: k for k, v in SLEEP_MODE.items()}
TEMP_UNIT_REV = {v: k for k, v in TEMP_UNIT.items()}

# 009-105.yaml (model AS-09TW2RLDTT00) narrows work_mode to these 4 (no heat).
# Device lain (termasuk base 009.yaml / 009-199.yaml) dianggap sokong semua 5.
FEATURE_MODE_OPTIONS = {
    "105": ["fan_only", "cool", "dry", "auto"],
}
DEFAULT_MODE_OPTIONS = ["fan_only", "heat", "cool", "dry", "auto"]

# t_temp_compensate: 4-bit signed-ish encoding dari 009.yaml.
# 0=offset 0, 1..7=+1..+7, 9..15=-7..-1 (8 unused).
TEMP_COMPENSATE_OPTIONS = [str(o) for o in range(-7, 8)]  # "-7".."7" (excludes the unused slot 8)


def _encode_temp_compensate(offset: int) -> int:
    return offset if offset >= 0 else offset + 16


def _decode_temp_compensate(raw) -> int | None:
    if raw is None:
        return None
    try:
        raw = int(raw)
    except (TypeError, ValueError):
        return None
    if raw == 8:
        return None  # unused slot
    return raw if raw <= 7 else raw - 16


# Fault names whose meaning is confirmed (from common Hisense/HVAC protocol context).
# Other f_e_* codes are shown by their raw key only: do not invent meanings that are not certain.
FAULT_LABELS = {
    "f_e_inwifi": "Indoor Wi-Fi connection problem",
    "f_e_intemp": "Indoor temperature sensor fault",
    "f_e_outtemp": "Outdoor temperature sensor fault",
    "f_e_incoiltemp": "Indoor coil temperature sensor fault",
    "f_e_outcoiltemp": "Outdoor coil temperature sensor fault",
    "f_e_infanmotor": "Indoor fan motor fault",
    "f_e_inele": "Indoor electrical problem",
}
# f_e_push is an internal notification flag (disabled in connectlife-ha), not a real fault.
FAULT_IGNORE_KEYS = {"f_e_push"}


@app.before_request
def block_cross_site_writes():
    """Refuse commands sent by another website through a signed-in browser.

    The dashboard has no login of its own, so anything that changes state must come from its own page."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return None
    site = request.headers.get("Sec-Fetch-Site")
    origin = request.headers.get("Origin")
    if site is not None:
        allowed = site in ("same-origin", "none")
    else:  # older browsers, or a script that sends neither header
        allowed = origin is None or urlsplit(origin).netloc == request.host
    if not allowed:
        return jsonify({"error": "cross-site request refused"}), 403
    return None


def _json_safe(value):
    if isinstance(value, dt.datetime):
        return value.isoformat()
    return value


def _simplify(device: dict) -> dict:
    status = device["status"]
    feature_code = device["feature_code"]
    mode_raw = status.get("t_work_mode")
    fan_raw = status.get("t_fan_speed")
    swing_raw = status.get("t_swing_angle")
    sleep_raw = status.get("t_sleep")
    temp_unit_raw = status.get("t_temp_type")
    power_on = bool(status.get("t_power", 0))

    active_faults = [
        FAULT_LABELS.get(k, k)
        for k, v in status.items()
        if k.startswith("f_e_") and k not in FAULT_IGNORE_KEYS and v == 1
    ]

    humidity = status.get("f_humidity")
    if humidity == 128:  # unknown_value per 009.yaml
        humidity = None

    # Some models (for example feature_code 105) do not report some properties
    # in status_list at all: not "0"/"off", the hardware simply lacks the feature.
    # Detect this from the presence of the raw key so the UI can show
    # "Not supported" clearly instead of a false default.
    supported = {
        "temp_compensate": "t_temp_compensate" in status,
        "swing_angle": "t_swing_angle" in status,
        "display_light": "t_dimmer" in status,
        "fresh_air": "t_fresh_air" in status,
        "purify": "t_purify" in status,
        "heat_8c": "t_8heat" in status,
        "ai_mode": "t_tms" in status,
        "fan_mute": "t_fan_mute" in status,
        "eco": "t_eco" in status,
        "super": "t_super" in status,
        "sleep": "t_sleep" in status,
        "temp_unit": "t_temp_type" in status,
    }

    return {
        "name": device["name"],
        "puid": device["puid"],
        "feature_code": feature_code,
        "online": device["online"],
        "power": power_on,
        "target_temp": status.get("t_temp"),
        "current_temp": status.get("f_temp_in"),
        "mode": WORK_MODE.get(mode_raw, mode_raw),
        "mode_options": FEATURE_MODE_OPTIONS.get(feature_code, DEFAULT_MODE_OPTIONS),
        "fan": FAN_SPEED.get(fan_raw, fan_raw),
        "swing_angle": SWING_ANGLE.get(swing_raw, swing_raw),
        "eco": bool(status.get("t_eco", 0)),
        "super": bool(status.get("t_super", 0)),
        "sleep": SLEEP_MODE.get(sleep_raw, sleep_raw),
        # -- Advanced controls --
        "fresh_air": bool(status.get("t_fresh_air", 0)),
        "purify": bool(status.get("t_purify", 0)),
        "fan_mute": bool(status.get("t_fan_mute", 0)),
        "heat_8c": bool(status.get("t_8heat", 0)),
        # t_dimmer is inverted in the original mapping (raw 0 = light ON, 1 = OFF).
        "display_light": status.get("t_dimmer") == 0,
        "ai_mode": bool(status.get("t_tms", 0)),
        "temp_unit": TEMP_UNIT.get(temp_unit_raw, temp_unit_raw),
        "temp_compensate": _decode_temp_compensate(status.get("t_temp_compensate")),
        "supported": supported,
        # "available" condition (from the YAML mapping + hardware support), used to disable toggles in the UI.
        "heat_8c_available": supported["heat_8c"] and power_on and mode_raw == 1,
        "fan_mute_available": supported["fan_mute"] and power_on and mode_raw in (0, 1, 2),
        "super_available": supported["super"] and power_on and mode_raw in (1, 2),
        "eco_available": supported["eco"] and power_on and (
            mode_raw in (1, 2, 3) if feature_code == "199" else mode_raw in (0, 1, 2, 3)
        ),
        # -- Sensor (read-only) --
        "humidity": humidity,
        "voltage": status.get("f_votage"),
        "current_ma": status.get("f_electricity"),
        "power_output_w": status.get("f_heat_qvalue") if mode_raw == 1 else status.get("f_cool_qvalue"),
        "faults": active_faults,
        "timer": cl_client.get_timer(device["puid"]),
        "raw_status": {k: _json_safe(v) for k, v in status.items()},
    }


@app.get("/")
def index():
    # Keep browsers from caching an old index.html (a stale cached script was once
    # served even after a refresh).
    response = app.send_static_file("index.html")
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/manifest.webmanifest")
def pwa_manifest():
    response = app.send_static_file("manifest.webmanifest")
    response.headers["Content-Type"] = "application/manifest+json"
    return response


@app.get("/sw.js")
def pwa_service_worker():
    # Must be served from the root so the service worker scope is "/" (not "/static/").
    response = app.send_static_file("sw.js")
    response.headers["Cache-Control"] = "no-cache"
    response.headers["Content-Type"] = "text/javascript"
    return response


@app.get("/api/devices")
def api_devices():
    devices = cl_client.get_devices()
    return jsonify([_simplify(d) for d in devices])


@app.post("/api/devices/<puid>/set")
def api_set(puid: str):
    body = request.get_json(force=True)
    properties: dict[str, str] = {}

    if "power" in body:
        properties["t_power"] = "1" if body["power"] else "0"
    if "target_temp" in body:
        temp = int(body["target_temp"])
        temp = max(16, min(32, temp))
        properties["t_temp"] = str(temp)
    if "mode" in body and body["mode"] in WORK_MODE_REV:
        properties["t_work_mode"] = str(WORK_MODE_REV[body["mode"]])
    if "fan" in body and body["fan"] in FAN_SPEED_REV:
        properties["t_fan_speed"] = str(FAN_SPEED_REV[body["fan"]])
    if "swing_angle" in body and body["swing_angle"] in SWING_ANGLE_REV:
        properties["t_swing_angle"] = str(SWING_ANGLE_REV[body["swing_angle"]])
    if "eco" in body:
        properties["t_eco"] = "1" if body["eco"] else "0"
    if "super" in body:
        properties["t_super"] = "1" if body["super"] else "0"
    if "sleep" in body and body["sleep"] in SLEEP_MODE_REV:
        properties["t_sleep"] = str(SLEEP_MODE_REV[body["sleep"]])
    if "fresh_air" in body:
        properties["t_fresh_air"] = "1" if body["fresh_air"] else "0"
    if "purify" in body:
        properties["t_purify"] = "1" if body["purify"] else "0"
    if "fan_mute" in body:
        properties["t_fan_mute"] = "1" if body["fan_mute"] else "0"
    if "heat_8c" in body:
        properties["t_8heat"] = "1" if body["heat_8c"] else "0"
    if "display_light" in body:
        properties["t_dimmer"] = "0" if body["display_light"] else "1"
    if "ai_mode" in body:
        properties["t_tms"] = "1" if body["ai_mode"] else "0"
    if "temp_unit" in body and body["temp_unit"] in TEMP_UNIT_REV:
        properties["t_temp_type"] = str(TEMP_UNIT_REV[body["temp_unit"]])
    if "temp_compensate" in body:
        offset = max(-7, min(7, int(body["temp_compensate"])))
        properties["t_temp_compensate"] = str(_encode_temp_compensate(offset))

    if not properties:
        return jsonify({"error": "no valid properties in request"}), 400

    cl_client.set_properties(puid, properties)
    return jsonify({"ok": True, "sent": properties})


@app.post("/api/devices/<puid>/timer")
def api_set_timer(puid: str):
    body = request.get_json(force=True)
    try:
        minutes = float(body["minutes"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "minutes (number) is required"}), 400
    if minutes <= 0 or minutes > 24 * 60:
        return jsonify({"error": "minutes must be between 1 and 1440 (24 hours)"}), 400
    turn_on = body.get("action") == "on"
    result = cl_client.schedule_power(puid, minutes, turn_on)
    return jsonify({"ok": True, "timer": result})


@app.delete("/api/devices/<puid>/timer")
def api_cancel_timer(puid: str):
    cancelled = cl_client.cancel_timer(puid)
    return jsonify({"ok": True, "cancelled": cancelled})


@app.get("/api/usage")
def api_usage():
    days = request.args.get("days", 14, type=int)
    return jsonify(usage_log.summary(days, request.args.get("month"), request.args.get("year")))


@app.get("/api/day")
def api_day():
    """One day in detail (5-minute buckets, ON sessions). ?date=YYYY-MM-DD, default today."""
    return jsonify(usage_log.day(request.args.get("date")))


# --- Electricity tariff (for the cost estimate). The user can change the rate; it is saved in tariff.json (gitignored). ---
TARIFF_FILE = Path(__file__).with_name("tariff.json")
# Base TNB domestic rate, Peninsular Malaysia (RP4, from July 2025): energy 27.03 + capacity 4.55 + network 12.85 sen/kWh.
# Excludes AFA, SST, EEI, KWTBB and the retail charge. The figures come from third-party sites citing Suruhanjaya Tenaga;
# the official TNB site could not be read automatically, so users should check the rate against their own bill.
DEFAULT_TARIFF_SEN = 44.43


def _read_settings() -> dict:
    try:
        data = json.loads(TARIFF_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _in_range(value, low: float, high: float) -> float | None:
    try:
        v = round(float(value), 2)
    except (TypeError, ValueError):
        return None
    return v if low <= v <= high else None


@app.get("/api/tariff")
def api_get_tariff():
    saved = _read_settings()
    v = _in_range(saved.get("sen_per_kwh"), 1, 200) or DEFAULT_TARIFF_SEN
    return jsonify({"sen_per_kwh": v, "default_sen_per_kwh": DEFAULT_TARIFF_SEN, "is_default": v == DEFAULT_TARIFF_SEN,
                    "bill_kwh": _in_range(saved.get("bill_kwh"), 1, 100000)})


@app.post("/api/tariff")
def api_set_tariff():
    """Change only the keys that are sent; null clears one (the rate then falls back to the default)."""
    body = request.get_json(silent=True) or {}
    saved = _read_settings()
    for key, high in (("sen_per_kwh", 200), ("bill_kwh", 100000)):
        if key not in body:
            continue
        if body[key] is None:
            saved.pop(key, None)
            continue
        v = _in_range(body[key], 1, high)
        if v is None:
            return jsonify({"error": f"{key} must be a number between 1 and {high}"}), 400
        saved[key] = v
    TARIFF_FILE.write_text(json.dumps(saved), encoding="utf-8")
    return api_get_tariff()


@app.get("/api/options")
def api_options():
    return jsonify(
        {
            "mode": list(WORK_MODE_REV.keys()),
            "fan": list(FAN_SPEED_REV.keys()),
            "swing_angle": list(SWING_ANGLE_REV.keys()),
            "sleep": list(SLEEP_MODE_REV.keys()),
            "temp_unit": list(TEMP_UNIT_REV.keys()),
            "temp_compensate": TEMP_COMPENSATE_OPTIONS,
        }
    )


def _usage_fetch() -> list[dict]:
    return [_simplify(d) for d in cl_client.get_devices()]


if __name__ == "__main__":
    # Take the port first: a second copy must exit here, before it runs timers or records usage.
    # (Left to itself, Waitress lets two copies share a port on Windows.)
    listener = socket.create_server(("127.0.0.1", 5000), backlog=128)
    cl_client.restore_timers()
    usage_log.start(_usage_fetch)  # record status every minute while app.py runs
    # Waitress starts its worker threads once. Flask's own server starts one per request, and it
    # froze for good on 2026-12-29 when one of those threads never finished starting.
    serve(app, sockets=[listener], threads=12, ident=None)
