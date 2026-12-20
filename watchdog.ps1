# Restarts the dashboard if nothing is listening on 127.0.0.1:5000.
# Run by a Windows scheduled task (see install_watchdog.ps1); safe to run by hand.
# Only a TCP connect is attempted, so the check never touches the ConnectLife cloud API.

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$dataDir = if ($env:CONNECTLIFE_DATA_DIR) { $env:CONNECTLIFE_DATA_DIR } else { Join-Path $env:LOCALAPPDATA 'ConnectLife' }
New-Item -ItemType Directory -Force -Path $dataDir | Out-Null
$log = Join-Path $dataDir 'watchdog.log'

function Test-Port {
    $c = New-Object System.Net.Sockets.TcpClient
    try {
        $iar = $c.BeginConnect('127.0.0.1', 5000, $null, $null)
        return ($iar.AsyncWaitHandle.WaitOne(2000) -and $c.Connected)
    } catch { return $false } finally { $c.Close() }
}

if (Test-Port) { exit 0 }

# Re-check once so a slow moment or a restart in progress is not treated as down.
Start-Sleep -Seconds 5
if (Test-Port) { exit 0 }

# Keep the log small.
if ((Test-Path $log) -and (Get-Item $log).Length -gt 200KB) {
    Get-Content $log -Tail 100 | Set-Content $log
}

Add-Content $log ("{0}  port 5000 down, restarting" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
Start-Process wscript.exe -ArgumentList ('"{0}"' -f (Join-Path $root 'start_dashboard_silent.vbs'))
