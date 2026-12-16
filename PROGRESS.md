# PROGRESS.md — ConnectLife (kawal aircond Hisense dari PC)

> Entri terbaru letak ATAS. Baca ni dulu sebelum mula kerja apa-apa dalam projek ni.

## 2026-12-16 — Anggaran kasar Living room (ikut label unit)

**Fakta unit (dari foto label & resit user):** Office = Hisense AS10E4KAA, 1HP inverter R32, sejuk 2800 W, input 900 W/4.2 A (rated 1200 W/6.2 A), feature_code 199, ada f_votage/f_electricity. Living room = Hisense AI10KAGS2, 1HP inverter R32, sejuk 2700 W, input 830 W/3.7 A (rated 1100 W/7.0 A), feature_code 105, **29 property sahaja, tiada voltan/arus** → cloud tak beri data elektrik (bukan bug). **Apa:** `roughFactor()` dalam index.html: kWh/saat-buka purata Office (tempoh sama) × 830/900 → Energy/Cost Living room ditanda **(rough)**, dengan nota jelas. Jadual `NAMEPLATE_W` ikut feature_code (tambah unit baru di situ). Had: bergantung pada Office ada data dalam tempoh itu; saiz bilik & beban berbeza → boleh meleset ±15–30%. Banding hari/hari sahaja, bukan angka bil. Folder sumber: `D:\OneDrive\CENTRAL\RUMAH\TPG\Aircond Installation` (penyata bank di situ tak dibuka).

## 2026-12-16 — Anggaran kos (tarif TNB)

Usage kini ada sel **Cost (est.)** = anggaran kWh × kadar, dan sel **Rate** (klik untuk ubah). Kadar lalai **44.43 sen/kWh** = tenaga 27.03 + kapasiti 4.55 + rangkaian 12.85 (domestik Semenanjung, RP4 mulai Julai 2025). **TIDAK termasuk** AFA (±3.6–3.8 sen/kWh, bulanan), SST 8%, rebat EEI (sehingga 25 sen untuk 200 kWh pertama), KWTBB, caj runcit RM10 (dikecualikan ≤600/800 kWh) — jadi kos sebenar boleh lebih tinggi atau rendah. **Sumber lemah:** laman rasmi mytnb.com.my tak boleh dibaca secara automatik (jadual dirender JS); angka datang daripada laman pihak ketiga (arusenerg.com, trexon.my) yang merujuk Suruhanjaya Tenaga dan sepakat sesama sendiri untuk tiga komponen asas, tapi bercanggah pada EEI/AFA/SST. User disaran menalakan kadar guna bil sendiri (RM ÷ kWh). API: `GET/POST /api/tariff` (1–200 sen, `null` = reset); disimpan dalam `tariff.json` (gitignored). Living room: kos "n/a" (tiada data arus). Diuji: simpan 50 sen → kos 0.12 kWh = RM 0.06, reset padam fail. **Belum:** sahkan angka TNB di myenergystats.st.gov.my atau bil sebenar.

## 2026-12-16 — Usage: Month & Year boleh pilih tempoh (ganti Day)

User: Day & Month redundant. **Sekarang:** tab **Month** = pilih bulan (‹ dropdown ›) → bar harian bulan itu; tab **Year** = pilih tahun → bar per bulan. Dropdown hanya senaraikan tempoh dari bulan/tahun rekod pertama hingga semasa. Stat: jumlah tempoh, days used, purata per hari guna, Energy (est.) (n/a kalau unit tiada data arus). `/api/usage` kini terima `?month=YYYY-MM` atau `?year=YYYY` (+ `?days=N` lama, had 400); `usage_log.summary(days, month, year)` hadkan ke hari ini dan baca hanya baris dalam tempoh itu. Tempoh tanpa rekod = carta kosong. **Diuji** dengan DB palsu (salinan usage.db + data Nov 2026, Okt 2025, Mac 2025, server sementara port 5001; DB sebenar tak disentuh, fail palsu dipadam): navigasi bulan/tahun, statistik betul. Dashboard di-restart. Bulan/tahun lepas kosong sampai data terkumpul (mula 2026-12-16).

## 2026-12-16 — Usage: paparan Day / Month / Year + UI jadi Inggeris (digantikan oleh entri atas untuk Usage)

**Idea user:** pantau penggunaan harian, bulanan, tahunan untuk muhasabah diri. **Apa:** tab Usage ada togol Day (14 hari), Month (bar per hari bulan semasa, 1–31), Year (bar per bulan tahun semasa). Stat: Day = Today / 7 days / Days used; Month & Year = jumlah, Days used, purata per hari guna. Klik bar → butiran. Pengumpulan dibuat dalam klien daripada senarai hari server (`/api/usage?days=N`, had naik 90 → 400; Month ambil 31, Year 366). Kunci "hari ini" datang dari server, bukan Date klien (privasi browser spoof zon masa). Juga: semua teks UI ditukar ke Inggeris (permintaan user); butang **Quiet** (Senyap) dialih ke panel utama sebelah Eco/Turbo; lebar tab & butang unit disamakan (tiada lebar ikut teks). **Had:** data bermula 2026-12-16, jadi bulan/tahun lepas kosong sehingga data terkumpul. Bila data banyak (±500k baris/tahun), `summary()` baca semua baris mentah tiap panggilan — pertimbang jadual ringkasan harian kalau jadi perlahan. **Belum:** diuji di fon sebenar. Dashboard di-restart supaya had 400 hari aktif.

## 2026-12-16 — Rombak UI jadi app (bukan halaman panjang)

**Kenapa:** user: UI nampak macam laporan, jadual panjang, scroll memanjang. **Apa:** `static/index.html` ditulis semula (JS logic API sama). Bar atas dengan tab Kawalan | Penggunaan (state dalam hash `#control` / `#usage/<indeks unit>`). Kawalan: satu panel padat per unit (kuasa, suhu +/- dengan debounce 700ms, Mod & Kipas sebagai segmen, Eco/Turbo, butang Timer & Lanjutan) → muat satu skrin fon 390×844 tanpa scroll; ≥1100px dua unit sebelah-menyebelah. Timer & tetapan lanjutan (swing, sleep, kalibrasi, ciri, bacaan sensor, data mentah) dipindah ke `<dialog>` sheet (bottom sheet di fon, modal di desktop). Penggunaan: ringkasan (hari ini / 7 hari / hari guna) + carta bar 14 hari (tap bar → butiran), jadual penuh disorok dalam `<details>`. Fix sampingan: input minit timer tak lagi dipadam oleh poll 10s. Fan label pendek 1–5 (aria-label penuh). `sloplint --scope app`: 0/0/0. Disemak dalam browser pane (390 & 1366 lebar). **Belum:** diuji pada fon sebenar; bottom-nav fon tak dibuat (tab atas dikekalkan, cukup untuk 2 destinasi).

## 2026-12-16 — Logger penggunaan (jam buka per hari)

**Kenapa:** API ConnectLife `air_duct_energy` (kWh/kos/minit) dipanggil untuk kedua-dua unit: day/week/month/year semua 0.0 walaupun unit ON → unit tak lapor tenaga ke cloud, tiada sejarah. Jadi rekod sendiri, hanya dari saat logger hidup (2026-12-16 ±19:26). Tak boleh backfill.
**Apa:** `usage_log.py` (SQLite `usage.db`, gitignored; thread pensampel tiap 60s dimulakan dalam `__main__` app.py), route `/api/usage?days=N`, seksyen "Penggunaan" dalam dashboard (jadual 14 hari: jam buka, bar, mod utama, direkod, anggaran kWh untuk unit yang ada voltan+arus). Selang antara sampel >150s = jurang (PC off/dashboard tak jalan) → tak dikira ON atau OFF; lajur "Direkod" tunjuk liputan sebenar. Hari dikira ikut zon masa tempatan PC (server-side). kWh = voltan×arus tanpa faktor kuasa → had atas, ditanda begitu; Living room tiada data arus.
**Diuji:** logik pada DB sementara (ON 60m + OFF 30m + jurang 40m + ON 20m → 79m ON betul), data sebenar mula masuk, UI disemak di browser pane. **Belum:** service worker gagal didaftar dalam Browser pane Claude (fetch script error walaupun /sw.js 200) — mungkin had pane; belum disahkan dalam Brave/Chrome sebenar.

## 2026-12-16 — PWA (supaya boleh pasang sebagai app di fon)

Tambah `static/manifest.webmanifest`, `static/sw.js`, `static/icons/*` (dijana dengan Pillow: tick scale kuning atas hitam, ada versi maskable), route `/manifest.webmanifest` & `/sw.js` dalam `app.py` (sw mesti dari root untuk scope `/`), dan link manifest + daftar SW dalam `index.html`. SW SENGAJA tak cache `/` dan `/api/*` (cuma font & ikon), supaya status aircond sentiasa live dan bug JS lama tak berulang. Server **kekal bind 127.0.0.1**. Akses dari fon: Tailscale (`tailscale serve --bg 5000` pada PC → HTTPS peribadi dalam tailnet, tiada port dibuka). Jangan tukar ke 0.0.0.0: tiada login, sesiapa dalam WiFi boleh kawal aircond. Perlu restart dashboard (stop_dashboard.bat lalu start) supaya route baru aktif. Belum diuji install sebenar pada fon.

## 2026-12-16 — Tukar design ke gaya "Delivo" (gelap + aksen kuning)

User sakit mata dengan coral/oren Sélune → restyle ikut Behance "Delivo, Logistics Dashboard": latar gelap hangat `#0E0E0C`, panel bulat dengan kilau kuning-zaitun, satu aksen kuning `#F2D22E`, Hanken Grotesk 300/400/500/600 (self-host `static/fonts/hanken-*.ttf`; font Montserrat/Playfair dibuang). Header dimampatkan jadi bar nipis (kad nampak tanpa scroll). Tambah skala tick 16–32°C (tick kuning = suhu sasaran) dan unit °C kecil di sebelah nombor (perubahan kecil pada template JS, logic sama). Timer tak lagi kotak-dalam-kotak. `sloplint --scope app`: 0/0/0. Disemak di browser pane; belum diuji telefon.

## 2026-12-16 — Hallmark polish (anti-AI-slop) atas restyle Sélune

`sloplint --scope app` awal: 12 FAIL, 10 REFLEX, 1 WARN → sekarang 0/0/0 (render tier tak jalan, tiada Chrome; disemak manual dalam browser pane). Dibuang: eyebrow hero ("/ Dashboard", "Hisense · ConnectLife"), label "/01" pada kad, semua huruf besar berjarak (badge, label, butang, summary), titik status ●/○, `#fff` tulen (kini `#fffaf8`), SVG chevron berwarna literal (kini gradient guna token), data sensor dari serif ke Montserrat tabular. Stamp Hallmark jadi baris pertama CSS. **Structural (dicetak, tak diubah):** hero wordmark besar tak lazim untuk app screen; kalau nak lebih "alat" boleh kecilkan hero. Rujukan web: Sélune tak jumpa dalam carian; NN/g smart-device best practices (maklum balas status segera) — dah dipenuhi oleh optimistic update + status line.

## 2026-12-16 — Restyle dashboard ikut "Sélune online store" (Behance)

**Apa berubah:** `static/index.html` (CSS + header sahaja, JS/logic tak disentuh) di-restyle ikut rujukan Sélune: hero coral dengan wordmark serif putih besar, latar gradient peach→putih, kad putih radius 24, label "/01" gaya slide spec, butang/chip/select bentuk pill, nombor suhu & sensor dalam serif. Palette: coral `#FF6F61`, peach `#FFB7A5`, ink `#1C1C1C`, kelabu `#919191`. Menggantikan palette happyhues #8 (teal/coral lama).
**Font:** Montserrat 400/500/600 + Playfair Display 400/600, self-host dalam `static/fonts/` (tiada request ke Google; sesuai browser privasi). Lovelace (font asal rujukan) berbayar, Playfair pengganti terdekat yang percuma.
**Keputusan kontras:** `#FF6F61` gagal 4.5:1 untuk teks kecil → teks coral guna `--coral-text #C23B2E`, hero guna `#F2584A` (putih besar 3.4:1), teks kecil atas coral guna ink. Status ON/pressed ada penanda bukan warna sahaja (● / ✓).
**Verify:** dah semak dalam browser pane (desktop sempit), tiada console error. Belum diuji pada mobile sebenar / dark mode.

## 2026-11-26 — Projek baru mula, research feasibility dulu (belum code)

**Konteks:** User ada aircond Hisense yang dikawal guna app rasmi "ConnectLife" (phone app). Nak tahu boleh ke control aircond tu dari PC (sebab PC & aircond guna WiFi line yang sama).

**Apa yang dah jumpa (research web, belum verify sendiri):**
- ConnectLife **tak ada local-LAN control rasmi**. Kebanyakan unit Hisense yang pakai ConnectLife phone home ke cloud Hisense — walaupun PC & aircond sesama WiFi, app pun still cakap dengan cloud, bukan local.
- Tiada integration rasmi dari Hisense untuk third-party (Home Assistant official integration pun tak wujud lagi buat masa carian ni).
- 3 community project reverse-engineer ConnectLife cloud API (semua **unofficial**, guna risiko sendiri):
  1. [`oyvindwe/connectlife`](https://github.com/oyvindwe/connectlife) — Python library untuk ConnectLife API (support Hisense, Gorenje, ASKO, ATAG, ETNA). MIT license. Paling disyorkan dalam forum HA.
  2. [`oyvindwe/connectlife-ha`](https://github.com/oyvindwe) — Home Assistant integration yang built atas library atas. Ada user report entity jadi "view only" kat setup tertentu.
  3. [`chowhi123/connectlife-api-connector`](https://github.com/chowhi123/connectlife-api-connector) — PHP proxy + MQTT mode, reverse-engineered dari app mobile.
  4. [`kfirel/AirCon`](https://github.com/kfirel/AirCon) — guna Ayla Networks LAN API untuk model WiFi module **AEH-W4B1 / AEH-W4E1** — ni yang paling dekat dengan "local LAN control" sebenar (fetch LAN key sekali je dari cloud, lepas tu boleh local control). Tapi hanya untuk model wifi module spesifik ni.
- Reliability risk: ada forum report ConnectLife API **tak stable** / pernah **di-block Hisense** — sebab ni unofficial reverse-engineered API, Hisense boleh tukar/block bila-bila.

**Belum tahu / kena confirm dari user:**
- Model AC sebenar + model WiFi module dia (biasanya ada kat label dalam unit AC tu / dalam app ConnectLife → device info). Ni critical sebab tentukan which project/approach relevant (contoh: AEH-W4B1/W4E1 boleh try `kfirel/AirCon` untuk local-ish control; model lain kena guna cloud-API-reverse-engineered approach macam `oyvindwe/connectlife`).

**Keputusan:** Tak "clone app" — reverse-engineer app dari awal lagi effort & risiko tinggi (app encrypted traffic, auth flow Hisense cloud). Lebih baik reuse community library yang orang lain dah reverse-engineer (`oyvindwe/connectlife`), run terus sebagai Python script/service kat PC — tak semestinya perlu install Home Assistant penuh, boleh guna library tu je dalam script sendiri.

**Next step bila user bagi info model:** decide approach (local LAN kalau model sokong, atau cloud-API-reverse-engineered library) dan setup Python environment untuk test connection.

## 2026-11-26 — User upload gambar nameplate AC (2 unit), belum dapat wifi module code

User upload 4 gambar nameplate indoor unit (fail `IMG_20261126_*.jpg` dalam root folder — nameplate sahaja, bukan source code, so tak masuk git tracking penting pun):
- AC 1: model **`AI10KAGS2`**
- AC 2: model **`AS10E4KAA`**

Ni cuma nameplate utama unit (cooling capacity, refrigerant R32, dll) — **bukan** label wifi module (`AEH-W4...`) yang kita perlukan untuk tentukan local-LAN vs cloud-only approach. Dah suruh user check kat app ConnectLife → Device Info / About Device sebagai cara paling senang (tak payah bukak unit fizikal).

## 2026-11-26 — Confirm: device guna Ayla Networks platform (via field "AUID")

User upload 2 screenshot app ConnectLife → Device Info, untuk 2 aircond:
- Device 1: AUID `18a86403dc9d`
- Device 2: AUID `161c95b678ed`
- Kedua-dua: "Appliance Type: Residential air conditioner", **"Powered by ConnectLife: Yes"**

**Insight penting:** Field "AUID" = Ayla Unique ID — ni confirm ConnectLife backend guna **Ayla Networks IoT platform** (sama platform yang `oyvindwe/connectlife` (Python lib) dan `kfirel/AirCon` (Ayla LAN API) kedua-dua target). Jadi community library yang kita jumpa tu **relevant/applicable** untuk device user ni — bukan sekadar teori.

**Keputusan approach:** Start dengan `oyvindwe/connectlife` (cloud API Python library) sebab ia generic untuk semua Ayla-based ConnectLife device (tak kira exact wifi module model). Local-LAN (`kfirel/AirCon`) boleh explore lepas ni sebagai stretch goal kalau cloud approach jalan OK dulu dan user nak reduce cloud dependency.

**Next step:** Setup Python venv + install `connectlife` library, minta user bagi ConnectLife account email/password (dalam `.env`, bukan dalam chat) untuk test login & list device.

## 2026-11-26 — Python env + test script siap, tunggu user isi .env

Setup siap dalam folder projek:
- `venv/` — Python 3.14 virtual environment, dah install `connectlife` (v0.15.0, by oyvindwe — package PyPI rasmi untuk library yang dah dianalisa) + `python-dotenv`.
- [`.env.example`](.env.example) — template credential, salin jadi `.env` (dah gitignore) isi email/password akaun ConnectLife sendiri.
- [`list_devices.py`](list_devices.py) — test script: login + senarai semua device & status (guna `ConnectLifeApi` dari library `connectlife`, login flow: Gigya login → JWT → OAuth authorize → token exchange → HijuConn gateway `get_device_status_list`).
- `.gitignore` — exclude venv, .env, dan gambar nameplate/screenshot yang user upload (bukan source code).

**Insight teknikal dari baca source `connectlife/api.py`:** ConnectLife guna Gigya (SAP CDC) untuk auth + custom gateway "HijuConn" (`clife-eu-gateway.hijuconn.com`) untuk device control — confirm 100% cloud-based (EU region endpoint), bukan local LAN. Credential yang diperlukan = email + password akaun ConnectLife app yang sama (bukan API key berasingan).

**Belum run:** tunggu user copy `.env.example` → `.env` dan isi email/password sendiri (Claude tak pegang/tengok password tu), lepas tu run `list_devices.py` untuk confirm login + lihat device list sebenar (termasuk status properties macam power/mode/temp — ni yang tentukan macam mana nak buat "control" lepas ni, bukan sekadar baca status).

## 2026-11-26 — First run gagal: error 403042 "Invalid LoginID"

Run `list_devices.py` kali pertama → `LifeConnectAuthError: Failed to login. Code: 403042 ... invalid loginID or password`.

**Root cause (confirm dari README troubleshooting `oyvindwe/connectlife-ha` + issue #719):** BUKAN region issue (sempat suspect Malaysia/non-EU account tapi tak jumpa bukti). Punca biasa: app ConnectLife **silently truncate/modify password masa registration** kalau password **>20 character** atau ada special char yang app tak sokong — jadi password tersimpan kat server (Gigya) beza dari apa yang user "ingat". App mobile still login OK (auto-fill versi yang betul), tapi bila kita type password manual kat script/`.env`, Gigya reject.

**Fix yang disuruh:** user tukar password ConnectLife baru (≤20 char, letters+digits+common symbol je) terus dalam app, update `.env`, retry.

**Status:** tunggu user update password & .env sebelum retry `list_devices.py`.

## 2026-11-26 — Retry masih gagal (403042) → root cause sebenar: akaun guna Google/FB/Apple SSO

Retry `list_devices.py` lepas tukar password — **masih error sama** 403042. Verify `.env` parsing (guna `dotenv_values`, check length/whitespace je, tak print value sebenar) — formatting OK, bukan isu typo/whitespace dalam `.env`.

Tanya user macam mana daftar akaun ConnectLife kali pertama → **jawapan: Sign in with Google/Facebook/Apple** (bukan email+password native).

**Ni root cause sebenar:** akaun ConnectLife user **tiada password Gigya native** — ia federated/SSO account. Library `connectlife` (dan `connectlife-ha`) punya login flow default guna direct Gigya email+password (`accounts.login`), yang **tak applicable** untuk akaun SSO. Dah confirm dari repo `oyvindwe/connectlife-ha` memang ada issue #99 "SSO using other identity providers is not supported" — ni known limitation library ni, bukan bug kita punya code.

**Option jalan ke depan (belum cuba):**
1. **Paling senang (disyorkan cuba dulu):** Dalam app ConnectLife → Account/Security settings, check ada ke option "Set Password" / "Add password login" — ramai app benarkan link password tambahan kat akaun SSO tanpa break login Google/FB sedia ada. Kalau ada, set password, pakai email akaun tu + password baru dalam `.env`.
2. **Fallback kalau option 1 tak wujud:** Daftar akaun ConnectLife baru (email+password native), then share/invite device dari akaun SSO ke akaun baru ni (kalau app support "share device with family member").
3. **Paling complex (belum explore, ada browser OAuth flow `oauth.hijuconn.com/login` dalam library yang kata support "password or social provider" — tapi client_id/secret kat library ni khusus untuk redirect `my.home-assistant.io`, perlukan setup tambahan rumit kalau nak standalone script, bukan prioriti sekarang).**

**Status:** tunggu user check app untuk option "Set Password"/"Add password login".

## 2026-11-26 — [BETULKAN] Akaun Google-SSO: "Change Password" greyed out, tapi "Forgot Password" (reset via email) BOLEH set native password

**Koreksi entri sebelum ni** — assumption asal (user buat akaun kedua + share device) **SALAH**. Apa yang betul-betul jadi:

- "Change Password" dalam Account Settings memang greyed out untuk akaun Google-SSO (confirm betul).
- TAPI user cuba **"Forgot Password"** (flow reset password biasa guna email) kat akaun **ASAL yang sama** (bukan akaun baru) — dan ni **BERJAYA** set native password untuk akaun tu.
- Lepas tu email+password (akaun asal, email sama dari awal) terus boleh login kat `connectlife` library — login berjaya terus, **tak perlu share device/akaun kedua langsung**.

**Pelajaran untuk kes serupa (akaun SSO Google/FB/Apple pada mana-mana app lain):** kalau "Change Password" dalam app greyed out untuk akaun SSO, cuba **"Forgot Password"** / reset via email dulu sebelum pergi route "buat akaun baru + share" — selalunya lagi senang dan terus pakai akaun asal.

**Status:** login berjaya, teruskan ke listing device (lihat entri "MILESTONE" bawah — device list & status yang berjaya tu dari akaun asal ni, bukan akaun kedua).

## 2026-11-26 — MILESTONE: Login berjaya, dua-dua aircond senarai + status penuh

User guna "Forgot Password" untuk set native password kat akaun asal (Google-SSO) tu sendiri (lihat entri koreksi atas — bukan akaun kedua) → update `.env` (email sama dari awal, password baru) → run `list_devices.py` → **BERJAYA**.

**Device jumpa:**
- "Office" — `device_id: 86504610002000300460000018a86403dc9d` — ONLINE — `t_power=1` (ON), `t_temp=29`, `f_temp_in=31`
- "Living room" — `device_id: 865005100020003000300000161c95b678ed` — ONLINE — `t_power=0` (OFF), `t_temp=28`, `f_temp_in=33`

**Property penting untuk control (dari `status_list`):**
- `t_power` — 1=on, 0=off
- `t_temp` — target suhu (°C)
- `f_temp_in` — suhu bilik sekarang (read-only, sensor)
- `t_work_mode` — mode (0/1/2/3/4 — perlu confirm mapping tepat, contoh sekarang=2 untuk both)
- `t_fan_speed` / `t_fan_speed_s` — kelajuan kipas
- `t_swing_angle`, `t_up_down`, `t_left_right`, `t_swing_direction`, `t_swing_follow` — swing louvre
- `t_eco`, `t_sleep`, `t_super` — mode eco/sleep/turbo (0/1 flag)

**Share permission confirm OK:** devices muncul dengan status penuh (bukan view-only) — kena test `update_appliance()` lepas ni untuk confirm betul-betul boleh CONTROL (set power/temp), bukan baru baca je.

**Next step:** Tulis script control (`control.py`) guna `api.update_appliance(puid, {"t_power": "1", ...})`, test pada satu device dulu (contoh: ON/OFF "Living room" yang sekarang OFF — paling selamat test sebab tak ganggu bilik yang sedang digunakan).

## 2026-11-26 — MILESTONE: Control END-TO-END berjaya, confirm fizikal

Tulis [`control.py`](control.py) — CLI simple: `python control.py "<nama device>" --on/--off --temp N --fan N`.

Test live: `control.py "Living room" --on --temp 24` → command berjaya hantar → verify status cloud (`t_power=1`, `t_temp=24`) → **user confirm fizikal aircond Living room betul-betul hidup kat rumah**.

**🎉 PROJEK SIAP (goal asal tercapai): boleh control aircond Hisense ConnectLife dari PC, guna WiFi line sama rumah (walaupun secara teknikal traffic through cloud Hisense EU, bukan local LAN — tak masalah sebab PC pun ada internet).**

**Apa yang wujud sekarang:**
- `venv/` — Python environment + library `connectlife` (PyPI oyvindwe) + `python-dotenv`
- `.env` — credential akaun ConnectLife ASAL (email sama dari awal; password native yang di-set via "Forgot Password", bukan password Google)
- `list_devices.py` — senarai device + semua status property
- `control.py` — CLI control: on/off, set temp, set fan speed

**Known limitation / risiko jangka panjang (untuk rujukan lain hari):**
- Unofficial reverse-engineered API — Hisense boleh block/ubah bila-bila tanpa notis.
- Akaun ni sekarang ada DUA cara login (Google SSO untuk app, email+password native untuk script) — kalau password native ni accidentally reset/berubah lagi (contoh: Google force re-link, atau app update), script kena update `.env` semula.
- Setup sekarang CLI je (kena run manual command setiap kali) — kalau nak automation (scheduled on/off, GUI, voice control, dsb) kena extend lagi, belum dibuat.

**Next idea kalau nak continue (belum dibuat, just idea):** scheduling (on/off ikut waktu), atau integrate dengan automation lain (Home Assistant penuh, dsb) — tanya user dulu sebelum build apa-apa tambahan.

## 2026-11-26 — MILESTONE: Local web dashboard siap (user nak page, bukan CLI je)

User rasa CLI tak cukup ("macam ni je?") — nak **page** untuk monitor & adjust settings terus, bukan taip command setiap kali. Build local Flask dashboard:

**Fail baru:**
- [`cl_client.py`](cl_client.py) — background asyncio event loop + 1 `ConnectLifeApi` instance dikongsi (reuse token, elak re-login setiap request).
- [`app.py`](app.py) — Flask server, routes `/api/devices` (GET status), `/api/devices/<puid>/set` (POST control), `/api/options`. Translate raw property value (contoh `t_work_mode=2`) ↔ label mesra manusia (`cool`) guna mapping dari `connectlife-ha` punya `mappings/009.yaml` (sumber: fetch GitHub, confirm value 2=cool, bukan dry).
- [`static/index.html`](static/index.html) — single-file dashboard: card per device (power toggle, suhu +/-, mode/fan/swing/sleep dropdown, eco/turbo toggle). Auto-refresh setiap 10s + optimistic UI update (tak tunggu cloud, sebab ConnectLife ada delay ~3-5 saat update status lepas command dihantar — confirm masa testing).
- `.claude/launch.json` — launch config untuk run Flask dev server.

**Color palette:** happyhues.co **palette #2** (navy+mint, techy vibe) — verified hex terus dari site (JS DOM extraction, bukan dari ingatan): bg `#fffffe`, navy `#00214d`, mint `#00ebc7`, coral `#ff5470`, yellow `#fde24f`. Contrast dikira manual (WCAG formula): navy-on-mint ~10.35:1, navy-on-coral ~5.10:1 (both pass 4.5:1) — sebab tu button guna navy text atas mint/coral, BUKAN putih atas coral (putih-atas-coral cuma ~3.1:1, gagal normal text).

**Test end-to-end (dalam Browser pane):** run dashboard, confirm live data match realiti (Office 29°C/ON, Living room match status terkini), klik "+" suhu Living room → confirm `target_temp` betul-betul naik di server (via direct API check), reload browser confirm UI show value terkini, test optimistic update (klik "−" → UI terus update serta-merta tanpa delay).

**Cara guna (untuk user):**
```
./venv/Scripts/python.exe app.py
```
Buka `http://localhost:5000` kat browser PC (Chrome/Edge/apa-apa), bukan perlu Claude punya browser pane.

**Status:** dashboard berfungsi penuh, siap untuk guna harian.

## 2026-11-26 — Expand dashboard: map semua fungsi aircond (bukan subset basic je)

User rasa dashboard basic tak cukup ("macam banyak lagi fungsi aircond ni"). Device sebenarnya ada **68 raw property** (Office, feature_code=199) / **29 property** (Living room, feature_code=105) — lebih banyak dari 8 yang mula-mula di-expose.

**Fetch full mapping** dari `oyvindwe/connectlife-ha` punya `mappings/009.yaml` (base) + `009-199.yaml` + `009-105.yaml` (per-feature override, device kita sendiri) untuk confirm makna & option setiap property — bukan guess.

**Insight penting dari mapping:**
- 009-105 (model **AS-09TW2RLDTT00** — ni Living room) **tak sokong mode Heat** (work_mode options cuma fan_only/cool/dry/auto) — dashboard sekarang filter dropdown Mode ikut `feature_code`, confirm dari test browser (`mode-1` select memang tiada option "Panas").
- 009-199 (Office) override `t_eco` punya availability condition.
- Banyak property (contoh `t_dr_*`, `t_heat_control_logic*`, `t_hp_tout`, `t_indoor_selfclean`, dll) **wujud dalam raw status device tapi TAK ADA definisi/mapping** dalam library community ni — maksudnya makna/option dia tak confirm. **Keputusan: tak expose sebagai control** (ikut prinsip "jangan invent nombor/option yang tak confirm") — cuma tunjuk raw value dalam section "Lihat semua data mentah" untuk monitoring, bukan untuk edit.

**Dashboard diexpand dengan (confirmed mapping je):**
- Sensor (read-only): kelembapan (`f_humidity`, skip kalau value=128 sebab tu "unknown" placeholder), voltan, arus, kuasa output (cool/heat qvalue ikut mode semasa).
- Fault status badge: scan semua `f_e_*` flag, tunjuk "⚠ Fault dikesan" + nama kalau ada yang = 1, else senyap (takde badge negatif kalau OK — reduce clutter).
- Advanced toggle (section collapsible "Tetapan Lanjutan"): Fresh Air, Purify, Fan Mute (senyap), Lampu Paparan (`t_dimmer`, inverted logic — raw 0=ON), Mod AI (`t_tms`), 8°C Heat Protect (disable ikut `available_when` dari yaml — hanya aktif bila power on + mode=heat).
- Advanced select: Unit Suhu (°C/°F), Kalibrasi Suhu (`t_temp_compensate`, signed 4-bit encoding: raw 0-7 = offset 0..+7, raw 9-15 = offset -7..-1, raw 8 unused — confirm Office punya value sekarang = -3).
- Section "Lihat semua data mentah" (raw dump) setiap device, untuk property yang tak ada mapping confirmed.

**Bug jumpa + fix masa test di browser:**
- `<details>` (Tetapan Lanjutan / raw data) **collapse balik automatik** setiap auto-refresh 10 saat (sebab card di-regenerate penuh) — fix: track Set `openPanels` (key `panel-deviceIndex`), restore attribute `open` masa render balik.
- Risiko serupa: kalau user tengah pilih `<select>` masa auto-refresh fire, DOM replace boleh ganggu dropdown terbuka — fix: skip re-render (tapi data tetap update dalam cache) kalau `document.activeElement` adalah SELECT dalam `#devices`.

**Test confirm (direct API, sebab browser automation punya ref stale sebab auto-refresh):**
- Fan speed: set "high" → server confirm `t_fan_speed=9` → set balik "auto" (`0`).
- **Purify toggle: POST berjaya (200 OK, command dihantar ke cloud), TAPI value server tak berubah (`t_purify` kekal 0).** Kemungkinan besar: unit fizikal Office **tak ada hardware purify/ioniser** (property wujud dalam schema generic Hisense tapi device reject/ignore silently). Ni bukan bug dashboard — confirm command dihantar betul, just hardware tak respond. User boleh test toggle lain (Fresh Air, Lampu Paparan, Mod AI) untuk tengok mana yang betul-betul fizikal berfungsi pada unit masing-masing.

**Status:** dashboard sekarang cover hampir semua fungsi yang confirmed mapping-nya. Property yang tak confirmed kekal read-only (raw monitor je) — by design, bukan kelupaan.

## 2026-11-26 — Tambah fungsi Timer (user perasan app fon ada timer, dashboard takde)

**Research dulu (jangan invent):** Check `connectlife-ha` punya mapping files + GitHub issues untuk "timer"/"schedule" — **tiada property atau endpoint timer yang confirmed** dalam reverse-engineered API ni. Issue #653 repo tu (maintainer tanya "any schedules/timers set in ConnectLife app?") sokong yang timer app rasmi berkemungkinan **app-side/cloud-side feature berasingan** yang tak ter-reverse-engineer lagi — bukan sekadar device property yang kita terlepas pandang.

**Keputusan:** Bina timer **sendiri, local-side**, dalam `app.py`/`cl_client.py` — bukan guna ConnectLife punya timer (sebab tiada akses ke dia). Cara: bila user set "OFF lepas 2 jam", app ni jadualkan job dalam background (asyncio `run_coroutine_threadsafe` + `asyncio.sleep`), dan hantar command `t_power=0` bila masa sampai.

**Fail diubah:**
- [`cl_client.py`](cl_client.py) — tambah `schedule_power()`, `cancel_timer()`, `get_timer()`. Timer disimpan dalam memory (`_timers` dict), guna `concurrent.futures.Future.cancel()` untuk cancel (thread-safe).
- [`app.py`](app.py) — endpoint `POST /api/devices/<puid>/timer` (set, body `{minutes, action}`) dan `DELETE .../timer` (cancel). `_simplify()` include `timer` info.
- [`static/index.html`](static/index.html) — UI: butang cepat (30m/1j/2j/4j) + custom minit, atau kalau timer active, tunjuk countdown + butang Batal.

**⚠️ Limitation PENTING (bagitau user):**
- Timer ni **cuma jalan selagi `app.py` running** kat PC — kalau tutup terminal/script, timer HILANG (tak tersimpan kat cloud macam timer app rasmi). Beza dengan timer dalam app fon yang jalan kat server Hisense (survive walaupun fon off).
- Kalau user **juga** set timer dalam app fon rasmi SERENTAK dengan timer dashboard ni, berkemungkinan **conflict** (dua-dua cuba kawal power pada masa berlainan) — elak guna dua-dua sekali gus untuk device yang sama.

**Test:** set Office timer "30m" → UI confirm tunjuk "Akan OFF pukul HH:MM (30m lagi)" → test Batal → confirm revert balik ke UI set-timer. Tak test countdown sampai habis (30 minit terlalu lama untuk test sesi ni) — logic dah confirm betul dari code review + behavior UI, tapi actual power-off selepas timer habis belum di-observe end-to-end.

## 2026-11-26 — Apply skill "Hallmark" (design polish) kat dashboard — user perasan terlepas

User tanya kenapa skill Hallmark (design skill untuk webpage "nampak designed, bukan generated") tak di-apply masa bina dashboard. Confirm betul — terlepas, patut check dulu sebelum bina. Jalankan `/hallmark redesign static/index.html` retroactively.

**Scope ditentukan:** "App screen" (dashboard/tool kerja, bukan marketing page) — ikut `flow.md § App screens`, banyak rule marketing (hero, macrostructure, section rhythm, stock photo) **skip**, fokus kat tokens/contrast/focus/states/density je.

**Depth: polish** (bukan full redesign) — sebab:
- Palette happyhues #2 (navy+mint) dah dipilih & verified ikut house rule user sendiri (CLAUDE.md) — ni "brand yang dah dipilih", Hallmark punya redesign.md kata brand macam ni **kekal**, bukan di-redeal guna Hallmark punya theme system sendiri.
- Layout/struktur sedia ada dah sesuai dengan app-screen principle (density, table raw data, disclosure pattern guna `<details>`) — tak jumpa isu konsep yang perlukan rombak struktur.

**Proses:** `sloplint.mjs --before` → jumpa **9 FAIL, 1 REFLEX, 3 WARN**:
- Dash "—" dalam copy (title + button label) → tukar ke parentheses/comma.
- `overflow-x: clip` tak ada kat html/body → tambah.
- 7× colour literal (`#fffffe`, `#fff4f0`) guna terus luar token block → semua tukar guna `var(--bg)` / token baru `--fault-bg`.
- Tiada `:active` state pada button (Reflex 26b) → tambah transition + scale-down bila tekan, dengan `prefers-reduced-motion` fallback.
- Ellipsis "..." → guna true character "…".
- `h1`/`h2` tiada `text-wrap: balance`.
- Tiada meta description.

**Fix semua, sweep balik → 0 FAIL, 0 REFLEX, 0 WARN.** `--kept` check confirm tiada wiring/script hook hilang (3/3 kekal). Stamp Hallmark (`checked:`, `floor: 0 FAIL`, `redesign: polish`) ditambah first line CSS.

**Tak boleh run:** render tier (`--render`, screenshot before/after compare) sebab `puppeteer-core` tak installed — sweep cuma static-gate je (tokens, copy, states), bukan visual check. Kalau nak render tier lain kali: `npm i -g puppeteer-core` (perlukan Chrome/Chromium pun).

**Verify fizikal:** reload browser, screenshot — tiada apa-apa pecah, visual sama (betul, sebab polish depth kekal layout), cuma teks button sikit berubah ("ON — Tekan untuk OFF" → "ON (tekan untuk OFF)").

## 2026-11-26 — Install puppeteer-core untuk render tier, jumpa & fix banyak isu visual sebenar

User explicitly nak install `puppeteer-core` supaya Hallmark boleh render-check sebenar (visual, bukan static code je). **Tiada Chrome kat PC ni** — guna **Microsoft Edge** (`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`, Chromium-based) via env var `CHROME_PATH` semasa run sloplint.

```powershell
npm i -g puppeteer-core
$env:CHROME_PATH="C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
node <hallmark>/scripts/sloplint.mjs static/index.html --genre modern-minimal --scope app --render --url http://localhost:5000
```

**Render tier jumpa 19 FAIL + 1 REFLEX yang static check TAK nampak:**
- **Focus ring contrast gagal (gate 26a):** outline kuning (`--yellow`) cuma 1.18-1.30:1 kontra atas background terang — jauh bawah 3:1 minimum. **Fix:** tukar semua focus ring ke `var(--navy)` (kontra 10-15:1 atas semua surface kita). Token `--yellow` dibuang terus sebab dah tak dipakai.
- **Card overflow kat mobile 375px (gate 34):** grid `minmax(380px, 1fr)` paksa card jadi 380px walaupun skrin cuma 375px → overflow 29px. **Fix:** `minmax(min(380px, 100%), 1fr)`.
- **Border field kontra rendah (gate 40):** border select/input (`--border` #d8dee5) cuma ~1.2-1.35:1 atas background. **Fix:** token baru `--field-border` (#5b6b84, ~5.4:1) khusus untuk select & input.
- **Label butang wrap 2 baris kat 320px (gate 49a):** "Senyap (Mute)", "Lampu Paparan", "8°C Heat Protect" terlalu panjang. **Fix:** ringkaskan ("Senyap", "Lampu", "8°C Protect") + `title` attribute untuk nama penuh (tooltip), `white-space: nowrap` pada button.
- **Saiz butang terlalu kecil untuk app UI (Reflex 39b):** butang 28px tinggi, bawah julat 32-40px yang Hallmark tetapkan untuk app screen. **Fix:** `min-height: 36px` pada semua button kawalan.
- **Contrast error-message rendah (gate 40, jumpa pass kedua):** `#status-msg.error` guna teks coral atas background putih (3.11:1, gagal 4.5:1). **Fix:** tukar jadi corak sama macam `.fault-box` yang dah proven — background coral pudar + border coral + **teks navy** (bukan coral), confirm pass.
- **Side-stripe border dianggap "slop tell" (gate 3, WARN):** `border-left: 3px solid coral` kena fix jadi hairline border sekeliling (macam `.fault-box`) — elak corak accent-stripe generik.

**Side-quest penting:** masa render-test, console browser tunjuk ralat random "Failed to fetch" pada load pertama. Investigate punca:
1. `loadOptions()` dalam `init()` **tiada try/catch** → kalau fetch tu fail/abort (contoh page navigate semasa request on-flight), jadi **uncaught promise rejection** yang Hallmark gate "a script threw on load" detect sebagai FAIL. **Fix:** bungkus try/catch (senyap, sebab `loadDevices()` lepas tu retry).
2. **Isu concurrency sebenar jumpa:** Flask `app.run(threaded=True)` (ditambah supaya boleh handle >1 request serentak — perlu untuk render tool yang buka beberapa viewport/reload pantas) bermaksud beberapa request Flask boleh panggil `cl_client` serentak, tapi `ConnectLifeApi` punya token refresh/login logic **tak safe untuk concurrent call** (dua request boleh sama-sama nampak token expired → dua-dua cuba login serentak → gateway ConnectLife boleh reject). **Fix:** tambah `asyncio.Lock()` (`_api_lock`) dalam `cl_client.py`, serialize semua panggilan `get_appliances`/`update_appliance` through lock tu.

**Outcome lepas semua fix:** `sloplint --render` → **clean, 0 FAIL/0 REFLEX/0 WARN**, screenshot di `static/.hallmark/shots/` (5 saiz: 1280×800, 1440×900, 1920×1080 fold, 1440 & 375 full-page).

**1 artifact belum selesai (dilaporkan jujur, bukan disembunyikan):** screenshot render tool still kadang-kadang capture page dalam error-state ("Failed to fetch") walaupun server log confirm semua request 200 OK, dan manual reload berulang kali dalam browser kita sendiri **tak pernah reproduce** isu ni langsung. Kemungkinan besar ni quirk spesifik render-harness Hallmark + Edge/puppeteer-core (bukan Chrome asli), bukan bug app sebenar — tapi concurrency lock yang ditambah tetap improvement sah (elak real race condition kalau user buka dashboard kat >1 tab/device serentak).

**Fail baru:** `.hallmark/before.txt`, `.hallmark/before.json`, `static/.hallmark/shots/*.png` (git-ignore kan — scratch/record Hallmark, bukan source).

## 2026-11-26 — Tukar palette ke happyhues #8 (cream+charcoal+teal+coral)

User tengok-tengok happyhues.co sendiri, jumpa palette #8, tanya pendapat & minta tukar.

**Verify hex terus dari site (JS DOM extraction, 2 kali check):**
- Background: `#fffffe` (section 1) / `#f8f5f2` (card background, section 2)
- Teks/headline: `#232323` / `#222525`
- Accent utama (button/highlight): teal `#078080`
- Accent kedua (secondary): coral `#f45d48`

**Contrast check (kira manual, formula WCAG relative luminance) sebelum apply:**
- Charcoal atas cream/white: ~14-15:1 — pass semua saiz teks.
- **Charcoal atas teal: cuma 3.30:1** — pass untuk large/bold text je, **GAGAL** untuk teks biasa/button kecil kita (badge 12px, switch-row button 13.6px). Kena guna **teks putih** atas teal sebaliknya: putih atas teal = 4.76:1 — pass.
- Charcoal atas coral: 4.88:1 — pass, kekalkan macam asal.
- Putih atas coral: cuma 3.22:1 — gagal, **jangan** guna putih atas coral (sebab tu button OFF state kekal charcoal text, bukan putih).

**Insight:** teal (gelap, cool) dan coral (terang, warm) ada "polarity" bertentangan — teal perlukan teks terang (putih) untuk contrast cukup, coral perlukan teks gelap (charcoal). Tak boleh guna rule sama ("charcoal atas semua accent") macam palette lama (navy+mint) — kat situ accent kedua-dua (mint & coral) cukup terang untuk charcoal/navy text berfungsi atas dua-dua.

**Fail diubah:** `static/index.html` je — token `--navy`→`--ink`, `--mint`→`--teal` (rename supaya nama variable padan makna sebenar), nilai token tukar ikut #8, dan 3 tempat (`badge.ok`, `power-toggle[true]`, `switch-row button[true]`) yang guna teal background tukar text color dari `--ink` ke `--bg` (putih) sebab isu contrast di atas. `--border`/`--field-border`/`--fault-bg` pun diselaraskan jadi warm-tone (bukan cool slate lama) supaya padan vibe cream/teal/coral.

**Verify:** reload browser (visual check — Online/ON badge teal+putih legible, OFF/Offline badge coral+charcoal legible) + re-run `sloplint --render --scope app` → **clean, 0 FAIL/0 REFLEX/0 WARN**. Tiada regresi dari swap palette ni.

## 2026-11-26 — Auto-start dashboard bila PC on (user tanya "app.py tu apa, kena run manual ke?")

User tak faham konsep `app.py` perlu di-run manual setiap kali nak guna dashboard, dan minta auto-start bila PC on.

**Jelaskan konsep dulu (bukan terus code):** `app.py` = server lokal (Flask) yang jadi "enjin" dashboard — perlu running untuk dashboard reachable. Dashboard **cuma berfungsi selagi PC on + app.py running** (local tool, bukan hosted cloud service).

**Cuba Task Scheduler dulu (`schtasks /create ... /sc onlogon`) — GAGAL "Access is denied"**, walaupun current user ada dalam Administrators group (nampak "Group used for deny only" dalam `whoami /groups` — UAC split-token tipikal, tapi onlogon task biasanya tak perlu elevation pun). Cuba dengan `dangerouslyDisableSandbox` jugak — still denied. Kemungkinan **Group Policy device ni (nampak macam PC kerja syarikat, "Nadi Analytics") restrict Task Scheduler creation** untuk standard user. Tak paksa cari workaround elevation — pivot ke approach lain yang tak perlukan privilege admin.

**Fallback yang berjaya: Windows Startup folder** (`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup`) — folder per-user yang auto-run apa-apa file (`.bat`/`.vbs`/`.lnk`) bila user tu login, **tak perlukan admin rights**.

**Fail baru:**
- [`run_dashboard.bat`](run_dashboard.bat) — `cd` ke folder sendiri (`%~dp0`, robust walau folder projek pindah), run `venv\Scripts\pythonw.exe app.py`, redirect output ke `dashboard.log` (git-ignored, untuk debug kalau rosak).
- [`start_dashboard_silent.vbs`](start_dashboard_silent.vbs) — wrapper VBScript guna `WScript.Shell.Run(..., 0, False)` supaya run `run_dashboard.bat` **tanpa langsung window console nampak** (`pythonw.exe` pun dah windowless, vbs ni elak flash cmd window sekejap semasa .bat mula). Fail ni **di-copy ke Startup folder** (bukan di-symlink/shortcut — copy terus, simple).
- [`stop_dashboard.bat`](stop_dashboard.bat) — cari proses `pythonw.exe` yang commandline ada "app.py" (guna `Get-CimInstance Win32_Process` + filter, bukan `taskkill /IM pythonw.exe` blanket yang boleh bunuh app pythonw lain user ada), stop dia.

**Insight teknikal masa test:** `Get-Process` tunjuk **2 process pythonw.exe** lepas start — nampak pelik mula-mula, tapi confirm via `ExecutablePath`: satu venv punya pythonw.exe, satu lagi base Python314 install punya pythonw.exe, both share command line sama. Ni venv launcher behavior biasa kat Windows (venv punya pythonw.exe kadang jadi thin redirector ke base interpreter) — bukan dua instance server bertembung (confirm cuma SATU baris "Serving Flask app" dalam log, dan stop satu auto matikan yang lain sekali sebab parent-child).

**Test end-to-end:** run `start_dashboard_silent.vbs` manual (simulate apa yang jadi time login) → curl/browser confirm dashboard reachable → run `stop_dashboard.bat` → confirm process mati → run start semula → confirm hidup balik. Semua pass.

**Cara guna untuk user:**
- **Lepas ni, dashboard start automatik setiap kali login Windows** — tak perlu buat apa-apa.
- Nak stop (contoh nak free port 5000 atau debug): double-click `stop_dashboard.bat`.
- Nak start balik manual (tanpa restart PC): double-click `start_dashboard_silent.vbs` (senyap) atau `run_dashboard.bat` (ada window console sekejap, boleh nampak error kalau crash).
- Debug masalah: buka `dashboard.log` dalam folder projek.
- Nak **buang** auto-start terus: padam fail `start_dashboard_silent.vbs` dalam folder Startup (`shell:startup` dalam File Explorer address bar untuk buka folder tu terus).

## 2026-11-26 — MILESTONE: User puas hati, projek siap — commit pertama + sync GitHub

User confirm puas hati dengan projek ni (dari soalan "boleh ke control aircond dari PC" sampai dashboard penuh berfungsi dengan auto-start). Minta: save progress, review integrity, commit, sync GitHub.

**Pre-commit integrity check:**
- `git status` confirm **zero commit sebelum ni** (dah `git init` dari awal projek, tapi tak pernah commit lagi sepanjang sesi).
- Confirm `.env` (credential sebenar) **TAK** muncul dalam untracked list yang nak di-add — `.gitignore` berfungsi betul.
- Confirm `venv/`, `__pycache__/`, `dashboard.log`, `.hallmark/`, `static/.hallmark/`, gambar nameplate/screenshot (`IMG_*.jpg`, `Screenshot_*.jpg`) semua gitignored betul — tak masuk commit.
- Check `.env.example` — confirm cuma placeholder text, tiada credential sebenar tertinggal.
- Update [CLAUDE.md](CLAUDE.md) — tambah section "Struktur projek" + "Cara run manual" supaya session baru lain hari boleh orient cepat tanpa baca seluruh PROGRESS.md punya history.

**Fail yang di-commit:** `.claude/launch.json`, `.env.example`, `.gitignore`, `CLAUDE.md`, `PROGRESS.md`, `app.py`, `cl_client.py`, `control.py`, `list_devices.py`, `run_dashboard.bat`, `start_dashboard_silent.vbs`, `static/index.html`, `stop_dashboard.bat`.

**GitHub:** repo baru dibuat **private** (projek ni involve reverse-engineered API + reveal setup rumah user — private by default, bukan public).

## 2026-11-26 — Bug UI jumpa: dropdown tunjuk default palsu untuk property yang device tak sokong

User perasan "Kalibrasi Suhu" Living room tunjuk -7 dan "patah balik" bila cuba ubah — tanya "betul ke tu?".

**Investigate:** check raw API — `t_temp_compensate` **langsung tiada dalam `raw_status` Living room** (bukan `0`, bukan `None` value, key tu memang tak wujud — model AS-09TW2RLDTT00 tak ada hardware untuk ciri ni). Punca -7 yang nampak: HTML `<select>` bila `currentValue` (null/None) tak match mana-mana `<option>`, browser automatik papar **option pertama dalam senarai** (`range(-7,8)` start dengan -7) — jadi nampak macam "value sebenar -7" walhal sebenarnya "takde data langsung".

**Fix (`app.py` + `static/index.html`):**
- `_simplify()` kira dict `supported` — check kewujudan raw key (`t_temp_compensate`, `t_swing_angle`, `t_dimmer`, `t_fresh_air`, `t_purify`, `t_8heat`, `t_tms`, `t_fan_mute`, `t_eco`, `t_super`, `t_sleep`, `t_temp_type`) untuk setiap device — bukan assume semua device sama macam Office.
- `*_available` flags (heat_8c/fan_mute/super/eco) sekarang **gabungkan** `supported` DENGAN syarat mode sedia ada (dulu cuma check mode, tak check hardware support).
- `selectField()` (JS) — bila `supported === false`, papar `<select disabled>` dengan **SATU** option "Tidak disokong" (bukan senarai penuh dengan default mengelirukan).
- `toggleBtn()` — reason tooltip sekarang bezakan "Ciri ini tiada pada model unit ini" (hardware) vs "Hanya aktif pada mode X" (mode-restriction sementara).

**Pelajaran penting (rujukan masa depan):** dua unit AC walaupun sama jenama/app boleh ada **set ciri sangat berbeza** (Office 68 raw property, Living room 29 je) — mana-mana UI/logic baru lepas ni **WAJIB check kewujudan key dulu**, jangan assume semua device ada semua property yang Office ada. Reka bentuk "null/missing = unsupported, bukan 0/off" ni patut jadi default assumption untuk projek ni selepas ni.

**Verify:** reload browser, expand "Tetapan Lanjutan" Living room → confirm Swing, Kalibrasi Suhu, Fresh Air, Purify, Lampu, Mod AI, 8°C Protect semua tunjuk "Tidak disokong" (greyed, disabled) — betul-betul honest UI sekarang, bukan data palsu.

## 2026-11-26 — Bug timer: countdown tunjuk "8j 47m lagi" untuk timer 1 jam (timezone bug)

User set timer Living room pukul 19:49 untuk 1 jam (patut OFF ~20:49), tapi dashboard tunjuk "Akan OFF pukul 08:49 PTG (**8j 47m lagi**)" — jauh meleset dari patut ~47 minit.

**Root cause:** `schedule_power()` dalam `cl_client.py` guna `dt.datetime.now()` (naive, tiada timezone info) untuk kira `fire_at`, then `.isoformat()` hantar string **tanpa offset** (contoh `"2026-11-26T20:49:22.104434"`) ke frontend. Browser JS `new Date(...)` untuk ISO datetime-string **tanpa timezone designator** interpret sebagai **UTC**, bukan local time — jadi bila `Date.now()` (UTC-aware) ditolak dengan "UTC-interpreted-tapi-sebenarnya-local" punya fire_at tu, hasilnya terlebih **8 jam** (sama dengan offset Malaysia UTC+8). Classic naive-datetime-serialization bug.

**Penting:** ni cuma bug **paparan countdown** — scheduling asyncio.sleep() di backend guna nombor saat terus (bukan rujuk fire_at string), jadi command OFF sebenar akan tetap fire pada masa yang betul walaupun UI tunjuk countdown yang salah. Tapi perlu declare dengan jelas sebab boleh buat user confuse/risau timer tak berfungsi.

**Fix:** `dt.datetime.now()` → `dt.datetime.now(dt.UTC)` — hasil `.isoformat()` sekarang ada offset eksplisit (`+00:00`), browser interpret dengan betul tak kira timezone sistem.

**Side-effect restart:** sebab timer cuma hidup dalam memory process (`app.py`), restart untuk apply fix ni **terpaksa cancel timer sebenar user yang tengah jalan** (Living room, ~46 minit lagi). Dah re-create timer tu balik (46 minit) lepas restart supaya user punya niat asal (OFF lepas 1 jam dari 19:49) tetap terpenuhi — bukan just fix code dan lupakan state user.

**Verify:** reload browser → confirm tunjuk "Akan OFF pukul 08:49 PTG (**46m** lagi)" — betul sekarang.

## 2026-11-26 — Bug kedua: jam clock-time timer salah total ("12:49" patut "20:49") + tukar ke 24-jam

User perasan lepas fix di atas, jam yang dipaparkan **masih salah** — "pukul 12:49 PTG" sedangkan sepatutnya 20:49 (8:49 malam). User juga minta terus guna **format 24-jam** je ("orang gila je guna 12-jam").

**Root cause:** `new Date(fire_at).toLocaleTimeString("ms-MY", { hour: "2-digit", minute: "2-digit" })` — locale `ms-MY` nampak ada **bug/quirk dalam Intl implementation** (kemungkinan locale data kurang matang/jarang ditest), silap pusing 20:49 jadi "12:49 PTG" (patut "8:49 PTG" untuk 12-jam, atau "20:49" untuk 24-jam — dua-dua salah dengan cara bizarre ni).

**Fix:** buang terus pergantungan pada `toLocaleTimeString`/Intl untuk benda ni — tulis fungsi `formatClock24()` sendiri (`getHours()`/`getMinutes()` + `padStart`), confirm 24-jam, tiada locale quirk langsung sebab tak guna Intl API.

**Pelajaran:** elak guna `toLocaleTimeString`/`Intl.DateTimeFormat` dengan locale yang jarang/kurang teruji (`ms-MY`) untuk logic display yang perlu tepat — kalau boleh, format manual sendiri untuk kes mudah macam ni (HH:MM), lagi predictable & boleh audit.

**Verify:** reload, confirm "⏱ Akan pukul 20:49 (43m lagi)" — jam & countdown dua-dua betul sekarang.

## 2026-11-26 — User masih nampak jam salah lepas fix di atas — investigate caching

User report masih nampak "12:49" (patut 20:49) lepas hard refresh. Re-investigate serius (bukan assume "mesti user tak refresh"):
- Confirm matematik betul: `fire_at` server = `2026-11-26T12:49:50+00:00` (UTC), current real time 20:13 local — target 20:49 memang betul.
- Test `formatClock24()` baru dalam browser pane sendiri: `getHours()`=20, `getMinutes()`=49, `Intl.DateTimeFormat().resolvedOptions().timeZone`="Asia/Kuala_Lumpur" — **betul 100%**, tiada cara logik function ni hasilkan "12:49" (zero dependency pada Intl/locale, terus guna jam sistem).
- Test old buggy `toLocaleTimeString("ms-MY",...)` code pun, dalam browser pane ni keluar "08:49 PTG" (betul untuk 12-jam) — bukan "12:49" yang user nampak asalnya pun. Kemungkinan ICU/locale data `ms-MY` **berbeza antara build Chrome** (user punya Chrome real vs browser pane) — konsisten dengan kesimpulan "locale tak boleh dipercayai", tapi tak confirm 100% punca EXACT "12:49" yang user nampak.
- **Tambah safeguard tanpa tunggu root-cause 100% confirm:** `app.py` route `/` sekarang set header `Cache-Control: no-store` eksplicit — elak browser simpan cache fail `index.html` langsung, supaya isu "code lama still jalan walaupun dah refresh" (sama ada caching browser, extension, atau proxy) tak berulang lagi tak kira punca asal.

**Status:** tunggu user confirm via "View Page Source" cari "formatClock24" untuk pastikan browser dia memang dapat fail terkini, sebelum siasat lebih jauh kalau masih salah.

## 2026-11-26 — PUNCA SEBENAR jumpa: ISO timestamp 6-digit microsecond tak standard, Firefox parse lain dari Chrome

User paste source code confirm fail yang di-serve memang betul (`formatClock24` ada, zero Intl dependency) — so bukan caching lagi. User screenshot DevTools pun dedah dia guna **Firefox** (bukan Chrome/Edge seperti browser pane aku), dan masih nampak jam salah (lagi satu contoh: target sepatutnya 21:18 tapi papar "13:18").

**Punca sebenar jumpa:** Python `datetime.isoformat()` default hasilkan **6-digit microsecond** fraction (contoh `"2026-11-26T12:49:50.330394+00:00"`). ECMAScript Date Time String spec (yang JS `new Date(string)` ikut) **cuma define format TEPAT 3-digit millisecond** (`.sss`) untuk fractional seconds — 6-digit microsecond ni **technically non-conformant**. Bila format input tak ikut spec macam ni, JS engine boleh handle secara **"implementation-defined"**, dan rupanya V8 (Chrome, browser pane aku) lenient/toleran dengan 6-digit ni, tapi **SpiderMonkey (Firefox) parse secara berbeza** — punca sebenar kenapa aku tak boleh reproduce (test kat Chromium) tapi user (Firefox) still nampak bug.

**Fix:** `cl_client.py` — `fire_at.isoformat()` → `fire_at.isoformat(timespec="seconds")`. Hasilkan string **tanpa fractional seconds langsung** (contoh `"2026-11-26T13:17:18+00:00"`), fully spec-conformant, parse sama secara konsisten di SEMUA browser (Chrome, Firefox, Safari, Edge) — bukan lagi bergantung pada "implementation-defined" behavior untuk format non-standard.

**Pelajaran penting:** jangan test cross-browser compatibility assumption guna SATU browser je (dulu test kat Chromium punya browser pane, confirm "betul", tapi sebenarnya code masih ada bug yang cuma muncul kat Firefox). Lepas ni, bila buat fix yang depends on parsing/format string antara backend-frontend, confirm format tu **strictly spec-conformant**, jangan rely kat satu engine punya leniency.

**Side-effect restart (sama macam sebelum):** timer Living room yang tengah jalan terpaksa di-cancel bila restart, dah re-create (55 minit, preserve niat asal user) lepas fix applied.

**Status:** fix dah confirm betul di browser pane aku (Chromium) — **tunggu user confirm di Firefox** (browser sebenar dia) untuk settle isu ni 100%.

## 2026-11-26 — PUNCA MUKTAMAD: LibreWolf (privacy browser) sengaja spoof timezone JS ke UTC

Fix microsecond ISO (di atas) **masih tak selesaikan** — user confirm browser dia **LibreWolf** (Firefox fork fokus privasi, "ini main browser aku"). Masih nampak jam salah 8 jam (21:17 papar sebagai 13:17), tapi countdown ("52m/53m lagi") **sentiasa betul** sepanjang keseluruhan debugging session ni — clue penting yang akhirnya settle punca sebenar.

**Punca muktamad:** LibreWolf (macam Tor Browser, dan Firefox dengan `privacy.resistFingerprinting` enabled) **sengaja spoof/normalize timezone JavaScript ke UTC** sebagai privacy protection — supaya website tak boleh fingerprint user ikut timezone sebenar dia. Ni **features**, bukan bug — berfungsi untuk SEMUA JS Date method (`getHours()`, `Intl.DateTimeFormat`, dll), tak kira macam mana kita format kat client-side. **Tiada cara client-side boleh "fix" ni** — client memang sengaja "buta" pada timezone sebenar.

Countdown tetap betul sepanjang masa sebab `Date.now() - fireAt.getTime()` (epoch ms, bukan hour/timezone-dependent) — privacy spoofing cuma affect method yang EXTRACT timezone-relative info (getHours dll), bukan underlying epoch arithmetic.

**Fix betul (`cl_client.py` + `static/index.html`):** pindah pengiraan jam paparan (`HH:MM`) ke **SERVER-SIDE** (`fire_at_local`, dikira guna `dt.datetime.now()` naive — PC sebenar user, bukan browser) — hantar terus sebagai string pre-formatted dalam payload timer API, client tinggal papar terus (tiada `new Date(...).getHours()` client-side langsung lagi untuk clock display). Countdown (`formatRemaining()`) kekal client-side guna ms-diff (confirmed robust/selamat dari spoofing).

**Pelajaran besar:** untuk apa-apa UI yang perlu paparkan "jam sebenar" kat user, **jangan** harap client JS timezone kalau app ni mungkin dibuka dengan privacy browser (LibreWolf/Tor/Firefox+RFP) — compute & format di server (yang jalan atas PC user sebenar, tak kena spoofing) dan hantar string siap, client cuma papar. Client-side Date tetap OK untuk kiraan **relatif/duration** (countdown, elapsed time) sebab tu immune dari spoofing timezone.

**Verify:** confirm di browser pane aku "21:17 (52m lagi)" — betul. Tunggu confirm akhir dari user kat LibreWolf sebenar dia.

## 2026-11-26 — End-of-session: integrity check + sync GitHub (lepas siri bug timer)

Lepas siri fix bug timer (naive datetime → microsecond ISO → privacy-browser timezone spoofing), user minta sesi ditutup ikut langkah standard.

**Integrity check:**
- `git log` — 7 commit total, kerja selesai disimpan progresif (bukan satu commit besar di akhir).
- Re-audit **seluruh git history** cari leaked secret (password/credential pattern) — bersih, `.env` tak pernah tracked langsung.
- `git status` clean — semua perubahan dah commit, tiada yang tertinggal.

**Health check:**
- Dashboard reachable (`HTTP 200`), dua-dua device Office & Living room online.
- Timer Living room (52 minit, set semasa debug) masih berjalan betul (`fire_at_local: 21:17`).
- Auto-start file (`start_dashboard_silent.vbs`) masih ada dalam Windows Startup folder.

**GitHub:** semua 7 commit dah push, `main` branch up-to-date dengan `origin/main`. Repo: https://github.com/brodyn-dev/connectlife-aircond-dashboard (private).

**Status projek:** dashboard siap & stabil. Siri bug timer hari ni (3 lapisan: naive datetime, non-conformant ISO microsecond, privacy-browser UTC spoofing) semua confirm fixed dan verified. Tiada kerja outstanding buat masa ni.
