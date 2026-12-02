$ErrorActionPreference = "Stop"

$root = $PSScriptRoot
$python = Join-Path $root "backend\venv\Scripts\python.exe"
$backendDir = Join-Path $root "backend"
$frontendDir = Join-Path $root "frontend"

if (-not (Test-Path $python)) {
    throw "Python environment not found at $python. Create it with: cd backend; python -m venv venv; .\venv\Scripts\pip.exe install -r requirements.txt"
}

$processes = @()

try {
    $backend = Start-Process -FilePath $python -ArgumentList @(
        "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"
    ) -WorkingDirectory $backendDir -PassThru -NoNewWindow
    $processes += $backend

    $frontend = Start-Process -FilePath $python -ArgumentList @(
        "-m", "http.server", "5500", "--bind", "127.0.0.1"
    ) -WorkingDirectory $frontendDir -PassThru -NoNewWindow
    $processes += $frontend

    Write-Host "Backend:  http://localhost:8000"
    Write-Host "Frontend: http://localhost:5500"
    Write-Host "Press Ctrl+C to stop both servers."

    while ($true) {
        foreach ($process in $processes) {
            $process.Refresh()
            if ($process.HasExited) {
                throw "A server stopped unexpectedly (process $($process.Id), exit code $($process.ExitCode))."
            }
        }
        Start-Sleep -Seconds 1
    }
}
finally {
    foreach ($process in $processes) {
        $process.Refresh()
        if (-not $process.HasExited) {
            Stop-Process -Id $process.Id -ErrorAction SilentlyContinue
        }
    }
}
