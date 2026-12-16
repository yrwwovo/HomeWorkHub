param([ValidateSet("init","web","proxy","backup","watch","check","snapshot")] [string]$Mode="web")
$ErrorActionPreference="Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:HUB_ENV="production"
$env:PORT="5000"
$py=Join-Path $PWD ".venv/Scripts/python.exe"
foreach ($key in "PUBLIC_HOST","HUB_INSTANCE","BACKUP_ROOT","SECRET_KEY","ADMIN_PASSWORD"){
    if (-not [Environment]::GetEnvironmentVariable($key)){throw "Missing $key"}
}
if ($Mode -eq "proxy"){
    Remove-Item Env:ADMIN_PASSWORD,Env:SECRET_KEY
    caddy run --config deploy/Caddyfile --adapter caddyfile
} elseif ($Mode -eq "web"){
    & $py -m flask --app wsgi:app init-db
    if ($LASTEXITCODE -ne 0){throw "Initialization failed"}
    & $py wsgi.py
} else {
    $cmd=@{init="init-db";backup="backup-loop";watch="storage-watch";check="storage-check";snapshot="backup"}
    & $py -m flask --app wsgi:app $cmd[$Mode]
}
if ($LASTEXITCODE -ne 0){throw "HomeworkHub command failed"}
