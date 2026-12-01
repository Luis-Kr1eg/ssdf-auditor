# ============================================================
#  auditor-ssdf - sobe tudo com Docker no Windows (chamado pelo start.bat).
#
#  Uso:
#    start.bat                 sobe o sistema e abre o navegador
#    start.bat stop            para os containers (dados preservados)
#    start.bat restart         reinicia
#    start.bat logs            acompanha os logs (Ctrl+C para sair)
#    start.bat status          mostra os containers
#    start.bat reset           APAGA containers e dados e sobe do zero
#    start.bat -Ollama         liga a IA local (container Ollama)
#    start.bat -Postgres       usa PostgreSQL em vez de SQLite
#    start.bat -Mock           volta para o modo sem IA
#    start.bat -NoBrowser      nao abre o navegador
#
#  A chave do Gemini e as demais opcoes ficam em app\.env.
# ============================================================
param(
  [Parameter(Position = 0)][string]$Action = "up",
  [switch]$Ollama, [switch]$Postgres, [switch]$Mock, [switch]$NoBrowser, [switch]$Help
)
$ErrorActionPreference = "Continue"
$Root = $PSScriptRoot
$App = Join-Path $Root "app"
$EnvFile = Join-Path $App ".env"

function Info($m) { Write-Host "==> $m" -ForegroundColor Cyan }
function Ok($m)   { Write-Host " OK $m" -ForegroundColor Green }
function Warn($m) { Write-Host " !  $m" -ForegroundColor Yellow }
function Die($m)  { Write-Host " X  $m" -ForegroundColor Red; exit 1 }

if ($Help -or $Action -in @("-h", "--help", "help", "/?")) {
  Get-Content $PSCommandPath -TotalCount 16 | Select-Object -Skip 1 | ForEach-Object { $_ -replace '^#\s?', '' }
  exit 0
}
$Action = $Action.ToLower()
if ($Action -in @("start")) { $Action = "up" }
if ($Action -in @("down")) { $Action = "stop" }
if ($Action -in @("ps")) { $Action = "status" }
if ($Action -notin @("up", "stop", "restart", "logs", "status", "reset")) { Die "Opcao desconhecida: $Action (use start.bat help)" }

# ---------- .env (le e grava sem nunca mostrar o conteudo) ----------
function Get-EnvValue([string]$Key, [string]$Default = "") {
  if (-not (Test-Path $EnvFile)) { return $Default }
  $line = Get-Content $EnvFile | Where-Object { $_ -match "^$Key=" } | Select-Object -Last 1
  if ($line) { $v = ($line -split "=", 2)[1].Trim(); if ($v) { return $v } }
  return $Default
}
function Set-EnvValue([string]$Key, [string]$Value) {
  $lines = @(Get-Content $EnvFile | Where-Object { $_ -notmatch "^$Key=" })
  $lines += "$Key=$Value"
  [System.IO.File]::WriteAllLines($EnvFile, $lines, (New-Object System.Text.UTF8Encoding $false))
}
function Add-Profile([string]$Name) {
  $p = Get-EnvValue "COMPOSE_PROFILES"
  $list = @($p -split "," | Where-Object { $_ })
  if ($list -notcontains $Name) { Set-EnvValue "COMPOSE_PROFILES" (($list + $Name) -join ",") }
}
function Initialize-Env {
  if (-not (Test-Path $EnvFile)) {
    Copy-Item (Join-Path $App ".env.example") $EnvFile
    Ok "Criado app\.env a partir do .env.example (coloque sua chave do Gemini nele para usar a IA)"
  }
  if ($Mock) {
    Set-EnvValue "LLM_PROVIDER" "mock"; Set-EnvValue "COMPOSE_PROFILES" ""; Set-EnvValue "DATABASE_URL" "sqlite:////srv/data/ssdf.db"
    Ok "Modo sem IA (mock) e SQLite"
  }
  if ($Ollama) {
    Add-Profile "ollama"; Set-EnvValue "LLM_PROVIDER" "ollama"; Set-EnvValue "OLLAMA_URL" "http://ollama:11434"
    Ok "IA local (Ollama) ativada"
  }
  if ($Postgres) {
    Add-Profile "postgres"; Set-EnvValue "DATABASE_URL" ("postgresql+psycopg://ssdf:{0}@db:5432/ssdf" -f (Get-EnvValue "POSTGRES_PASSWORD" "ssdf"))
    Ok "PostgreSQL ativado"
  }
}

# ---------- Docker ----------
function Test-Docker { $null = & docker info 2>&1; return ($LASTEXITCODE -eq 0) }
function Initialize-Docker {
  if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Die "Docker nao esta instalado. Baixe o Docker Desktop em https://www.docker.com/products/docker-desktop/"
  }
  if (Test-Docker) { Ok "Docker em execucao"; return }
  Info "Docker nao esta rodando, abrindo o Docker Desktop..."
  $exe = @("$env:ProgramFiles\Docker\Docker\Docker Desktop.exe", "$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe",
           "$env:LOCALAPPDATA\Docker\Docker Desktop.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
  if ($exe) { Start-Process $exe } else { Warn "Nao achei o Docker Desktop; abra-o manualmente." }
  for ($i = 0; $i -lt 90; $i++) {
    if (Test-Docker) { Ok "Docker em execucao"; return }
    Start-Sleep -Seconds 2
  }
  Die "O Docker nao respondeu. Abra o Docker Desktop, espere ficar verde e rode start.bat de novo."
}
function Invoke-Compose {
  Push-Location $App
  try { & docker compose @args; if ($LASTEXITCODE -ne 0) { throw "docker compose $($args -join ' ') falhou" } }
  finally { Pop-Location }
}

function Test-Http([string]$Url) {
  try { Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3 | Out-Null; return $true } catch { return $false }
}

function Start-App {
  Initialize-Env
  $port = Get-EnvValue "WEB_PORT" "8080"
  $url = "http://localhost:$port"
  Info "Construindo e subindo os containers (a primeira vez demora alguns minutos)..."
  try { Invoke-Compose up -d --build --remove-orphans } catch { Die "$_. Se a porta $port estiver em uso, mude WEB_PORT em app\.env." }

  if ((Get-EnvValue "COMPOSE_PROFILES") -split "," -contains "ollama") {
    $model = Get-EnvValue "LLM_MODEL" "qwen2.5:7b"
    Info "Baixando o modelo '$model' no Ollama, se ainda nao existir (pode demorar)..."
    try { Invoke-Compose exec -T ollama ollama pull $model } catch { Warn "Falha ao baixar o modelo; o sistema usa o modo sem IA como reserva." }
  }

  Info "Aguardando o sistema ficar pronto..."
  for ($i = 0; $i -lt 90; $i++) {
    if (Test-Http "$url/api/health") {
      Write-Host ""
      Ok "auditor-ssdf no ar: $url"
      Write-Host ("    IA: {0}   |   Parar: start.bat stop   |   Logs: start.bat logs" -f (Get-EnvValue "LLM_PROVIDER" "mock"))
      Write-Host ""
      if (-not $NoBrowser) { Start-Process $url }
      return
    }
    Start-Sleep -Seconds 2
  }
  Warn "O sistema nao respondeu a tempo. Ultimos logs:"
  Invoke-Compose logs --tail 40
  exit 1
}

Initialize-Docker
switch ($Action) {
  "up"      { Start-App }
  "stop"    { Invoke-Compose stop; Ok "Containers parados (dados preservados)" }
  "restart" { Invoke-Compose stop; Start-App }
  "logs"    { Invoke-Compose logs -f --tail 100 }
  "status"  { Invoke-Compose ps }
  "reset"   {
    $ans = Read-Host "Isto apaga TODOS os dados (avaliacoes, documentos, banco). Digite SIM para continuar"
    if ($ans -ne "SIM") { Write-Host "Cancelado."; exit 0 }
    Invoke-Compose --profile ollama --profile postgres down -v --remove-orphans
    Start-App
  }
}
