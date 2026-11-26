# ConnectLife — kawal aircond Hisense dari PC

**WAJIB: baca [PROGRESS.md](PROGRESS.md) dulu sebelum mula kerja, dan update dia lepas keputusan/pembetulan penting.**

## Apa projek ni

Dashboard web tempatan untuk monitor & control aircond Hisense (2 unit: "Office" & "Living room") dari PC, guna reverse-engineered ConnectLife cloud API. **Status: siap & berfungsi**, auto-start bila PC on.

## Struktur projek (quick reference)

- `app.py` — Flask server (routes `/api/devices`, `/api/devices/<puid>/set`, `/api/devices/<puid>/timer`, `/api/options`). Logic mapping raw property ↔ label mesra manusia ada di sini.
- `cl_client.py` — background asyncio loop + 1 `ConnectLifeApi` session dikongsi semua request (reuse token), + logic timer (auto on/off local, bukan cloud-side) + `asyncio.Lock` untuk elak race condition concurrent call.
- `static/index.html` — single-file dashboard (HTML+CSS+JS), ikut design skill Hallmark (scope "app screen"), palette happyhues.co #8 (cream/charcoal/teal/coral).
- `control.py` / `list_devices.py` — script CLI ringkas (test/debug manual), bukan main interface — dashboard (`app.py`) yang main interface sekarang.
- `run_dashboard.bat` / `start_dashboard_silent.vbs` / `stop_dashboard.bat` — auto-start (copy `start_dashboard_silent.vbs` dalam Windows Startup folder) & manual stop/start.
- `.env` (gitignored) — credential ConnectLife (akaun asal, native password set via "Forgot Password" flow — BUKAN password Google SSO).

**Cara run manual (kalau auto-start tak jalan/nak debug):** `venv\Scripts\python.exe app.py`, buka `http://localhost:5000`. Log ada di `dashboard.log`.

## Peraturan tetap projek ni

- **Jangan "clone" app ConnectLife dari awal.** Reuse community library yang dah reverse-engineer API (contoh `oyvindwe/connectlife`) — jangan reinvent reverse-engineering traffic/auth flow sendiri melainkan semua library sedia ada confirm tak jalan.
- **Ni unofficial/reverse-engineered API** — sentiasa anggap ia boleh break/block bila-bila oleh Hisense. Jangan promise reliability tinggi kat user.
- **Jangan letak credential ConnectLife (email/password akaun Hisense) terus dalam code.** Guna `.env` / config file yang di-gitignore.
- Confirm model AC + model WiFi module (AEH-W4xx) sebelum pilih approach — local-LAN-ish (`kfirel/AirCon`, terhad model AEH-W4B1/W4E1) vs cloud-API-reverse-engineered (`oyvindwe/connectlife`).
