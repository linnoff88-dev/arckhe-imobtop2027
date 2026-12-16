#!/usr/bin/env bash
# Sobe o painel (next start) em segundo plano na porta WEB_PORTA; compila antes se preciso.
# Encerra antes QUALQUER "next start" desta porta (o PID do npx não basta: o servidor é processo filho).
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env.exemplo; [ -f .env ] && source .env; set +a
mkdir -p var
pkill -f "next start -p ${WEB_PORTA}" 2>/dev/null || true
# só o processo que escuta NESTA porta (nunca servidores de outros projetos)
for pid in $(ss -ltnpH "sport = :${WEB_PORTA}" | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u); do
  kill "$pid" 2>/dev/null || true
done
for _ in $(seq 1 20); do
  ss -ltn "sport = :${WEB_PORTA}" | grep -q LISTEN || break
  sleep 0.3
done
cd apps/web
[ -d .next ] || npx next build > ../../var/web-build.log 2>&1
nohup npx next start -p "$WEB_PORTA" > ../../var/web.log 2>&1 &
echo $! > ../../var/web.pid
cd ../..
for _ in $(seq 1 40); do
  curl -sf "localhost:$WEB_PORTA/entrar" > /dev/null && break
  sleep 0.5
done
echo "painel em http://localhost:$WEB_PORTA"
