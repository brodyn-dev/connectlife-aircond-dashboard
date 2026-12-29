# Aircond Dashboard

A small local web app to monitor, control and log usage of Hisense air conditioners that use the ConnectLife app. It runs on your own PC, works on a phone as an installable app, and keeps a daily record of how long each unit was on.

| Control | Usage: Day | Usage: Month |
|---|---|---|
| ![Control tab: two units with temperature, mode, fan speed, Eco, Quiet, Turbo, Timer](docs/screenshots/control-desktop.png) | ![Usage tab, Day range: time on and estimated cost for each unit, then temperature over 24 hours and its on-sessions](docs/screenshots/day-desktop.png) | ![Usage tab, Month range: the Bill watch estimate, whole-house totals and heatmap, then hours on per day for each unit](docs/screenshots/usage-desktop.png) |

On a phone, each unit has its own card with its state and power button:

<img src="docs/screenshots/control-phone.png" width="300" alt="Phone view of the Control tab: a card for each unit with a power button, then the selected unit's controls">

All screenshots use **generated sample data**, not real devices or usage. (Real usage stays on your own machine.)

> **Unofficial.** This project is not affiliated with or endorsed by Hisense or ConnectLife. It talks to the ConnectLife cloud through the community library [`connectlife`](https://github.com/oyvindwe/connectlife), which is reverse-engineered and can stop working at any time.

## Features

- **Control** each unit: power, target temperature, mode, fan speed, Eco, Quiet, Turbo, swing, sleep and more, mapped from the unit's own properties.
- **All off** switches off every unit that is online and running.
- **Timer** to turn a unit on or off after a delay or at a clock time. Timers run in this app, not in the cloud, so the PC must stay on. They are saved to disk and survive a restart of the app.
- **Bill watch** (Month view): what a full month costs at the pace of the fully recorded days, the share of your last bill (you enter its kWh), and the longest run. These are upper-bound estimates, not meter readings.
- **Usage log**: the status of every unit is sampled once a minute into a local SQLite file. Browse a single **day** (5-minute detail: room versus target temperature, when the unit was on, and each on-session), a **month** (hours on per day) or a **year** (hours on per month), and drill down from year to month to day. Each level also charts the average room and target temperature while the unit was on. The month view also totals all units and shows a day-by-hour heatmap of when each one was on.
- **Energy and cost estimates**, clearly labelled as estimates. Units that report voltage and current get an upper-bound kWh figure; a unit that reports none gets a rough figure scaled from the other unit's nameplate power. The electricity rate is editable.
- **Phone friendly**: a PWA you can add to the home screen, reachable from your phone over [Tailscale](https://tailscale.com) without opening any port to the internet.
- Dark UI with a single accent colour, one screen per task, keyboard and touch friendly.

## Requirements

- Windows (the auto-start scripts are Windows-specific; the app itself is plain Python and Flask)
- Python 3.14 (developed and tested on it)
- A ConnectLife account with the air conditioners already added in the official app

## Quick start

```powershell
git clone https://github.com/brodyn-dev/connectlife-aircond-dashboard.git
cd connectlife-aircond-dashboard
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env      # then edit .env with your ConnectLife email and password
venv\Scripts\python.exe app.py
```

Open <http://127.0.0.1:5000>.

### Run in the background and on login

`run_dashboard.bat` starts the app without a console window and appends output to `dashboard.log` in `%LOCALAPPDATA%\ConnectLife`. `start_dashboard_silent.vbs` launches that bat silently. Put a **shortcut** to the `.vbs` in your Startup folder (`Win+R`, then `shell:startup`) to start the dashboard when you log in. `stop_dashboard.bat` stops it.

### Use it from your phone

1. Install Tailscale on the PC and the phone and sign in to the same tailnet.
2. On the PC run `tailscale serve --bg 5000`.
3. Keep Tailscale on, open the HTTPS address it prints, and use the browser's "Add to Home screen".

The PC must be on and logged in for the phone to reach it.

## Configuration

| What | Where |
|---|---|
| ConnectLife email and password | `.env` (never committed) |
| Electricity rate (sen/kWh) | Usage tab, tap the rate. Saved in `tariff.json`; the default is the base Peninsular Malaysia domestic tariff and excludes surcharges and taxes |
| Nameplate power per model, for the rough estimate | `NAMEPLATE_W` in `static/index.html`, keyed by the unit's feature code |

## How it works

```
browser / phone  ->  Flask app (127.0.0.1:5000)  ->  ConnectLife cloud  ->  air conditioner
                          |
                          +-- usage.db (SQLite, one sample per minute, in %LOCALAPPDATA%\ConnectLife)
```

| File | Role |
|---|---|
| `app.py` | Flask routes and the mapping between raw device properties and readable controls |
| `cl_client.py` | One shared, locked ConnectLife session on a background event loop, plus the local timers |
| `usage_log.py` | Sampler and summaries: hours on and average temperatures per day, estimated kWh, and the 5-minute detail of a single day |
| `static/index.html` | The whole front end (HTML, CSS, JS) |
| `static/sw.js`, `static/manifest.webmanifest` | PWA shell. The service worker caches only fonts and icons, never live status |
| `control.py`, `list_devices.py` | Small command-line helpers for debugging |

API routes: `GET /api/devices`, `POST /api/devices/<puid>/set`, `POST /api/devices/<puid>/timer`, `GET /api/options`, `GET /api/usage` (`?month=YYYY-MM`, `?year=YYYY` or `?days=N`), `GET /api/day` (`?date=YYYY-MM-DD`, default today), `GET` and `POST /api/tariff`.

## Security notes

- The server binds to `127.0.0.1` only and has **no login**. Do not change it to `0.0.0.0`. For remote access use a private network such as Tailscale.
- Credentials live only in `.env`, which is gitignored. `usage.db` and `tariff.json` are local data and also gitignored. The database lives in `%LOCALAPPDATA%\ConnectLife` (override with the `CONNECTLIFE_DATA_DIR` environment variable) rather than in the project folder: a cloud-sync client such as OneDrive cannot sync a SQLite file that is open, so keep it out of synced folders and back it up yourself if you care about the history.
- Do not run `tailscale cert` inside a cloud-synced project folder: it writes a private key next to the code.

## Limitations

- The ConnectLife API is unofficial and may change or be blocked without notice.
- Usage is recorded only while the app is running and the unit is online. Time when the PC is off is shown as no data, never as off.
- Sampling is once a minute, so an on and off inside one minute can be missed.
- Room temperature is the unit's own built-in sensor, not a calibrated thermometer. Temperature averages cover only the time the unit was on; the day view also shows the room temperature while it is off.
- Energy figures are estimates, not meter readings: voltage times current without a power factor is an upper bound, and the rough figure for a unit with no electrical data can be off by a wide margin. Use them to compare days, not to check a bill.
- Timers stop if the PC sleeps or the app is closed.

## License

[MIT](LICENSE). Use it, copy it, change it. Third-party notices are in [NOTICE.md](NOTICE.md).

## Acknowledgements

Built on [`oyvindwe/connectlife`](https://github.com/oyvindwe/connectlife) and [Flask](https://flask.palletsprojects.com), served by [Waitress](https://github.com/Pylons/waitress). Typeface: Hanken Grotesk (SIL OFL 1.1).
