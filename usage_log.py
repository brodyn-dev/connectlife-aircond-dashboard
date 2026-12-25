"""Usage logger: records status every minute into SQLite and computes hours on per day.

Why our own: the ConnectLife API keeps no usage history for these units
(the energy endpoint returns all zeros; see PROGRESS.md), so the data has to be
recorded here and only exists from the moment the logger started.

Data gaps: the logger only records while app.py runs. Two samples further apart
than MAX_GAP_S are treated as UNKNOWN (neither ON nor OFF) and are not counted,
so a sleeping or powered-off PC never invents usage hours.
"""

import datetime as dt
import os
import sqlite3
import sys
import threading
import time
from pathlib import Path


def _data_dir() -> Path:
    """Keep the live database out of synced folders (OneDrive cannot sync a
    SQLite file that is open: the -wal/-shm files stay locked).

    Override with CONNECTLIFE_DATA_DIR; otherwise %LOCALAPPDATA%\\ConnectLife on
    Windows, or the project folder elsewhere."""
    override = os.environ.get("CONNECTLIFE_DATA_DIR")
    local = os.environ.get("LOCALAPPDATA")
    base = Path(override) if override else (Path(local) / "ConnectLife" if local else Path(__file__).parent)
    base.mkdir(parents=True, exist_ok=True)
    return base


DB_PATH = _data_dir() / "usage.db"
INTERVAL_S = 60
MAX_GAP_S = 150  # >2.5 intervals = a gap (PC off / dashboard not running)
MIN_HOUR_S = 1800  # an hour with less recorded time than this is "unknown" in the heatmap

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
            int(bool(d.get("power"))) if d.get("online") else None,  # offline = status unknown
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
            except Exception as exc:  # never let the logger crash the dashboard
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


def _split_by_hour(start_ts: float, end_ts: float):
    """Split [start, end) at local clock hours; yield (iso_date, hour, seconds)."""
    cur = dt.datetime.fromtimestamp(start_ts)
    end = dt.datetime.fromtimestamp(end_ts)
    while cur < end:
        next_hour = cur.replace(minute=0, second=0, microsecond=0) + dt.timedelta(hours=1)
        seg_end = min(end, next_hour)
        yield cur.date().isoformat(), cur.hour, (seg_end - cur).total_seconds()
        cur = seg_end


def _period(month, year, days, today):
    """Return (first day, number of days). month='YYYY-MM' or year='YYYY' (capped at today); default: the last N days."""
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
            "SELECT ts, puid, name, online, power, mode, voltage, current_ma, target_temp, room_temp "
            "FROM samples WHERE ts >= ? AND ts < ? ORDER BY puid, ts",
            (since_ts, last_ts),
        ).fetchall()
        first_ever = conn.execute("SELECT MIN(ts) FROM samples").fetchone()[0]

    date_keys = [(first_day + dt.timedelta(days=i)).isoformat() for i in range(days)]
    per_dev: dict[str, dict] = {}

    def acc(puid: str, name: str) -> dict:
        dev = per_dev.get(puid)
        if dev is None:  # build the day slots once per unit, not once per sample
            dev = per_dev[puid] = {"puid": puid, "name": name, "days": {
                k: {"date": k, "on_s": 0.0, "recorded_s": 0.0, "est_kwh": 0.0, "has_est": False, "modes": {},
                    "temp_s": 0.0, "target_sum": 0.0, "room_sum": 0.0,
                    "hr_on": [0.0] * 24, "hr_rec": [0.0] * 24}
                for k in date_keys}, "run": None, "longest": None}
        dev["name"] = name or dev["name"]
        return dev

    def add_interval(dev: dict, a: tuple, t0: float, t1: float) -> None:
        _, _, _, online, power, mode, voltage, current_ma, target_temp, room_temp = a
        if month and online and power:
            run = dev["run"]
            if run is not None and abs(run[1] - t0) < 1:   # continues without a gap or an OFF sample
                run[1] = t1
            else:
                run = dev["run"] = [t0, t1]
            if dev["longest"] is None or run[1] - run[0] > dev["longest"][1] - dev["longest"][0]:
                dev["longest"] = list(run)
        if month:  # only the Month view draws the hour-by-day heatmap
            for day, hour, secs in _split_by_hour(t0, t1):
                d = dev["days"].get(day)
                if d is not None:
                    d["hr_rec"][hour] += secs
                    d["hr_on"][hour] += secs if online and power else 0.0
        for day, secs in _split_by_day(t0, t1):
            d = dev["days"].get(day)
            if d is None:
                continue
            d["recorded_s"] += secs
            if online and power:
                d["on_s"] += secs
                d["modes"][mode] = d["modes"].get(mode, 0.0) + secs
                if target_temp is not None and room_temp is not None:
                    # Temperatures are averaged over ON time only, weighted by interval length.
                    d["temp_s"] += secs
                    d["target_sum"] += target_temp * secs
                    d["room_sum"] += room_temp * secs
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
    for puid, last in prev_by_puid.items():  # the interval currently in progress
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
                "avg_target": round(d["target_sum"] / d["temp_s"], 1) if d["temp_s"] else None,
                "avg_room": round(d["room_sum"] / d["temp_s"], 1) if d["temp_s"] else None,
            })
            if month:  # share of the recorded part of each hour that the unit was on
                day_list[-1]["hours"] = [round(on / rec, 2) if rec >= MIN_HOUR_S else None
                                         for on, rec in zip(d["hr_on"], d["hr_rec"])]
        longest = dev["longest"]
        devices.append({
            "puid": dev["puid"],
            "name": dev["name"],
            "longest_run": {"start": dt.datetime.fromtimestamp(longest[0]).isoformat(timespec="minutes"),
                            "secs": round(longest[1] - longest[0])} if longest else None,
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


BUCKET_S = 300  # day view resolution: 5 minutes (288 buckets per day)


def day(date_str: str | None = None) -> dict:
    """One local calendar day in detail: 5-minute buckets, ON sessions and totals per unit.

    Room temperature is shown whenever the unit reports it (also while off = ambient);
    target temperature only while the unit is ON. Same gap rule as summary(): samples
    further apart than MAX_GAP_S are unknown time, not ON or OFF."""
    today = dt.date.today()
    try:
        d = dt.date.fromisoformat(date_str) if date_str else today
    except ValueError:
        d = today
    d = min(d, today)
    start_ts = dt.datetime.combine(d, dt.time()).timestamp()
    end_ts = dt.datetime.combine(d + dt.timedelta(days=1), dt.time()).timestamp()
    now = time.time()

    init()
    with _conn() as conn:
        rows = conn.execute(
            "SELECT ts, puid, name, online, power, mode, voltage, current_ma, target_temp, room_temp "
            "FROM samples WHERE ts >= ? AND ts < ? ORDER BY puid, ts",
            (start_ts, end_ts),
        ).fetchall()
        first_ever = conn.execute("SELECT MIN(ts) FROM samples").fetchone()[0]

    hm = lambda ts: dt.datetime.fromtimestamp(ts).strftime("%H:%M")
    per_dev: dict[str, dict] = {}

    for row in rows:
        ts, puid, name, online, power, mode, voltage, current_ma, target, room = row
        dev = per_dev.setdefault(puid, {
            "puid": puid, "name": name, "buckets": {}, "sessions": [], "cur": None,
            "on_s": 0.0, "recorded_s": 0.0, "kwh": 0.0, "has_est": False,
            "t_s": 0.0, "t_room": 0.0, "t_target": 0.0, "prev": None,
        })
        dev["name"] = name or dev["name"]
        is_on = bool(online and power)

        b = dev["buckets"].setdefault(int((ts - start_ts) // BUCKET_S), {
            "n": 0, "on_n": 0, "room_sum": 0.0, "room_n": 0, "target_sum": 0.0, "target_n": 0, "modes": {}})
        b["n"] += 1
        if online and room is not None:
            b["room_sum"] += room
            b["room_n"] += 1
        if is_on:
            b["on_n"] += 1
            b["modes"][mode] = b["modes"].get(mode, 0) + 1
            if target is not None:
                b["target_sum"] += target
                b["target_n"] += 1

        prev = dev["prev"]
        if prev is not None and 0 < ts - prev[0] <= MAX_GAP_S:
            secs = ts - prev[0]
            dev["recorded_s"] += secs
            if prev[1]:  # previous sample was ON: this interval counts as ON
                dev["on_s"] += secs
                if prev[4] and prev[5]:
                    dev["kwh"] += (prev[4] * prev[5] / 1000.0) / 1000.0 * (secs / 3600.0)
                    dev["has_est"] = True
                if prev[6] is not None and prev[7] is not None:
                    dev["t_s"] += secs
                    dev["t_room"] += prev[7] * secs
                    dev["t_target"] += prev[6] * secs
                cur = dev["cur"]
                if cur is None:
                    cur = dev["cur"] = {"start": prev[0], "end": ts, "secs": 0.0, "modes": {}, "tsum": 0.0, "ts": 0.0}
                cur["end"] = ts
                cur["secs"] += secs
                cur["modes"][prev[2]] = cur["modes"].get(prev[2], 0.0) + secs
                if prev[6] is not None:
                    cur["tsum"] += prev[6] * secs
                    cur["ts"] += secs
            else:
                _close_session(dev)
        else:
            _close_session(dev)  # first sample, or a gap: any open session ends here
        # prev tuple: (ts, is_on, mode, _, voltage, current_ma, target, room)
        dev["prev"] = (ts, is_on, mode, None, voltage, current_ma, target, room)

    devices = []
    for dev in per_dev.values():
        last = dev["prev"]
        ongoing = False
        if last is not None and d == today and 0 < now - last[0] <= MAX_GAP_S and last[1]:
            # The interval in progress counts too, and the open session is still running.
            secs = now - last[0]
            dev["recorded_s"] += secs
            dev["on_s"] += secs
            cur = dev["cur"]
            if cur is None:
                cur = dev["cur"] = {"start": last[0], "end": now, "secs": 0.0, "modes": {}, "tsum": 0.0, "ts": 0.0}
            cur["end"] = now
            cur["secs"] += secs
            cur["modes"][last[2]] = cur["modes"].get(last[2], 0.0) + secs
            if last[6] is not None:
                cur["tsum"] += last[6] * secs
                cur["ts"] += secs
            ongoing = True
        _close_session(dev, ongoing=ongoing)

        buckets = []
        for i in sorted(dev["buckets"]):
            b = dev["buckets"][i]
            buckets.append({
                "i": i,  # minute of day = i * 5
                "room": round(b["room_sum"] / b["room_n"], 1) if b["room_n"] else None,
                "target": round(b["target_sum"] / b["target_n"], 1) if b["target_n"] else None,
                "on": b["on_n"] > 0 and b["on_n"] * 2 >= b["n"],  # mostly ON in this 5-minute slot
                "mode": max(b["modes"], key=b["modes"].get) if b["modes"] else None,
            })
        sessions = [{
            "start": hm(s["start"]), "end": hm(s["end"]), "ongoing": s.get("ongoing", False),
            "secs": round(s["secs"]),
            "mode": max(s["modes"], key=s["modes"].get) if s["modes"] else None,
            "target": round(s["tsum"] / s["ts"], 1) if s["ts"] else None,
        } for s in dev["sessions"] if s["secs"] >= 60]
        devices.append({
            "puid": dev["puid"], "name": dev["name"],
            "on_s": round(dev["on_s"]), "recorded_s": round(dev["recorded_s"]),
            "est_kwh": round(dev["kwh"], 2) if dev["has_est"] else None,
            "avg_room": round(dev["t_room"] / dev["t_s"], 1) if dev["t_s"] else None,
            "avg_target": round(dev["t_target"] / dev["t_s"], 1) if dev["t_s"] else None,
            "sessions": sessions, "buckets": buckets,
        })
    devices.sort(key=lambda x: x["name"] or "")
    now_dt = dt.datetime.fromtimestamp(now)
    return {
        "date": d.isoformat(), "today": today.isoformat(), "bucket_s": BUCKET_S,
        "now_min": now_dt.hour * 60 + now_dt.minute if d == today else None,
        "recording_since": dt.datetime.fromtimestamp(first_ever).isoformat(timespec="minutes") if first_ever else None,
        "devices": devices,
    }


def _close_session(dev: dict, ongoing: bool = False) -> None:
    cur = dev.get("cur")
    if cur is not None:
        cur["ongoing"] = ongoing
        dev["sessions"].append(cur)
        dev["cur"] = None
