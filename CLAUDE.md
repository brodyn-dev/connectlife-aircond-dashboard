# ConnectLife — kawal aircond Hisense dari PC

**WAJIB: baca bahagian atas [PROGRESS.md](PROGRESS.md) (Status semasa + Keputusan tetap + Isu terbuka) dulu sebelum mula kerja, dan update dia lepas keputusan/pembetulan penting.**

## 1. Apa projek ni

Dashboard web tempatan untuk monitor, kawal dan rekod penggunaan aircond Hisense (2 unit: "Office" & "Living room") dari PC dan fon, guna reverse-engineered ConnectLife cloud API. **Status: siap & berfungsi**, auto-start bila PC on.

## 2. Struktur projek

- `app.py` — Flask, dihidang oleh Waitress (12 thread tetap; jangan balik ke `app.run`, ia beku 2026-12-29). Port diambil dulu sebelum timer/logger supaya salinan kedua terus keluar. Routes: `/api/devices`, `/api/devices/<puid>/set`, `/api/devices/<puid>/timer`, `/api/options`, `/api/usage` (`?month=YYYY-MM` / `?year=YYYY` / `?days=N`), `/api/day` (`?date=YYYY-MM-DD`, default hari ini), `/api/tariff` (GET/POST), plus `/`, `/manifest.webmanifest`, `/sw.js`. Mapping raw property <-> label ada di sini.
- `cl_client.py` — background asyncio loop + 1 `ConnectLifeApi` session dikongsi (reuse token), logic timer (auto on/off **local**, bukan cloud-side; disimpan di `timers.json`, dipulihkan oleh `restore_timers()`), `asyncio.Lock` elak race condition.
- `usage_log.py` — logger SQLite (`usage.db`, gitignored, dalam `%LOCALAPPDATA%\ConnectLife`): sampel tiap 60s; `summary()` kira jam buka, purata suhu bilik/sasaran (semasa ON) dan anggaran kWh per hari (request `month` juga pulangkan `hours` untuk heatmap dan `longest_run` untuk kad Bill watch); `day()` beri satu hari terperinci (bucket 5 minit, sesi ON). Jurang >150s tak dikira. Semua dikira server-side.
- `static/index.html` — dashboard satu fail (HTML+CSS+JS): tab Control | Usage. Control: kad unit (fon) + panel; Usage: Day | Month | Year + tarikh, semua unit dipapar (pautan lama `#day` dialihkan ke Usage > Day). Month ada Bill watch; butiran dilipat. Sheet Timer/More/Rate. Gaya Delivo (gelap + aksen kuning), font Hanken Grotesk (`static/fonts/`).
- `static/manifest.webmanifest`, `static/sw.js`, `static/icons/` — PWA (SW hanya cache font/ikon).
- `control.py` / `list_devices.py` — skrip CLI ringkas untuk debug, bukan interface utama.
- `run_dashboard.bat` / `start_dashboard_silent.vbs` / `stop_dashboard.bat` — auto-start (shortcut ke `.vbs` dalam Startup folder Windows; `.vbs` kira path sendiri) dan stop/start manual.
- `.env` (gitignored) — credential ConnectLife (kata laluan native, BUKAN Google SSO). `tariff.json`, `usage.db` — data pengguna, gitignored.
- `docs/PROGRESS-ARCHIVE.md` — entri PROGRESS lama (2026-11-26).
- `watchdog.ps1` / `install_watchdog.ps1` — scheduled task "ConnectLife Watchdog" (log masuk + tiap 2 minit): minta satu fail statik melalui HTTP; kalau tiada jawapan (mati **atau beku**), hentikan proses dashboard lama dan hidupkan yang baru, dan hidupkan tunnel Cloudflare kalau `aircond.yml` wujud. `install_watchdog.ps1 -Remove` untuk buang. Untuk henti manual, disable task dulu atau watchdog hidupkan balik.

**Run manual:** `venv\Scripts\python.exe app.py`, buka `http://localhost:5000`. **Data runtime (`usage.db`, `dashboard.log`) duduk di `%LOCALAPPDATA%\ConnectLife\`, BUKAN dalam folder projek** (OneDrive tak boleh sync SQLite yang terbuka). Override dengan env `CONNECTLIFE_DATA_DIR`. Selepas ubah `app.py`/`usage_log.py`, restart (hentikan `pythonw` yang jalankan `app.py`, jalankan `start_dashboard_silent.vbs`). `index.html` dihantar tanpa cache, tak perlu restart.

**Akses fon:** PWA melalui Cloudflare Tunnel + Access (utama) atau Tailscale Serve (`tailscale serve --bg 5000`, tailnet sahaja).

## 3. Peraturan tetap

- **Jangan "clone" app ConnectLife dari awal.** Reuse library komuniti (`oyvindwe/connectlife`); jangan reinvent reverse-engineering auth.
- **API tak rasmi.** Boleh break/block bila-bila. Jangan promise reliability tinggi.
- **Credential ConnectLife hanya dalam `.env`** (gitignored). Tiada IC/akaun/kata laluan dalam fail yang di-commit.
- **Server kekal bind `127.0.0.1`.** Tiada login pada dashboard, jadi jangan bind `0.0.0.0`. Akses jauh hanya melalui Tailscale atau Cloudflare Tunnel **dengan Cloudflare Access** (`aircond.example.com`, satu emel dibenarkan); jangan sekali-kali buang login tu atau guna Funnel. Config tunnel di `%USERPROFILE%\.cloudflared\aircond.yml` (di luar repo; token/credential jangan commit).
- **Jangan run `tailscale cert` dalam folder projek** (OneDrive sync kunci peribadi).
- **Jam timer (HH:MM) dikira server-side** (`fire_at_local`). Browser privasi spoof timezone JS ke UTC, jadi jangan kira jam mutlak di klien.
- **Paras Usage: Year bercakap bulan, Month bercakap hari, Day bercakap jam/sesi.** Statistik, label dan jadual setiap range mesti ikut parasnya sendiri (Year: "Months used"; Month: "Days used"). Turun guna "Open month/day"; naik guna butang Month/Year, yang bawa bucket asal sebagai pilihan.
- **Tanya user dulu sebelum pilih reka bentuk navigasi/struktur UI** (tab baru, susun atur). Jangan putuskan sendiri.
- **Jangan reka nombor.** Kadar tarif, spesifikasi unit dan anggaran kWh mesti ada sumber; tandakan anggaran sebagai anggaran ("est." / "rough").
- **UI ringkas.** Kurangkan filter dan klik; jawapan dulu, butiran dilipat. Jangan tambah benda tanpa fikir apa yang boleh dibuang.
- **UI Inggeris.** Susun atur: satu skrin tanpa scroll panjang; hierarki konsisten (tajuk halaman lebih besar daripada tajuk panel); lebar elemen sepadan.
- **Design:** lulus `node ~/.claude/skills/hallmark/scripts/sloplint.mjs static/index.html --genre modern-minimal --scope app` (0 FAIL/REFLEX/WARN); ikut `web-launch-checklist` (kontras, fokus, empty/error state). Uji pada 390px (fon) dan desktop selepas ubah UI.
- **Git:** repo ini PUBLIC. Tulis mesej commit dalam **English** (ringkas, imperatif). Email repo-local noreply GitHub (privacy). Commit/push hanya bila user minta, atau pada tamat sesi. Jangan `push --force` / `--no-verify`.
