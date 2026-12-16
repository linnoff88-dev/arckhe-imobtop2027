#!/usr/bin/env bash
# restaurar.sh --verificar [arquivo.dump]
#   Restaura num banco TEMPORÁRIO (imobtop_verif) e compara a contagem de linhas de cada tabela com a
#   gravada no backup. Não toca no banco em uso. Sucesso → "restauração conferida".
# restaurar.sh --substituir arquivo.dump   (destrutivo: só com autorização; pede confirmação digitada)
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env.exemplo; [ -f .env ] && source .env; set +a
DC=(docker compose --env-file .env -f infra/compose.yml)
modo="${1:---verificar}"
arq="${2:-$(ls -1t backups/imobtop-*.dump 2>/dev/null | head -1)}"
[ -n "$arq" ] && [ -f "$arq" ] || { echo "restaurar: nenhum backup encontrado" >&2; exit 1; }
contagem="${arq%.dump}.contagem.tsv"
psql_() { "${DC[@]}" exec -T postgres psql -U "$PG_SUPER_USUARIO" -v ON_ERROR_STOP=1 "$@"; }

if [ "$modo" = "--verificar" ]; then
  alvo=imobtop_verif
  psql_ -d postgres -qc "drop database if exists $alvo" -c "create database $alvo"
  "${DC[@]}" exec -T postgres pg_restore -U "$PG_SUPER_USUARIO" -d "$alvo" --no-owner --role="$PG_SUPER_USUARIO" < "$arq" 2>/tmp/restaurar.$$ || {
    echo "pg_restore com erros:"; tail -5 /tmp/restaurar.$$; rm -f /tmp/restaurar.$$; exit 1; }
  rm -f /tmp/restaurar.$$
  obtida=$(psql_ -d "$alvo" -At -F $'\t' -c \
    "select table_name, (xpath('/row/n/text()', query_to_xml(format('select count(*) as n from imob.%I', table_name), false, true, '')))[1]::text
       from information_schema.tables where table_schema='imob' and table_type='BASE TABLE' order by 1")
  psql_ -d postgres -qc "drop database $alvo"
  if diff <(cat "$contagem") <(echo "$obtida") > /dev/null; then
    echo "$(wc -l < "$contagem") tabelas, $(awk -F'\t' '{s+=$2} END {print s}' "$contagem") linhas iguais ao backup"
    echo "restauração conferida"
  else
    echo "DIVERGÊNCIA entre backup e restauração:"; diff <(cat "$contagem") <(echo "$obtida") || true; exit 1
  fi
elif [ "$modo" = "--substituir" ]; then
  read -r -p "Isto APAGA o banco $PG_BANCO e restaura $arq. Digite o nome do banco para confirmar: " conf
  [ "$conf" = "$PG_BANCO" ] || { echo "cancelado"; exit 1; }
  "${DC[@]}" exec -T postgres pg_restore -U "$PG_SUPER_USUARIO" -d "$PG_BANCO" --clean --if-exists < "$arq"
  echo "restaurado: $arq"
else
  echo "uso: restaurar.sh --verificar [arquivo] | --substituir arquivo" >&2; exit 2
fi
