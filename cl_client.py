"""Background asyncio loop holding one ConnectLifeApi session, reused across
Flask requests so we don't re-login on every click.

Also implements the "timer" (auto on/off after N minutes) here, because the
reverse-engineered ConnectLife API has no confirmed timer property or endpoint
(the library mappings and GitHub issues were checked). So timers only run while
this app is running; they are not stored in the cloud like the official app's timers.
Pending timers are saved next to usage.db so that they survive a restart.
"""

import asyncio
import datetime as dt
import json
import os
import sys
import threading
from typing import Any, Coroutine

from dotenv import load_dotenv

from connectlife.api import ConnectLifeApi

from usage_log import DB_PATH

load_dotenv()

_loop = asyncio.new_event_loop()
_thread = threading.Thread(target=_loop.run_forever, daemon=True)
_thread.start()

_api = ConnectLifeApi(
    os.environ["CONNECTLIFE_EMAIL"],
    os.environ["CONNECTLIFE_PASSWORD"],
)

# puid -> {"fire_at": aware UTC datetime, "action": "on"|"off", "failed": bool, "future": Future | None}
_timers: dict[str, dict[str, Any]] = {}
_timer_file_lock = threading.Lock()
TIMER_FILE = DB_PATH.with_name("timers.json")
TIMER_RETRY_WAITS_S = (0, 20, 60)  # wait before each attempt to send the command
TIMER_LATE_LIMIT_S = 600  # a timer found more than this late after a restart is not run

# Flask (threaded) can call into cl_client from several requests at once; the
# ConnectLifeApi's token refresh/login isn't safe against concurrent calls
# (two requests can both see an expired token and both trigger a fresh login,
# which the gateway can reject). Serialize every call through this lock.
_api_lock = asyncio.Lock()


def run(coro: Coroutine[Any, Any, Any]) -> Any:
    """Run an async call against the shared event loop and block for the result."""
    future = asyncio.run_coroutine_threadsafe(coro, _loop)
    return future.result(timeout=30)


async def _get_devices() -> list[dict[str, Any]]:
    # get_appliances() logs in automatically on first call and refreshes the
    # token on later ones, so no explicit login() call is needed here.
    async with _api_lock:
        appliances = await _api.get_appliances()
    return [
        {
            "name": a.device_nickname,
            "puid": a.puid,
            "feature_code": a.device_feature_code,
            "online": a.offline_state == 1,
            "status": a.status_list,
        }
        for a in appliances
    ]


def get_devices() -> list[dict[str, Any]]:
    return run(_get_devices())


async def _set_properties(puid: str, properties: dict[str, str]) -> None:
    async with _api_lock:
        await _api.update_appliance(puid, properties)


def set_properties(puid: str, properties: dict[str, str]) -> None:
    run(_set_properties(puid, properties))


async def _timer_job(puid: str, delay_seconds: float, turn_on: bool) -> None:
    await asyncio.sleep(delay_seconds)
    for wait in TIMER_RETRY_WAITS_S:
        await asyncio.sleep(wait)
        try:
            async with _api_lock:
                await _api.update_appliance(puid, {"t_power": "1" if turn_on else "0"})
        except Exception as exc:
            print(f"[timer] command failed: {exc!r}", file=sys.stderr, flush=True)
        else:
            _timers.pop(puid, None)
            _save_timers()
            return
    if puid in _timers:  # keep it so the dashboard can say what did not happen
        _timers[puid]["failed"] = True
        _save_timers()


def _save_timers() -> None:
    with _timer_file_lock:
        data = {puid: {"fire_at": e["fire_at"].timestamp(), "action": e["action"], "failed": e["failed"]}
                for puid, e in list(_timers.items())}
        tmp = TIMER_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        tmp.replace(TIMER_FILE)


def _start_timer(puid: str, fire_at: dt.datetime, action: str, failed: bool = False) -> None:
    future = None
    if not failed:
        delay = max(0.0, (fire_at - dt.datetime.now(dt.UTC)).total_seconds())
        future = asyncio.run_coroutine_threadsafe(_timer_job(puid, delay, action == "on"), _loop)
    _timers[puid] = {"fire_at": fire_at, "action": action, "failed": failed, "future": future}


def restore_timers() -> None:
    """Re-arm the saved timers. Called once by the dashboard at start-up."""
    try:
        saved = json.loads(TIMER_FILE.read_text(encoding="utf-8"))
        now = dt.datetime.now(dt.UTC).timestamp()
        for puid, e in saved.items():
            late = now - e["fire_at"] > TIMER_LATE_LIMIT_S
            _start_timer(puid, dt.datetime.fromtimestamp(e["fire_at"], dt.UTC), e["action"], e["failed"] or late)
    except FileNotFoundError:
        return
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"[timer] could not restore saved timers: {exc!r}", file=sys.stderr, flush=True)


def _timer_payload(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "fire_at": entry["fire_at"].isoformat(timespec="seconds"),
        # The HH:MM clock time is computed HERE (this PC's local clock), not in the
        # browser: privacy browsers (LibreWolf, Firefox resistFingerprinting, etc.)
        # deliberately spoof the JS timezone to UTC, so client-side getHours() cannot
        # be trusted for an absolute time. A countdown (client-side, ms difference)
        # is safe because both ends are spoofed the same way.
        "fire_at_local": entry["fire_at"].astimezone().strftime("%H:%M"),
        "action": entry["action"],
        "failed": entry["failed"],
    }


def schedule_power(puid: str, minutes: float, turn_on: bool) -> dict[str, Any]:
    """Schedule an auto on/off after `minutes` minutes. Replaces an existing timer if there is one."""
    cancel_timer(puid)
    _start_timer(puid, dt.datetime.now(dt.UTC) + dt.timedelta(minutes=minutes), "on" if turn_on else "off")
    payload = _timer_payload(_timers[puid])
    _save_timers()
    return payload


def cancel_timer(puid: str) -> bool:
    entry = _timers.pop(puid, None)
    if entry is None:
        return False
    if entry["future"] is not None:
        entry["future"].cancel()
    _save_timers()
    return True


def get_timer(puid: str) -> dict[str, Any] | None:
    entry = _timers.get(puid)
    return None if entry is None else _timer_payload(entry)
