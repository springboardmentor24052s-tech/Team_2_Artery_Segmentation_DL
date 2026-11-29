$ErrorActionPreference = "Stop"

$backendDir = $PSScriptRoot
$repoRoot = Split-Path -Parent $backendDir
$python = Join-Path $repoRoot ".venv\Scripts\python.exe"
$envPath = Join-Path $backendDir ".env"
$exampleEnvPath = Join-Path $backendDir ".env.example"

if (-not (Test-Path $python)) {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if (-not $pythonCommand) {
        throw "Python was not found. Install Python or create the repository .venv."
    }
    $python = $pythonCommand.Source
}

$envLines = @()
if (Test-Path $envPath) {
    $envLines = @(Get-Content $envPath)
} elseif (Test-Path $exampleEnvPath) {
    $envLines = @(Get-Content $exampleEnvPath)
} else {
    throw "Backend environment template not found: $exampleEnvPath"
}

$secretConfigured = $false
for ($index = 0; $index -lt $envLines.Count; $index++) {
    if ($envLines[$index] -match '^\s*JWT_SECRET_KEY\s*=\s*(.+?)\s*$') {
        $secretConfigured = -not [string]::IsNullOrWhiteSpace($matches[1])
        break
    }
}

if (
    -not $secretConfigured -and
    [string]::IsNullOrWhiteSpace($env:JWT_SECRET_KEY)
) {
    $secretBytes = New-Object byte[] 48
    $random = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $random.GetBytes($secretBytes)
    } finally {
        $random.Dispose()
    }
    $secret = [Convert]::ToBase64String($secretBytes)
    $secretLineFound = $false
    for ($index = 0; $index -lt $envLines.Count; $index++) {
        if ($envLines[$index] -match '^\s*JWT_SECRET_KEY\s*=') {
            $envLines[$index] = "JWT_SECRET_KEY=$secret"
            $secretLineFound = $true
            break
        }
    }
    if (-not $secretLineFound) {
        $envLines += "JWT_SECRET_KEY=$secret"
    }
    [System.IO.File]::WriteAllLines(
        $envPath,
        [string[]]$envLines,
        [System.Text.UTF8Encoding]::new($false)
    )
}

foreach ($line in $envLines) {
    if ($line -match '^\s*([^#=\s]+)\s*=\s*(.*?)\s*$') {
        $key = $matches[1]
        $value = $matches[2]
        if (
            [string]::IsNullOrWhiteSpace(
                [System.Environment]::GetEnvironmentVariable(
                    $key,
                    [System.EnvironmentVariableTarget]::Process
                )
            )
        ) {
            [System.Environment]::SetEnvironmentVariable(
                $key,
                $value,
                [System.EnvironmentVariableTarget]::Process
            )
        }
    }
}

if ([string]::IsNullOrWhiteSpace($env:ARTERY_DATA_DIR)) {
    $env:ARTERY_DATA_DIR = Join-Path $backendDir "data"
}
if ([string]::IsNullOrWhiteSpace($env:FRONTEND_ORIGINS)) {
    $env:FRONTEND_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
}

Push-Location $backendDir
try {
    & $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
    if ($LASTEXITCODE -ne 0) {
        throw "The local backend stopped with exit code $LASTEXITCODE."
    }
} finally {
    Pop-Location
}
