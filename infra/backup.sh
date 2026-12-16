#!/usr/bin/env bash
# backup.sh — copia lógica do banco (pg_dump -Fc) + contagem de linhas por tabela para conferir na restauração.
# Saída: backups/imobtop-<AAAAmmdd-HHMMSS>.dump e .contagem.tsv. Retenção: últimos $BACKUP_MANTER (padrão 14).
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env.exemplo; [ -f .env ] && source .env; set +a
DC=(docker compose --env-file .env -f infra/compose.yml)
mkdir -p backups
carimbo=$(date +%Y%m%d-%H%M%S)
arq="backups/imobtop-$carimbo.dump"
"${DC[@]}" exec -T postgres pg_dump -U "$PG_SUPER_USUARIO" -d "$PG_BANCO" -Fc > "$arq.parcial"
mv "$arq.parcial" "$arq"
"${DC[@]}" exec -T postgres psql -U "$PG_SUPER_USUARIO" -d "$PG_BANCO" -At -F $'\t' -c \
  "select table_name, (xpath('/row/n/text()', query_to_xml(format('select count(*) as n from imob.%I', table_name), false, true, '')))[1]::text
     from information_schema.tables where table_schema='imob' and table_type='BASE TABLE' order by 1" > "${arq%.dump}.contagem.tsv"
ls -1t backups/imobtop-*.dump | tail -n +$(( ${BACKUP_MANTER:-14} + 1 )) | while read -r velho; do
  rm -f "$velho" "${velho%.dump}.contagem.tsv"
done
echo "backup: $arq ($(du -h "$arq" | cut -f1), $(wc -l < "${arq%.dump}.contagem.tsv") tabelas)"
