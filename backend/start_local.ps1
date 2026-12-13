$ErrorActionPreference = 'Stop'

# Force DB_HOST/DB_* settings from backend/.env. Do not allow its cloud
# DATABASE_URL to redirect this development server to Neon.
$env:DATABASE_URL = ''
$env:CORS_ORIGINS = 'http://127.0.0.1:5175,http://localhost:5175'

$secretPath = Join-Path $PSScriptRoot '.dev-jwt-secret'
if (-not (Test-Path -LiteralPath $secretPath)) {
    $randomBytes = New-Object byte[] 48
    $randomGenerator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $randomGenerator.GetBytes($randomBytes)
    }
    finally {
        $randomGenerator.Dispose()
    }

    $localSecret = [Convert]::ToBase64String($randomBytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
    [System.IO.File]::WriteAllText($secretPath, $localSecret)
}

$env:JWT_SECRET_KEY = (Get-Content -LiteralPath $secretPath -Raw).Trim()
if ($env:JWT_SECRET_KEY.Length -lt 32) {
    throw 'The local JWT signing key is invalid. Remove backend/.dev-jwt-secret and start again.'
}

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Backend virtual environment not found. Create it and install backend/requirements.txt first.'
}

& $python -c "from app.db.config import get_database_url; url = get_database_url(); assert url.host in ('127.0.0.1', 'localhost', '::1') and url.database == 'ticket_booking', 'Refusing to start unless the target is local ticket_booking'; print('Using local PostgreSQL database:', url.database)"
if ($LASTEXITCODE -ne 0) {
    throw 'Local PostgreSQL configuration check failed.'
}

Write-Host 'Starting the PostgreSQL-backed API at http://127.0.0.1:8002'
& $python -m uvicorn main:app --host 127.0.0.1 --port 8002
