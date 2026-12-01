#!/usr/bin/env bash
# ============================================================
#  auditor-ssdf — sobe tudo com Docker, de forma automática.
#
#  Uso:
#    ./start.sh                 sobe o sistema (SQLite + IA mock) e abre o navegador
#    ./start.sh --ollama        liga a IA local (container Ollama) e baixa o modelo
#    ./start.sh --postgres      usa PostgreSQL em vez de SQLite
#    ./start.sh --mock          volta para o padrão (sem IA, SQLite)
#    ./start.sh stop            para os containers (dados preservados)
#    ./start.sh restart         reinicia
#    ./start.sh logs            acompanha os logs
#    ./start.sh status          mostra os containers
#    ./start.sh reset           APAGA containers e volumes (dados!) e sobe do zero
#
#  As escolhas (--ollama / --postgres) ficam salvas em app/.env,
#  então nas próximas vezes basta rodar ./start.sh
# ============================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="$ROOT/app"
ENV_FILE="$APP/.env"

# ---------- saída colorida ----------
if [ -t 1 ]; then B=$'\e[1m'; G=$'\e[32m'; Y=$'\e[33m'; R=$'\e[31m'; C=$'\e[36m'; N=$'\e[0m'; else B=; G=; Y=; R=; C=; N=; fi
info() { printf '%s==>%s %s\n' "$C" "$N" "$*"; }
ok()   { printf '%s ✔ %s %s\n' "$G" "$N" "$*"; }
warn() { printf '%s ! %s %s\n' "$Y" "$N" "$*"; }
die()  { printf '%s ✘ %s %s\n' "$R" "$N" "$*" >&2; exit 1; }

# ---------- argumentos ----------
ACTION=up
USE_OLLAMA=0; USE_POSTGRES=0; USE_MOCK=0; OPEN_BROWSER=1
for a in "$@"; do
  case "$a" in
    up|start) ACTION=up ;;
    stop|down) ACTION=stop ;;
    restart) ACTION=restart ;;
    logs) ACTION=logs ;;
    status|ps) ACTION=status ;;
    reset) ACTION=reset ;;
    --ollama) USE_OLLAMA=1 ;;
    --postgres) USE_POSTGRES=1 ;;
    --mock) USE_MOCK=1 ;;
    --no-browser) OPEN_BROWSER=0 ;;
    -h|--help) sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) die "Opção desconhecida: $a (use --help)" ;;
  esac
done

# ---------- .env ----------
get_env() { # get_env CHAVE PADRAO
  local v
  v="$(grep -E "^$1=" "$ENV_FILE" 2>/dev/null | tail -n1 | cut -d= -f2- | tr -d '\r' || true)"
  printf '%s' "${v:-$2}"
}
set_env() { # set_env CHAVE VALOR  (substitui ou acrescenta)
  local tmp; tmp="$(mktemp)"
  grep -vE "^$1=" "$ENV_FILE" > "$tmp" || true
  printf '%s=%s\n' "$1" "$2" >> "$tmp"
  cat "$tmp" > "$ENV_FILE"; rm -f "$tmp"
}
add_profile() {
  local p; p="$(get_env COMPOSE_PROFILES '')"
  case ",$p," in *",$1,"*) ;; *) set_env COMPOSE_PROFILES "${p:+$p,}$1" ;; esac
}

ensure_env() {
  if [ ! -f "$ENV_FILE" ]; then
    cp "$APP/.env.example" "$ENV_FILE"
    ok "Criado app/.env a partir do .env.example"
  fi
  if [ "$USE_MOCK" = 1 ]; then
    set_env LLM_PROVIDER mock
    set_env COMPOSE_PROFILES ""
    set_env DATABASE_URL "sqlite:////srv/data/ssdf.db"
    ok "Configuração padrão restaurada (IA mock, SQLite)"
  fi
  if [ "$USE_OLLAMA" = 1 ]; then
    add_profile ollama
    set_env LLM_PROVIDER ollama
    set_env OLLAMA_URL "http://ollama:11434"
    ok "IA local (Ollama) ativada — modelo: $(get_env LLM_MODEL qwen2.5:7b)"
  fi
  if [ "$USE_POSTGRES" = 1 ]; then
    add_profile postgres
    set_env DATABASE_URL "postgresql+psycopg://ssdf:$(get_env POSTGRES_PASSWORD ssdf)@db:5432/ssdf"
    ok "PostgreSQL ativado"
  fi
}

# ---------- Docker ----------
find_compose() {
  if docker compose version >/dev/null 2>&1; then COMPOSE=(docker compose)
  elif command -v docker-compose >/dev/null 2>&1; then COMPOSE=(docker-compose)
  else die "Docker Compose não encontrado. Instale o Docker Desktop (Windows/macOS) ou o plugin docker-compose (Linux)."
  fi
}

ensure_docker() {
  command -v docker >/dev/null 2>&1 || die "Docker não está instalado. Baixe em https://docs.docker.com/get-docker/"
  if docker info >/dev/null 2>&1; then ok "Docker em execução"; return; fi

  info "Docker não está rodando, tentando iniciar..."
  case "$(uname -s)" in
    Darwin) open -ga Docker 2>/dev/null || true ;;
    Linux)
      if grep -qi microsoft /proc/version 2>/dev/null; then
        warn "WSL detectado: abra o Docker Desktop no Windows (com integração WSL ativada)."
      elif command -v systemctl >/dev/null 2>&1; then
        sudo systemctl start docker 2>/dev/null || true
      elif command -v service >/dev/null 2>&1; then
        sudo service docker start 2>/dev/null || true
      fi ;;
  esac
  for _ in $(seq 1 60); do
    docker info >/dev/null 2>&1 && { ok "Docker em execução"; return; }
    sleep 2
  done
  if docker info 2>&1 | grep -qi "permission denied"; then
    die "Sem permissão no Docker. Rode: sudo usermod -aG docker \$USER  (e faça logout/login)"
  fi
  die "Não consegui falar com o Docker. Inicie o Docker manualmente e rode o script de novo."
}

compose() { (cd "$APP" && "${COMPOSE[@]}" "$@"); }

# ---------- utilidades ----------
http_ok() {
  if command -v curl >/dev/null 2>&1; then curl -fsS -o /dev/null --max-time 3 "$1" 2>/dev/null
  elif command -v wget >/dev/null 2>&1; then wget -q -O /dev/null -T 3 "$1" 2>/dev/null
  else python3 -c "import urllib.request,sys; urllib.request.urlopen(sys.argv[1], timeout=3)" "$1" >/dev/null 2>&1
  fi
}

port_busy() {
  if command -v ss >/dev/null 2>&1; then ss -ltn 2>/dev/null | awk '{print $4}' | grep -qE "[:.]$1\$"
  elif command -v lsof >/dev/null 2>&1; then lsof -iTCP:"$1" -sTCP:LISTEN >/dev/null 2>&1
  else return 1
  fi
}

open_browser() {
  [ "$OPEN_BROWSER" = 1 ] || return 0
  if command -v xdg-open >/dev/null 2>&1 && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then xdg-open "$1" >/dev/null 2>&1 &
  elif command -v open >/dev/null 2>&1 && [ "$(uname -s)" = Darwin ]; then open "$1"
  elif command -v wslview >/dev/null 2>&1; then wslview "$1"
  elif command -v cmd.exe >/dev/null 2>&1; then cmd.exe /c start "$1" >/dev/null 2>&1
  fi || true
}

wait_ready() {
  local url="$1" i
  info "Aguardando o sistema ficar pronto..."
  for i in $(seq 1 90); do
    if http_ok "$url"; then return 0; fi
    sleep 2
  done
  return 1
}

pull_model() {
  local model; model="$(get_env LLM_MODEL qwen2.5:7b)"
  info "Verificando o modelo '$model' no Ollama..."
  for _ in $(seq 1 30); do compose exec -T ollama ollama list >/dev/null 2>&1 && break; sleep 2; done
  if compose exec -T ollama ollama list 2>/dev/null | awk 'NR>1{print $1}' | grep -qx "$model\(:latest\)\{0,1\}"; then
    ok "Modelo '$model' já está disponível"
  else
    info "Baixando '$model' (pode levar vários minutos na primeira vez)..."
    compose exec -T ollama ollama pull "$model" || warn "Falha ao baixar o modelo. O sistema usa o mock como reserva."
  fi
}

# ---------- ações ----------
do_up() {
  ensure_env
  local port; port="$(get_env WEB_PORT 8080)"
  local url="http://localhost:$port"

  if port_busy "$port" && ! compose ps --status running -q web 2>/dev/null | grep -q .; then
    die "A porta $port já está em uso por outro programa. Mude WEB_PORT em app/.env e rode de novo."
  fi

  info "Construindo e subindo os containers (a primeira vez demora alguns minutos)..."
  compose up -d --build --remove-orphans

  case ",$(get_env COMPOSE_PROFILES ''),"  in *,ollama,*) pull_model ;; esac

  if wait_ready "$url/api/health"; then
    echo
    ok "${B}auditor-ssdf no ar:${N} ${B}$url${N}"
    printf '    IA: %s | Banco: %s\n' "$(get_env LLM_PROVIDER mock)" \
      "$(case "$(get_env DATABASE_URL sqlite)" in postgres*) echo PostgreSQL;; *) echo SQLite;; esac)"
    printf '    Parar: ./start.sh stop   |   Logs: ./start.sh logs\n\n'
    open_browser "$url"
  else
    warn "O sistema não respondeu a tempo. Últimos logs:"
    compose logs --tail 40
    exit 1
  fi
}

find_compose
case "$ACTION" in
  up)      ensure_docker; do_up ;;
  stop)    ensure_docker; compose stop; ok "Containers parados (dados preservados)" ;;
  restart) ensure_docker; compose stop; do_up ;;
  logs)    ensure_docker; compose logs -f --tail 100 ;;
  status)  ensure_docker; compose ps ;;
  reset)
    ensure_docker
    printf '%sIsto apaga TODOS os dados (avaliações, uploads, banco). Continuar? [s/N] %s' "$Y" "$N"
    read -r ans; case "$ans" in s|S|sim|SIM) ;; *) echo "Cancelado."; exit 0 ;; esac
    compose --profile ollama --profile postgres down -v --remove-orphans
    do_up ;;
esac
