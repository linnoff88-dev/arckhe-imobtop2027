SHELL := /bin/bash
PY := uv run python
COMPOSE := docker compose --env-file .env -f infra/compose.yml
include .env.exemplo
-include .env
export

# Sem .env, o make cria o arquivo e recomeça já com os segredos novos. Sem isto, o primeiro comando
# criaria o banco com as senhas de exemplo e a API usaria as novas.
.env:
	@python3 scripts/criar_env.py

.PHONY: env subir descer api migrar status-migracoes teste teste-rapido teste-isolamento \
        sql-sem-contexto tabelas-sem-politica motor-sem-rede semear-demo \
        web-deps web-build web-fundo worker worker-fundo demo

env:
	@python3 scripts/criar_env.py

subir: env
	$(COMPOSE) up -d --wait postgres
	$(PY) scripts/migrar.py
	@$(MAKE) --no-print-directory api-fundo

descer:
	-@test -f var/api.pid && kill $$(cat var/api.pid) 2>/dev/null; rm -f var/api.pid
	$(COMPOSE) down

api:
	uv run uvicorn apps.api.main:app --host 127.0.0.1 --port $(API_PORTA) --reload

api-fundo:
	@mkdir -p var
	@-test -f var/api.pid && kill $$(cat var/api.pid) 2>/dev/null; true
	@nohup uv run uvicorn apps.api.main:app --host 127.0.0.1 --port $(API_PORTA) > var/api.log 2>&1 & echo $$! > var/api.pid
	@for i in $$(seq 1 30); do curl -sf localhost:$(API_PORTA)/saude >/dev/null && break; sleep 0.5; done
	@curl -s localhost:$(API_PORTA)/saude; echo
	@curl -s localhost:$(API_PORTA)/saude | grep -q '"ok":true' || { echo "ERRO: a API não respondeu ou não acessou o banco. Veja var/api.log"; exit 1; }

migrar: env
	$(PY) scripts/migrar.py

status-migracoes:
	$(PY) scripts/migrar.py --status

sql-sem-contexto:
	$(PY) scripts/sql_sem_contexto.py

tabelas-sem-politica:
	@$(PY) scripts/tabelas_sem_politica.py

teste-isolamento:
	uv run pytest tests/isolamento

teste-rapido:
	uv run pytest -x

teste:
	uv run pytest

teste-modulos:
	uv run pytest tests/nucleo/test_modulos.py

teste-vigia-do-vigia:
	uv run pytest tests/vigia/test_vigia_do_vigia.py

e2e-reinicio:
	$(PY) scripts/e2e_reinicio.py

vigia:
	$(PY) -m modulos.vigia.vigia

conferir-vigia:
	$(PY) -m modulos.vigia.vigia --conferir

motor-sem-rede:
	$(PY) scripts/motor_sem_rede.py

backup:
	infra/backup.sh

restaurar-verificar:
	infra/restaurar.sh --verificar

web-fundo:
	@scripts/web_fundo.sh

# E2E usa o banco de testes (a API sobe apontando para ele).
e2e-painel-base: PG_BANCO = imobtop_teste
e2e-painel-base: migrar api-fundo web-fundo
	IMOB_E2E=1 uv run pytest tests/e2e/test_painel_base.py

e2e-painel: PG_BANCO = imobtop_teste
e2e-painel: migrar api-fundo web-fundo
	IMOB_E2E=1 uv run pytest tests/e2e/test_painel_base.py tests/e2e/test_painel_telas.py

# Dependências do painel (só baixa quando faltam)
web-deps:
	cd apps/web && { [ -x node_modules/.bin/next ] || npm ci --no-audit --no-fund; }

web-build: web-deps
	cd apps/web && npx next build

worker:
	$(PY) -m apps.worker.main

worker-fundo:
	@mkdir -p var
	@-test -f var/worker.pid && kill $$(cat var/worker.pid) 2>/dev/null; true
	@nohup $(PY) -m apps.worker.main > var/worker.log 2>&1 & echo $$! > var/worker.pid

# Demonstração inteira, do zero: banco, API, dados fictícios, painel e atendente simulado.
demo: subir semear-demo web-build web-fundo worker-fundo
	@echo
	@echo "Converse com o atendente simulado: http://localhost:$(API_PORTA)/demo"
	@echo "Painel da imobiliária:            http://localhost:$(WEB_PORTA)"
	@echo "Entrar no painel: dono@demo.local (a senha é a DEMO_SENHA do arquivo .env)"

auditoria-demo:
	$(PY) scripts/auditoria_demo.py

semear-demo:
	$(PY) scripts/semear_demo.py

numeros-ficticios:
	@$(PY) scripts/verificar_telas.py numeros

botoes-mortos:
	@$(PY) scripts/verificar_telas.py botoes

MOTOR ?= simulado
avaliar:
	MOTOR=$(MOTOR) $(PY) scripts/avaliar.py

avaliar-injecao:
	MOTOR=$(MOTOR) $(PY) scripts/avaliar.py --injecao

e2e-cenario:
	uv run pytest tests/cenario/test_cenario.py::test_cenario_10_passos -s -q

# Cenários de falha do MVP (CRITERIOS §9): provedor fora, canal fora, webhook duplicado, imóvel indisponível
# entre recomendação e agendamento, cancelamento, humano assume, orçamento acaba, worker reinicia no envio.
e2e-falhas:
	uv run pytest -q \
	  "tests/cenario/test_cenario.py::test_falha_imovel_fica_indisponivel_entre_recomendacao_e_agendamento" \
	  "tests/cenario/test_cenario.py::test_falha_cliente_cancela_visita_e_horario_volta" \
	  "tests/cenario/test_cenario.py::test_falha_lembrete_de_visita_cancelada_nao_sai" \
	  "tests/atendimento/test_atendimento.py::test_motor_fora_do_ar_passa_a_humano" \
	  "tests/canais/test_canais.py::test_meta_recusa_nao_duplica" \
	  "tests/vigia/test_retomada.py::test_falha_certa_reenvia_sem_duplicar" \
	  "tests/canais/test_canais.py::test_webhook_repetido_nao_duplica_mensagem_nem_lead" \
	  "tests/atendimento/test_atendimento.py::test_humano_no_controle_ia_nao_responde" \
	  "tests/atendimento/test_atendimento.py::test_orcamento_estourado_passa_a_humano" \
	  "tests/vigia/test_retomada.py::test_worker_morto_efeito_unico"

procurar-segredos:
	@$(PY) scripts/procurar_segredos.py
