# PROGRESS.md — ConnectLife (kawal aircond Hisense dari PC)

> Baca bahagian atas (Status semasa, Keputusan tetap, Isu terbuka) dulu sebelum mula kerja. Log Round: terbaru atas. Entri lama: [docs/PROGRESS-ARCHIVE.md](docs/PROGRESS-ARCHIVE.md).

## Status semasa

- **Siap & berfungsi.** Flask + Waitress di `127.0.0.1:5000`; auto-start melalui Startup folder + watchdog (task "ConnectLife Watchdog", tiap 2 minit; pulihkan server mati **dan beku**). Semua kod dah di-push (`main`). Repo **PUBLIC** (MIT).
- **Akses fon:** `aircond.<domain user>` melalui Cloudflare Tunnel + Access (PWA, login kod emel), tak perlu Tailscale. PC mesti hidup dan log masuk Windows. Tailscale masih boleh jadi laluan kedua.
- **Control:** pada fon, kad status + butang power setiap unit, satu panel untuk unit dipilih, butang "All off". Desktop: dua panel sebelah-menyebelah.
- **Usage:** hanya dua baris pilihan (Day | Month | Year + tarikh), semua unit dipapar terus. Day tunjuk jawapan dulu (masa ON, anggaran RM). Month bermula dengan **Bill watch**, heatmap dan carta dilipat pada fon. Rekod bermula 2026-12-16.
- **Anggaran kos:** kadar 21.9 sen/kWh (purata bil TNB Nov 2026, `tariff.json`, gitignored) dan `bill_kwh` 276 disimpan di situ. Lalai repo kekal 44.43 (kadar asas, sebelum rebat EEI). kWh = had atas (V×A); Living room tiada data arus, anggaran kasar daripada Office.
- **Dokumentasi:** README + empat screenshot (desktop dan fon) guna **data janaan**, diambil semula 2026-12-25 dengan `%USERPROFILE%\ConnectLife-backup\shots.py` (arg: folder projek, folder kerja).

## Keputusan tetap

- Server **kekal bind 127.0.0.1**. Tiada login pada dashboard: akses jauh hanya Tailscale, atau Cloudflare Tunnel **dengan Access** (satu emel). Jangan Funnel, jangan 0.0.0.0.
- **UI ringkas:** kurangkan filter dan klik, jawapan dulu, butiran dilipat. Jangan tambah tanpa buang atau lipat sesuatu (user: 2026-12-25).
- **Tanya user dulu sebelum pilih struktur/navigasi UI** (tunjuk mockup).
- **Monitoring fokus jimat bil** (kos sebulan, bahagian bil, larian panjang), bukan graf tambahan.
- **Jangan run `tailscale cert`** dalam folder projek (OneDrive akan sync kunci peribadi).
- Jam timer (HH:MM) dikira **server-side** (`fire_at_local`), bukan JS klien: browser privasi spoof timezone ke UTC.
- `index.html` dihantar `Cache-Control: no-store`; service worker hanya cache font/ikon, **bukan** `/` atau `/api`.
- Logger: jurang >150s antara sampel tak dikira ON atau OFF; kWh = voltan × arus tanpa faktor kuasa.
- Jangan reka kadar tarif; sahkan dengan bil user.
- **Data runtime (`usage.db`, `dashboard.log`) di `%LOCALAPPDATA%\ConnectLife`** (override `CONNECTLIFE_DATA_DIR`): OneDrive tak boleh sync SQLite yang terbuka. Jangan alih balik.
- UI Inggeris; lint Hallmark kekal bersih. Git: email repo-local noreply; push hanya bila user minta atau tamat sesi. Alamat awam sebenar jangan masuk repo.

- **Hidang guna Waitress, bukan `app.run`** (server Flask beku 2026-12-29). `app.py` mesti ambil port sebelum timer dan logger bermula.

## Isu terbuka

| Isu | Keadaan |
|---|---|
| Belum diuji pada aircond sebenar: butang power pada kad, All off, timer | Diuji dengan cloud palsu sahaja |
| Akses fon selepas login Cloudflare, sejak tukar ke Waitress | Belum diuji; alamat awam sampai ke halaman login |
| Bill watch masih anggaran awal | Data penuh baru beberapa hari; banding dengan bil bulan sama bila ada. Tukar `bill_kwh` bila bil baru sampai |
| PC mesti hidup | Pilihan lain (Pi/mini PC, Workers) dibincang, belum diputuskan |
| Salinan lama `usage.db` dalam folder peribadi app Claude | Dah digabung. Shell dalam sesi Claude **nampak salinan lama**; semak data guna API `localhost:5000` atau Terminal panel. Jangan start `app.py` dari sesi Claude |
| Service worker gagal didaftar dalam Browser pane Claude | Mungkin had pane |
| Aircond dihidupkan guna remote asal ikut direkod? | Jangkaan ya; belum diuji |
| Dashboard tak start jika PC tersangkut di skrin login | Startup dan watchdog jalan lepas login sahaja |
| Punca server mati senyap 2026-12-20 | Tak diketahui; watchdog restart dalam ≤2 minit |
| Punca asal server beku 2026-12-29 | Thread baru tak pernah siap bermula; syak kurang memori, belum terbukti. Laluan kod itu dah dibuang (Waitress). Kalau `watchdog.log` tunjuk "dashboard frozen" lagi, siasat semula |
| `summary()` baca semua baris mentah dalam tempoh | Pertimbang jadual ringkasan harian bila data besar |
| Anggaran kasar Living room | Boleh meleset ±15–30% |
| `usage.db` tak di-backup OneDrive | Salin berkala jika sejarah penting |
| URL tak simpan range/tarikh | Refresh kembali ke Day hari ini |
| Fail kunci `tailscale cert` pernah wujud dalam OneDrive; satu commit lama ada nama hos Tailscale | Risiko rendah, dibiarkan |
| API tidak rasmi | Boleh dihalang/diubah Hisense bila-bila |

## Log Round

## 2026-12-29 — Tamat sesi

Web gagal (server beku) dipulihkan; watchdog dan server dibaiki, semua di-push (`cefec69`, `ba3850a`). Isu "tunnel hidup sendiri selepas reboot" ditutup: log 2026-12-26 tunjuk PC boot 05:07, tunnel dihidupkan watchdog 05:09. **Belum:** user cuba dashboard di fon selepas login.

## 2026-12-29 — Tukar ke Waitress supaya tak beku lagi

Server Flask buka satu thread setiap request dan menunggu tanpa had; Waitress guna 12 thread tetap. Ujian env sementara dengan thread baru sengaja dibekukan: server lama berhenti menjawab, Waitress terus jawab; 600 request (40 serentak) semua 200. `app.py` kini ambil port dulu (`socket.create_server`), sebab Waitress membenarkan dua salinan berkongsi port di Windows. Kesan: `dashboard.log` tak lagi catat setiap request.

## 2026-12-29 — Server beku, watchdog dibaiki

Web gagal dari ±19:51: proses hidup dan pegang port 5000 tapi tak terima sambungan. Watchdog lama cuba restart tiap 2 minit tapi tak matikan proses beku, jadi server baru tak dapat bermula. Sekarang `watchdog.ps1` semak jawapan HTTP (`/manifest.webmanifest`, bukan TCP sahaja), hentikan proses dashboard projek ini sahaja (abaikan proses berumur <2 minit), kemudian restart. Diuji pada beku sebenar: pulih dalam beberapa saat; server sihat tidak diganggu.

## 2026-12-25 — Tamat sesi

Akses fon tanpa Tailscale, semakan keselamatan untuk proxy, Control dan Usage diringkaskan, Bill watch, screenshot baru; semua di-push (akhir `60405c8` sebelum commit nota ini). Maklum balas user di akhir: rupa sekarang "baru ngam".

## 2026-12-25 — Month dipendekkan

Heatmap dan carta harian/suhu dalam Month dilipat (terbuka lalai di desktop ≥860px). Year tak diubah.

## 2026-12-25 — Filter Usage dipotong

**Keputusan user:** terlalu banyak filter. Dalam Usage: tab unit dibuang (dua unit dipapar terus) dan pautan "naik" dibuang; butang Month/Year kini bawa pilihan hari/bulan asal. Tinggal Day|Month|Year + tarikh. Kesan: Month pada fon jadi panjang (±3400px).

## 2026-12-25 — Kad "Bill watch" atas Month

**Keputusan user:** monitoring fokus jimat bil. Kad atas Month: anggaran sebulan penuh ikut purata hari direkod penuh (≥90%, bukan hari ini), bahagian daripada kWh bil terakhir (`bill_kwh` dalam `tariff.json`, diisi di sheet Rate), "kalau unit paling kerap dikurangkan 6 j sehari" (hanya jika ≥8 j/hari), dan larian terpanjang (`longest_run` dalam `/api/usage?month=`, merentas tengah malam). Anggaran had atas (V×A). **Diuji:** 390px, API tarif pada fail sementara, sloplint. kWh bil Nov (276) diisi atas permintaan user. **Belum:** anggaran belum dibanding dengan bil bulan yang sama.

## 2026-12-25 — Kad unit (Control) dan Day diringkaskan

**Keputusan user (lepas mockup):** pada fon (<860px), tab nama unit dalam Control diganti kad status + butang power setiap unit; Usage > Day tunjuk jawapan dulu ("On for X", anggaran RM, jalur masa ON), suhu + jadual sesi dilipat dalam "Temperature and sessions" (terbuka secara lalai di desktop). Baris "Now:" dan grid 6 statistik dalam Day dibuang. Month/Year tak diubah. **Diuji:** 390px dan 1280px, pilih kad, rupa offline (disimulasi), sloplint bersih. **Belum diuji:** tekan power pada kad dengan aircond sebenar. Preset dan perbandingan tempoh ditangguh (Fasa 2/3).

## 2026-12-25 — Akses `aircond.example.com` (Cloudflare Tunnel + Access) hidup

**Keputusan user:** akses fon tanpa Tailscale; Workers dikaji kemudian (PC masih mesti hidup). **Siap:** Access app (emel user sahaja, One-time PIN); tunnel locally-managed `aircond-pc` + DNS; `cloudflared.exe`, `aircond.yml`, credential di `%USERPROFILE%\.cloudflared` (luar repo); cloudflared semak JWT Access (`access.required`); `watchdog.ps1` hidupkan tunnel (tanpa admin, bermula selepas log masuk). Code: tolak POST/DELETE rentas laman, manifest `crossorigin`, mesej "Sign-in expired", SW tak cache redirect/ralat. **Diuji:** 403 rentas laman; `/`, `/api/devices`, `/sw.js`, manifest → 302 ke login Access; connector aktif. **Disahkan user:** login dari fon berjaya. Tunnel lama `aircond` (token pernah terdedah dalam screenshot) dipadam dengan persetujuan user.

## 2026-12-25 — Control: lima isu dibaiki + butang All off

**Keputusan user:** butang "All off" di **bawah panel**. **Buat:** (1) timer disimpan di `timers.json` (folder data) dan dipulihkan bila `app.py` start; lewat >10 min (`TIMER_LATE_LIMIT_S`) tak dijalankan, ditanda gagal; (2) arahan timer dicuba 3 kali, kalau gagal panel tunjuk "failed"; (3) ralat arahan kekal sampai Dismiss atau arahan baru; (4) teks ralat/fault Inggeris; (5) unit offline: kawalan dimatikan (butang Timer kekal). All off hanya matikan unit online yang ON dan sebut yang offline; ia tak batalkan timer. **Diuji:** cloud palsu di port 5001 (ralat arahan, timer gagal, offline, All off, restart + timer lewat), 375px, `sloplint` bersih. **Belum diuji:** All off dan timer pada aircond sebenar.

## 2026-12-25 — Screenshot README (Day, Month) diambil semula

**Data janaan sepenuhnya:** unit palsu (`cl_client` diganti stub, tiada panggilan cloud atau `.env`) dan `usage.db` sementara, port 5001, Edge headless + CDP (`aiohttp` dari venv). Skrip dalam `%USERPROFILE%\ConnectLife-backup\shots.py` (arg: folder projek, folder kerja). Gambar Control tak diubah. Dashboard sebenar tak disentuh.

## 2026-12-25 — Month: jumlah seluruh rumah + heatmap jam × hari

**Keputusan user:** susun atur "A" (di atas Month, tiada tab baru), lepas tengok mockup. **Buat:** blok "Whole house" (kos, tenaga, masa ON semua unit; "n/a" kalau ada unit tanpa anggaran) + heatmap per unit (fon: ikut unit dipilih). `summary()` pulangkan `hours` (24 nilai, bahagian masa direkod yang ON; null bila <30 min direkod = `MIN_HOUR_S`) untuk request `month` sahaja. Juga baiki `acc()` yang bina semula slot hari bagi setiap sampel: Year dari ±5s jadi ±0.1s. **Disemak:** desktop, 375px (tiada skrol mendatar, tukar unit), Day/Year tak terjejas, `sloplint` bersih. **Restart:** `%USERPROFILE%\ConnectLife-backup\restart_dashboard.ps1` dalam Terminal panel (watchdog yang hidupkan balik). **Belum:** screenshot README masih rupa lama.

## 2026-12-25 — Carta Usage: skala dikongsi, tanda rekod separa, nota dilipat

**Buat:** (1) paksi Y jam dan suhu dikira daripada **semua unit**, jadi dua panel boleh dibanding; (2) bar berjalur bila tempoh masih berjalan atau rekod <90% (`PARTIAL_BELOW`, pilihan kita, boleh ubah), ayat ringkasan sebut "minimum"; Day tunjuk "Recorded Xh Ym"; (3) nota panjang dilipat dalam "How is this calculated?"; (4) angka statistik dikecilkan pada ≤420px supaya "117h 48m" tak patah. Frontend sahaja, tiada restart. **Disemak:** Day/Month/Year di 375px (tiada skrol mendatar), Day/Month desktop, `sloplint` bersih. Ralat console service worker memang sedia ada. **Belum:** screenshot README masih rupa lama. Cadangan lain (banding tempoh lepas, jumlah rumah, heatmap) belum dibuat; struktur UI perlu tanya user dulu.

## 2026-12-25 — Sejarah 16–21 Dis diselamatkan dan digabung

**Kenapa:** dashboard cuma tunjuk data dari 21 Dis 07:03. Data 16 Dis 19:26 – 21 Dis 07:02 tertulis dalam `%LOCALAPPDATA%` versi peribadi app Claude (app tu virtualkan AppData), bukan yang sebenar. **Buat:** backup dua-dua database, masukkan 6,828 baris lama ke database live (hanya baris sebelum data live bermula; tiada pertindihan). Server tak dihentikan. **Disemak:** 11,456 → 18,284 baris, `integrity_check` ok, API tunjuk rekod bermula 2026-12-16 19:26 (10 hari). **Backup:** `%USERPROFILE%\ConnectLife-backup\` (luar repo; ada corak penggunaan rumah, jangan commit). **Ingat:** jangan start `app.py` dari dalam sesi Claude; guna watchdog atau `start_dashboard_silent.vbs` dari Windows, kalau tak data tersasar lagi.

## 2026-12-21 — Watchdog (auto-restart bila server mati)

**Kenapa:** server mati senyap 2026-12-20 22:24 (log berhenti tanpa error, PC tak restart) dan data penggunaan terputus ±8 jam. Punca proses mati **belum diketahui**. **Buat:** `watchdog.ps1` (cuba TCP connect ke 127.0.0.1:5000, ulang sekali selepas 5s, kalau masih mati jalankan `start_dashboard_silent.vbs`, log ke `%LOCALAPPDATA%\ConnectLife\watchdog.log`) dan `install_watchdog.ps1` (daftar task "ConnectLife Watchdog": masa log masuk + tiap 2 minit; `-Remove` untuk buang). **Disemak:** matikan `app.py`, jalankan task → server hidup semula dalam ±20s, `watchdog.log` dicatat. **Ingat:** `stop_dashboard.bat` akan "dibatalkan" watchdog dalam ≤2 minit; untuk henti sebenar, `Disable-ScheduledTask 'ConnectLife Watchdog'` dulu. Watchdog hanya cover masa PC log masuk; jurang data semasa server mati tetap hilang.

## 2026-12-19 — Usage dibuka pada Day (default)

**Kenapa:** user mahu tab Usage terus tunjuk Day (hari ini), bukan Month. **Buat:** `usageRange` lalai `"day"` dan butang Day `aria-pressed="true"` dalam HTML. Month dan Year tinggal satu ketukan. **Disemak:** muat segar `#usage`, mula dari `#control` lalu tekan tab Usage, tukar Day → Month → Year → Day, `sloplint` bersih. Hanya muat halaman pertama yang lalai ke Day; pilihan range dalam sesi yang sama kekal.

## 2026-12-19 — Screenshot README diambil semula (data janaan)

**Kenapa data janaan:** screenshot Usage/Day dengan data sebenar mendedahkan jam dan waktu aircond ON (tabiat rumah) dalam repo PUBLIC; `usage.db` memang ditanda jangan commit. **Cara:** salinan app pada port 5001 dalam folder sementara (di luar projek) dengan `usage.db` janaan (`CONNECTLIFE_DATA_DIR`, 19 hari corak kerja/malam, rawak tetap), tanpa logger; kelayakan dibaca dari `.env` dalam proses sahaja; Edge headless + DevTools protocol (tiada pakej dipasang). Dashboard sebenar (port 5000) tak disentuh. **Hasil:** `control-desktop.png` (keadaan sebenar; kedua-dua unit OFF masa itu, tiada aircond dihidupkan untuk gambar), `day-desktop.png` (baru), `usage-desktop.png` (Month, kini dengan graf suhu dan "Open day →"). README: jadual tiga lajur + nota "generated sample data". Skrip janaan tidak disimpan dalam repo; ulang dengan mengikut kaedah di atas jika UI berubah banyak.

## 2026-12-19 — Tamat sesi: data keluar OneDrive, graf suhu, Day, drill-down

**Ringkasan sesi (semua sudah di-merge ke `main` dan di-push):** (1) amaran OneDrive "file in use" diselesaikan dengan alih `usage.db`/`dashboard.log` ke `%LOCALAPPDATA%\ConnectLife`; (2) graf suhu bilik vs sasaran dalam Usage; (3) paparan Day (kini range dalam Usage); (4) drill-down Year → Month → Day dengan pautan naik; (5) statistik Year dibetulkan ke paras bulan. **Kemas kini dokumentasi:** CLAUDE.md (route `/api/day`, lokasi data, dua peraturan baru), README (fungsi, lokasi data, route, had suhu), PROGRESS (status, keputusan tetap, isu terbuka). **Pelajaran:** semak semua teks paras-hari bila tukar paras range; tanya dulu sebelum pilih struktur navigasi. **Seterusnya (jika mahu):** hash URL untuk range/tarikh; uji pada Safari/iOS; gambar Control dengan kedua-dua unit ON (perlu user hidupkan unit dulu). Screenshot README sudah diambil semula (lihat entri di atas).

## 2026-12-19 — Drill-down Year → Month → Day

**Apa:** Month merujuk Day, Year merujuk Month (permintaan user). **Reka bentuk:** klik bar masih *memilih* bucket (ringkasan + titik suhu), jadi tiada navigasi tak sengaja pada bar 6px di fon; navigasi guna butang jelas **"Open day →" / "Open month →"** di bawah ringkasan, dan nama hari/bulan dalam "Full table" jadi pautan. **Naik balik:** pautan `↑ December 2026` (Day → Month) dan `↑ 2026` (Month → Year) bawah pemilih tarikh; bucket asal dikekalkan terpilih bila naik (Dec 17 kekal terpilih dalam Month selepas keluar dari Day 17). Drill dari "Today" guna tarikh server (tiada `?date=`), jadi baris "Today" auto-refresh. Hanya bucket ada rekod (`recorded_s > 0`) boleh dibuka. Logik tukar range dipusatkan dalam `switchRange()`. **Disemak:** semua laluan turun/naik, pautan jadual, drill dari Today, 390px (tiada skrol mendatar; sasaran sentuh 32px), `sloplint` bersih. Backend tak berubah. **Pembetulan:** paparan Year dulu masih guna paras hari ("Days used", "Avg per used day"); kini Year guna paras bulan ("Months used", "Avg per used month"), Month kekal paras hari. Ayat ringkasan bulan terpilih dalam Year masih sebut "over N days" (maklumat dalaman bulan itu, sengaja dikekalkan). **Belum:** URL tak simpan range/tarikh (refresh kembali ke Month semasa); boleh ditambah jika mahu pautan boleh dikongsi.

## 2026-12-19 — Day dipindah masuk tab Usage

**Kenapa:** user mahu Day sebagai pilihan di sebelah Month dan Year, bukan tab berasingan (lebih konsisten; sepatutnya ditanya dulu). **Buat:** tab atas kembali Control | Usage; dalam Usage ada butang range **Day | Month | Year**. Day guna slot `#period` (pemilih tarikh) dan `#usage-body` (panel per unit) yang sama dengan Month/Year; `renderUsage`/`renderPeriod`/`loadUsage` menghantar ke logik Day bila `usageRange === "day"`. Section/tab Day lama dan CSS/id `#day-nav`/`#day-body` dibuang. Pautan lama `#day[/n]` dialihkan ke `#usage[/n]` dengan range Day (`readHash`). Backend `/api/day` tak berubah. Tarikh Day yang dipilih kekal bila tukar range dan kembali. **Disemak:** Day/Month/Year saling bertukar, langkah hari, "Back to today", pautan lama `#day/1`, tukar unit, 390px dan 1280px (dua lajur), `sloplint` bersih, tiada ralat JS (ralat service worker dalam pane memang sedia ada).

## 2026-12-19 — Tab Day (pemantauan satu hari; tab berasingan ini digantikan oleh entri "Day dipindah masuk tab Usage")

**Apa:** tab baru **Day** (Control | Day | Usage) untuk lihat satu hari penuh: pemilih tarikh (prev/next, "Back to today"), per unit ada baris "Now" (live, dari `/api/devices`), 6 statistik (On time, Sessions, Energy, Cost, Avg room, Avg target), graf 24 jam (suhu bilik garis penuh, suhu sasaran putus-putus, kawasan/jalur kuning = ON, garis menegak "sekarang"), dan jadual sesi ON (masa, tempoh, mod, target). **Backend:** `usage_log.day()` + route `/api/day` (bucket 5 min; jurang >150s memutuskan garis dan sesi; sesi yang melepasi tengah malam dipotong pada 00:00; suhu bilik juga ditunjuk semasa OFF, suhu sasaran hanya semasa ON). Hari ini auto-refresh 60s. Tenaga Living room guna anggaran kasar yang sama seperti tab Usage (ditanda "rough"). Refactor kecil: `tempAxis()` dikongsi dengan graf suhu Usage. **Disemak:** desktop dan 390px (tiada skrol mendatar), navigasi hari, hari tanpa data, `sloplint` bersih. **Belum diuji:** hari dengan banyak sesi (data baru ada 1–2 sesi/hari), perubahan DST (tak berkaitan di Malaysia), pemilih tarikh pada Safari/iOS. **Had:** data intra-hari bermula 2026-12-16; hari sebelum itu kosong.

## 2026-12-19 — Graf suhu bilik vs suhu sasaran

**Apa:** tab Usage ada graf garis kedua di bawah carta jam: suhu bilik (garis penuh) dan suhu sasaran (putus-putus kuning), purata **semasa unit ON sahaja** (wajaran tempoh sampel), ikut hari (Month) atau bulan (Year). `summary()` kini pulangkan `avg_room`/`avg_target` per hari (null jika unit tak pernah ON); logger tak berubah (lajur `target_temp`/`room_temp` memang dah direkod). Hari tanpa data memutuskan garis, bukan disambung. Bucket dipilih ditunjuk titik lebih besar + ayat ringkasan; jadual penuh dapat lajur Room °C / Target °C. Paksi Y dibulatkan ke darjah penuh (min 6° tinggi). **Disemak:** desktop, 390px (tiada skrol mendatar), Month dan Year, `sloplint` bersih. **Had:** `room_temp` ialah sensor dalaman unit (anggaran, bukan alat terkalibrasi); purata harian menyembunyikan turun-naik dalam sehari (graf intra-hari belum ada). Commit c6d0828, sudah di-merge ke `main` dan di-push.

## 2026-12-19 — Data runtime dialih keluar dari OneDrive

**Apa:** OneDrive komplen "This file is in use" untuk `usage.db-shm` kerana dashboard tulis ke SQLite setiap minit (WAL/SHM sentiasa terkunci). **Buat:** `usage_log.py` kini guna `%LOCALAPPDATA%\ConnectLife\usage.db` (override: env `CONNECTLIFE_DATA_DIR`); `run_dashboard.bat` hala `dashboard.log` ke folder sama. DB lama di-checkpoint, disalin (3878 baris, integrity_check ok), fail lama dipadam dari folder projek, dashboard di-restart dan `/api/usage` balas 200. Kod/venv/`.env` kekal dalam OneDrive. **Nota:** data baru TIDAK lagi di-sync/backup oleh OneDrive; buat salinan berkala jika perlu. Commit c06e015, sudah di-merge ke `main` dan di-push.

## 2026-12-16 — Paksi Y pada carta penggunaan

**Apa:** carta ada paksi Y tetap di kiri (jam: atas, tengah, 0) sejajar dengan dua garis grid; teks "Max ..." di atas kanan dibuang. Paksi dibulatkan ke jam genap (`Math.ceil(max / 7200) * 7200`) supaya garis tengah pun nombor bulat (Month minimum 4h, Year minimum 40h). **Kesan sampingan dibetulkan:** paksi makan ruang sehingga 31 lajur hari dan 12 bulan tergolek ke tepi pada fon 375px. Lebar lajur hari dipisahkan daripada lebar label (`contain: inline-size`, `flex-basis: 6px`), jurang Year 2px (skala 4px linter). Disemak pada 375px dan desktop: tiada skrol mendatar untuk Month dan Year, lint bersih.

## 2026-12-16 — Kadar tarif disahkan dengan bil sebenar

**Apa:** bil TNB Nov 2026 (kekal di luar repo; `*.pdf` di-gitignore) mengesahkan tiga komponen kadar asas. Rebat EEI (−RM0.225/kWh pada 276 kWh) tak ada dalam app, jadi kadar lalai terlalu tinggi ±2x untuk rumah ini. **Buat:** kadar user ditetapkan 21.9 sen (RM60.55 ÷ 276 kWh) melalui `/api/tariff`; nota dalam sheet Rate dikemas (EEI, AFA/SST >800 kWh) dan tak lagi kata sumber pihak ketiga. Purata bil enam bulan 22 hingga 24 sen/kWh; kos tambahan per kWh berubah ikut peringkat EEI, jadi angka ini purata bukan kadar tetap. Tiada data peribadi dari bil disalin ke repo.

## 2026-12-16 — Repo dijadikan public (README, lesen, bersih)

**Apa:** README + 2 screenshot (`docs/screenshots/`), `requirements.txt` (diuji pada venv bersih), `NOTICE.md`, `LICENSE` (MIT), `.env.example` dan semua komen kod diterjemah ke English. `.claude/` dibuang dari repo dan di-gitignore. `start_dashboard_silent.vbs` kira path sendiri (guna shortcut dalam Startup, bukan salinan). Deskripsi + 7 topik ditetapkan; repo ditukar ke PUBLIC atas arahan user.
**Kenapa:** user nak repo nampak profesional kepada orang luar. **Sejarah git:** 8 commit lama guna emel peribadi → ditulis semula kepada noreply GitHub (`filter-branch` + `push --force-with-lease`, sandaran dibuat dulu, kandungan fail sama). Hash commit bertukar; salinan clone lama perlu dipadam dan di-clone semula.
**Belum selesai:** 1 commit lama masih ada nama hos Tailscale (tailnet sahaja, risiko rendah). Commit lama dalam Melayu dibiarkan; mulai kini commit English. CLAUDE.md global kini ada bahagian "Standard profesional".

## 2026-12-16 — Tamat sesi: rombak UI, Usage dan anggaran kos

Sesi ini: restyle Sélune → Delivo, PWA + Tailscale untuk fon, logger penggunaan, rombak UI jadi app (tab, panel padat, sheet), terjemahan Inggeris, Usage Month/Year, anggaran kos TNB dan anggaran kasar Living room. Semua di-commit dan di-push (`1bac83f`). PROGRESS.md dikemaskini: tambah Status semasa / Keputusan tetap / Isu terbuka, entri 2026-11-26 dipindah ke arkib.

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

## Arkib

Entri 2026-11-26 (research feasibility, login, kawalan, dashboard asal, bug timer, auto-start, end-of-session) ada dalam [docs/PROGRESS-ARCHIVE.md](docs/PROGRESS-ARCHIVE.md) (24 entri).
