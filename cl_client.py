"""Background asyncio loop holding one ConnectLifeApi session, reused across
Flask requests so we don't re-login on every click.

Also implements the "timer" (auto on/off after N minutes) here, because the
reverse-engineered ConnectLife API has no confirmed timer property or endpoint
(the library mappings and GitHub issues were checked). So timers only run while
this app is running; they are not stored in the cloud like the official app's timers.
"""

import asyncio
import datetime as dt
import os
import threading
from typing import Any, Coroutine

from dotenv import load_dotenv

from connectlife.api import ConnectLifeApi

load_dotenv()

_loop = asyncio.new_event_loop()
_thread = threading.Thread(target=_loop.run_forever, daemon=True)
_thread.start()

_api = ConnectLifeApi(
    os.environ["CONNECTLIFE_EMAIL"],
    os.environ["CONNECTLIFE_PASSWORD"],
)

# puid -> {"fire_at": datetime, "action": "on"|"off", "future": concurrent.futures.Future}
_timers: dict[str, dict[str, Any]] = {}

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
    async with _api_lock:
        await _api.update_appliance(puid, {"t_power": "1" if turn_on else "0"})
    _timers.pop(puid, None)


def _timer_payload(fire_at_utc: dt.datetime, fire_at_local: dt.datetime, action: str) -> dict[str, Any]:
    return {
        "fire_at": fire_at_utc.isoformat(timespec="seconds"),
        # The HH:MM clock time is computed HERE (this PC's local clock), not in the
        # browser: privacy browsers (LibreWolf, Firefox resistFingerprinting, etc.)
        # deliberately spoof the JS timezone to UTC, so client-side getHours() cannot
        # be trusted for an absolute time. A countdown (client-side, ms difference)
        # is safe because both ends are spoofed the same way.
        "fire_at_local": fire_at_local.strftime("%H:%M"),
        "action": action,
    }


def schedule_power(puid: str, minutes: float, turn_on: bool) -> dict[str, Any]:
    """Schedule an auto on/off after `minutes` minutes. Replaces an existing timer if there is one."""
    cancel_timer(puid)
    delay_seconds = minutes * 60
    future = asyncio.run_coroutine_threadsafe(_timer_job(puid, delay_seconds, turn_on), _loop)
    delta = dt.timedelta(seconds=delay_seconds)
    fire_at_utc = dt.datetime.now(dt.UTC) + delta
    fire_at_local = dt.datetime.now() + delta
    action = "on" if turn_on else "off"
    entry = {"fire_at": fire_at_utc, "fire_at_local": fire_at_local, "action": action, "future": future}
    _timers[puid] = entry
    return _timer_payload(fire_at_utc, fire_at_local, action)


def cancel_timer(puid: str) -> bool:
    entry = _timers.pop(puid, None)
    if entry is None:
        return False
    entry["future"].cancel()
    return True


def get_timer(puid: str) -> dict[str, Any] | None:
    entry = _timers.get(puid)
    if entry is None:
        return None
    return _timer_payload(entry["fire_at"], entry["fire_at_local"], entry["action"])
