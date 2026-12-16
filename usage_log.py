"""Logger penggunaan aircond: rekod status tiap minit ke SQLite, kira jam buka per hari.

Kenapa sendiri: API ConnectLife tak simpan sejarah penggunaan untuk unit ni
(endpoint tenaga pulangkan sifar semua; lihat PROGRESS.md), jadi data mesti
direkod di sini dan hanya wujud dari saat logger mula jalan.

Jurang data: logger cuma merekod bila app.py jalan. Selang antara dua sampel
yang lebih jauh dari MAX_GAP_S dianggap TIDAK DIKETAHUI (bukan ON, bukan OFF)
dan tak dikira, supaya PC tidur/mati tak mereka-reka jam penggunaan.
"""

import datetime as dt
import sqlite3
import sys
import threading
import time
from pathlib import Path

DB_PATH = Path(__file__).with_name("usage.db")
INTERVAL_S = 60
MAX_GAP_S = 150  # >2.5 selang = ada jurang (PC off/dashboard tak jalan)

_started = False
_start_lock = threading.Lock()


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init() -> None:
    with _conn() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS samples (
                ts INTEGER NOT NULL,
                puid TEXT NOT NULL,
                name TEXT,
                online INTEGER,
                power INTEGER,
                mode TEXT,
                target_temp REAL,
                room_temp REAL,
                voltage REAL,
                current_ma REAL
            )"""
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_samples_puid_ts ON samples (puid, ts)")


def record(devices: list[dict]) -> None:
    now = int(time.time())
    rows = [
        (
            now, d["puid"], d.get("name"), int(bool(d.get("online"))),
            int(bool(d.get("power"))) if d.get("online") else None,  # offline = status tak diketahui
            d.get("mode"), d.get("target_temp"), d.get("current_temp"),
            d.get("voltage"), d.get("current_ma"),
        )
        for d in devices
    ]
    with _conn() as conn:
        conn.executemany("INSERT INTO samples VALUES (?,?,?,?,?,?,?,?,?,?)", rows)


def start(fetch) -> None:
    """Mula thread pensampel. `fetch()` pulangkan senarai dict (puid, name, online, power, ...)."""
    global _started
    with _start_lock:
        if _started:
            return
        _started = True
    init()

    def loop() -> None:
        while True:
            try:
                record(fetch())
            except Exception as exc:  # jangan biar logger crash-kan dashboard
                print(f"[usage_log] gagal rekod: {exc!r}", file=sys.stderr, flush=True)
            time.sleep(INTERVAL_S)

    threading.Thread(target=loop, name="usage-logger", daemon=True).start()


def _split_by_day(start_ts: float, end_ts: float):
    """Pecah [start, end) mengikut tarikh tempatan; hasilkan (tarikh_iso, saat)."""
    cur = dt.datetime.fromtimestamp(start_ts)
    end = dt.datetime.fromtimestamp(end_ts)
    while cur < end:
        next_midnight = dt.datetime.combine(cur.date() + dt.timedelta(days=1), dt.time())
        seg_end = min(end, next_midnight)
        yield cur.date().isoformat(), (seg_end - cur).total_seconds()
        cur = seg_end


def _period(month, year, days, today):
    """Pulangkan (hari pertama, bilangan hari). month='YYYY-MM' atau year='YYYY' (dihadkan ke hari ini); lalai: N hari terakhir."""
    try:
        if month:
            y, m = (int(x) for x in month.split("-"))
            first = dt.date(y, m, 1)
            last = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
        elif year:
            first, last = dt.date(int(year), 1, 1), dt.date(int(year), 12, 31)
        else:
            n = max(1, min(int(days), 400))
            return today - dt.timedelta(days=n - 1), n
    except (ValueError, TypeError):
        n = max(1, min(int(days or 14), 400))
        return today - dt.timedelta(days=n - 1), n
    first = min(first, today)
    last = min(last, today)
    return first, (last - first).days + 1


def summary(days: int = 14, month: str | None = None, year: str | None = None) -> dict:
    today = dt.date.today()
    first_day, days = _period(month, year, days, today)
    last_ts = dt.datetime.combine(first_day + dt.timedelta(days=days), dt.time()).timestamp()
    since_ts = dt.datetime.combine(first_day, dt.time()).timestamp()
    now = time.time()

    init()
    with _conn() as conn:
        rows = conn.execute(
            "SELECT ts, puid, name, online, power, mode, voltage, current_ma "
            "FROM samples WHERE ts >= ? AND ts < ? ORDER BY puid, ts",
            (since_ts, last_ts),
        ).fetchall()
        first_ever = conn.execute("SELECT MIN(ts) FROM samples").fetchone()[0]

    date_keys = [(first_day + dt.timedelta(days=i)).isoformat() for i in range(days)]
    per_dev: dict[str, dict] = {}

    def acc(puid: str, name: str) -> dict:
        dev = per_dev.setdefault(puid, {"puid": puid, "name": name, "days": {
            k: {"date": k, "on_s": 0.0, "recorded_s": 0.0, "est_kwh": 0.0, "has_est": False, "modes": {}}
            for k in date_keys}})
        dev["name"] = name or dev["name"]
        return dev

    def add_interval(dev: dict, a: tuple, t0: float, t1: float) -> None:
        _, _, _, online, power, mode, voltage, current_ma = a
        for day, secs in _split_by_day(t0, t1):
            d = dev["days"].get(day)
            if d is None:
                continue
            d["recorded_s"] += secs
            if online and power:
                d["on_s"] += secs
                d["modes"][mode] = d["modes"].get(mode, 0.0) + secs
                if voltage and current_ma:
                    # kVA*jam: voltan x arus, TANPA faktor kuasa => anggaran atas-had, bukan bacaan meter.
                    d["est_kwh"] += (voltage * current_ma / 1000.0) / 1000.0 * (secs / 3600.0)
                    d["has_est"] = True

    prev_by_puid: dict[str, tuple] = {}
    for row in rows:
        puid = row[1]
        dev = acc(puid, row[2])
        prev = prev_by_puid.get(puid)
        if prev is not None and 0 < row[0] - prev[0] <= MAX_GAP_S:
            add_interval(dev, prev, prev[0], row[0])
        prev_by_puid[puid] = row
    for puid, last in prev_by_puid.items():  # selang yang sedang berjalan
        if 0 < now - last[0] <= MAX_GAP_S:
            add_interval(per_dev[puid], last, last[0], now)

    devices = []
    for dev in per_dev.values():
        day_list = []
        for k in date_keys:
            d = dev["days"][k]
            top_mode = max(d["modes"], key=d["modes"].get) if d["modes"] else None
            day_list.append({
                "date": k,
                "on_s": round(d["on_s"]),
                "recorded_s": round(d["recorded_s"]),
                "est_kwh": round(d["est_kwh"], 2) if d["has_est"] else None,
                "top_mode": top_mode,
            })
        devices.append({
            "puid": dev["puid"],
            "name": dev["name"],
            "days": day_list,
            "total_on_s": sum(x["on_s"] for x in day_list),
            "days_used": sum(1 for x in day_list if x["on_s"] >= 60),
            "total_est_kwh": (round(sum(x["est_kwh"] for x in day_list if x["est_kwh"]), 2)
                              if any(x["est_kwh"] is not None for x in day_list) else None),
        })
    devices.sort(key=lambda d: d["name"] or "")
    return {
        "days": days,
        "interval_s": INTERVAL_S,
        "recording_since": dt.datetime.fromtimestamp(first_ever).isoformat(timespec="minutes") if first_ever else None,
        "today": today.isoformat(),
        "devices": devices,
    }
