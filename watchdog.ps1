# Restarts the dashboard if it does not answer on 127.0.0.1:5000, whether it died or froze.
# Run by a Windows scheduled task (see install_watchdog.ps1); safe to run by hand.
# Only a static file is requested, so the check never touches the ConnectLife cloud API.

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$dataDir = if ($env:CONNECTLIFE_DATA_DIR) { $env:CONNECTLIFE_DATA_DIR } else { Join-Path $env:LOCALAPPDATA 'ConnectLife' }
New-Item -ItemType Directory -Force -Path $dataDir | Out-Null
$log = Join-Path $dataDir 'watchdog.log'

# A frozen server can still accept TCP connections, so ask for a real HTTP answer.
function Test-Dashboard {
    $response = $null
    try {
        $request = [System.Net.WebRequest]::Create('http://127.0.0.1:5000/manifest.webmanifest')
        $request.Proxy = $null
        $request.Timeout = 10000
        $response = $request.GetResponse()
        return $true
    } catch { return $false } finally { if ($response) { $response.Close() } }
}

# This project's dashboard only: the venv launcher running app.py, plus the interpreter it spawns.
function Get-DashboardProcess {
    $venv = Join-Path $root 'venv\Scripts\'
    $all = @(Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" |
        Where-Object { $_.CommandLine -like '*app.py*' })
    $launchers = @($all | Where-Object {
        $_.ExecutablePath -and $_.ExecutablePath.StartsWith($venv, [StringComparison]::OrdinalIgnoreCase) })
    $ids = @($launchers | ForEach-Object { $_.ProcessId })
    $launchers + @($all | Where-Object { $ids -contains $_.ParentProcessId -and $ids -notcontains $_.ProcessId })
}

# Optional remote access: keep the Cloudflare Tunnel running if this PC has a config for it.
$tunnelDir = Join-Path $env:USERPROFILE '.cloudflared'
$tunnelExe = Join-Path $tunnelDir 'cloudflared.exe'
$tunnelConfig = Join-Path $tunnelDir 'aircond.yml'
if ((Test-Path $tunnelExe) -and (Test-Path $tunnelConfig)) {
    $running = Get-CimInstance Win32_Process -Filter "Name='cloudflared.exe'" |
        Where-Object { $_.CommandLine -like '*aircond.yml*' }
    if (-not $running) {
        Add-Content $log ("{0}  tunnel down, starting" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
        Start-Process $tunnelExe -WindowStyle Hidden -ArgumentList ('tunnel --config "{0}" run' -f $tunnelConfig)
    }
}

if (Test-Dashboard) { exit 0 }

# Re-check once so a slow moment or a restart in progress is not treated as down.
Start-Sleep -Seconds 5
if (Test-Dashboard) { exit 0 }

# Start-up can take about a minute after a reboot: leave a young process alone.
$old = @(Get-DashboardProcess)
if ($old | Where-Object { $_.CreationDate -gt (Get-Date).AddMinutes(-2) }) { exit 0 }

# Keep the log small.
if ((Test-Path $log) -and (Get-Item $log).Length -gt 200KB) {
    Get-Content $log -Tail 100 | Set-Content $log
}

# A frozen server keeps the port and the log file open, so a new one cannot start until it is gone.
if ($old) {
    $ids = @($old | ForEach-Object { $_.ProcessId })
    Add-Content $log ("{0}  dashboard frozen, stopping PID {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), ($ids -join ', '))
    Stop-Process -Id $ids -Force -ErrorAction SilentlyContinue
    Wait-Process -Id $ids -Timeout 10 -ErrorAction SilentlyContinue
}

Add-Content $log ("{0}  dashboard down, restarting" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
Start-Process wscript.exe -ArgumentList ('"{0}"' -f (Join-Path $root 'start_dashboard_silent.vbs'))
