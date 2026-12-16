# Imobiliária 24h (imobtop2027) — AI customer service for real estate agencies

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Imobiliária 24h](guia/assets/banner-en.jpg)](https://inematds.github.io/imobtop2027/guia/en/)

## 📖 User guide

Start with the nontechnical guide at **https://inematds.github.io/imobtop2027/guia/en/**

> **Status as of 14/12/2026. The MVP (phases F1 and F2) has been built and tested in development using a
> simulated AI engine and simulated channels.** The project is still in development. Live WhatsApp, a paid
> model, and a pilot agency are pending the decisions P-01 through P-04 in
> [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md).

## What it is

An AI assistant for real estate agencies that answers questions on WhatsApp and website chat 24 hours a day.
It searches property listings, recommends only available properties, schedules viewings, and hands customers
off to the next agent in rotation. Before each reply goes out, a validator checks the price, property code,
date, and link against the database. The team can monitor everything in a dashboard and choose what the AI
can do on its own. The project gives you a starting point for building your own system. It currently runs on
your computer with simulated AI and WhatsApp. [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md) explains what still
needs to happen before you can serve real customers.

Plaza (Maya) is the functional reference. This is an original, modular product built without third-party
code, branding, or materials from that reference. The original mission is in [`MISSAO.md`](MISSAO.md).
Leave that file unchanged.

## What already works

| Component | What it does | Evidence |
|---|---|---|
| Multi-tenant core | Login, roles (read-only, agent, manager, owner), modules that can be enabled per agency, a hash-chained audit trail, and a global operator dashboard | Isolation across **32 tables** prevents agencies from reading or changing each other’s data (`make teste-isolamento`) |
| Properties | Property listing management, CSV imports, and VRSync XML imports (Viva Real/ZAP) | Only available properties are shown to customers |
| Customer service | Orchestrator, AI agent with tools, and final response validator | Every number, code, date, time, and link in a reply must come from database results retrieved during that conversation. The validator checks prices against the cited property. If validation fails, the system blocks the reply and hands the conversation to an agent. Tested against 17 types of fabricated information and 60 conversations (`TESTES.md`) |
| CRM and scheduling | Round-robin agent assignment with a recorded rationale, conflict-free viewings, and reminders sent once | `tests/crm`, `tests/agenda` |
| Channels | Official WhatsApp (Cloud), Evolution, website chat, and team Telegram with a “Take over conversation” action | Tested against simulated servers |
| Dashboard | 11 screens (conversations, leads, calendar, properties, approvals, autonomy, usage, audit logs…) | `make e2e-painel` → 8 passed |
| Queue and watchdog | Persistent Postgres queue, outbox for one-time external effects, dead-letter queue, and watchdog with a heartbeat | `make e2e-falhas` → 11 passed |
| Sales audit | 7 daily rules | `tests/auditoria` |

See [`TESTES.md`](TESTES.md) for the full results by criterion. The test suite recorded **407 passed**
on 14/12/2026. The independent review on 14/12 rejected the first version (score of 4). All 10 defects
were fixed and covered by tests, and the follow-up review approved the result (score of 8).

## Technical setup

You need Linux with Docker, `make`, [uv](https://docs.astral.sh/uv/) (which installs Python), and Node.js
with npm.

```bash
git clone https://github.com/inematds/imobtop2027 && cd imobtop2027
make env          # creates the .env file with random secrets
make subir        # starts the database, applies migrations, and starts the API
make teste        # runs the full test suite
make semear-demo  # seeds the demo agency
make web-build && make web-fundo   # dashboard at http://localhost:3740
```

## The process from start to finish

🧠 = a person decides · ⚙️ = script/timer · 🤖 = `claude -p` or an agent in a new session

| # | Step | Command | Who |
|---|---|---|---|
| 1 | Deliver and record the mission (complete) | `cat MISSAO.md` | 🧠 |
| 2 | Phase 0 covers research, inventory, architecture, planning, risks, and costs (complete) | `ls *.md` | 🤖 |
| 3 | Create the `.env` file with random secrets (the system rejects the example values) | `make env` | ⚙️ |
| 4 | Start Postgres, apply migrations, and start the API (port 8740) | `make subir` | ⚙️ |
| 5 | Run the full test suite against the separate `imobtop_teste` database | `make teste` | ⚙️ |
| 6 | Start the worker (queue, watchdog every 60 s, daily audit at 7 h) | `make worker` | ⚙️ |
| 7 | Build and start the dashboard (port 3740) | `make web-build && make web-fundo` | ⚙️ |
| 8 | Populate the demo agency (120 properties, 5 agents, 40 leads) | `make semear-demo` | ⚙️ |
| 9 | Evaluate customer service across 60 conversations and 20 manipulation attempts | `make avaliar` · `make avaliar-injecao` | ⚙️ |
| 10 | Run the full end-to-end scenario and failure scenarios | `make e2e-cenario` · `make e2e-falhas` · `make e2e-painel` | ⚙️ |
| 11 | Run security checks | `make tabelas-sem-politica` · `make sql-sem-contexto` · `make procurar-segredos` | ⚙️ |
| 12 | Back up the database and verify restoration | `make backup` · `make restaurar-verificar` | ⚙️ |
| 13 | Review each phase independently | New `general-purpose` agent using the template in `~/.claude/runbooks/revisor-independente.md` | 🤖 |
| 14 | Choose the paid model and spending cap (P-01), WhatsApp channel (P-02), pilot agency (P-03), and server (P-04) | `cat ANTES_DE_USAR.md` | 🧠 |
| 15 | Validate with live WhatsApp, a paid model, and a pilot real estate agency | `make avaliar MOTOR=<perfil>` | 🧠 (credentials and spending) |
| 16 | Implement phases F3 through F8 as specified in `PLANO.md`, with an independent review for each phase | `make teste` for each phase | 🤖 |

Implementation of steps 15 and 16 is pending the decisions in step 14. When the workflow changes,
update this table in the same commit.

## Ports

API 8740 · Postgres 55440 · dashboard 3740 · MinIO 9740/9741 (currently unused).

## Documents

The linked documents in this section are available only in Portuguese.

| File | Contents |
|---|---|
| [`PESQUISA.md`](PESQUISA.md) | Plaza, WhatsApp, integrations, and pricing, with sources and dates |
| [`CONCORRENTES.md`](CONCORRENTES.md) | Brazilian and international competitors |
| [`FUNCIONALIDADES.md`](FUNCIONALIDADES.md) | Scope by module and phase, plus integration status |
| [`ARQUITETURA.md`](ARQUITETURA.md) | Diagram, stack, multi-tenancy, orchestrator, autonomy, AI engine, and watchdog |
| [`PLANO.md`](PLANO.md) | Phases F0–F8 and tasks |
| [`CRITERIOS_ACEITACAO.md`](CRITERIOS_ACEITACAO.md) | Verifiable acceptance criteria |
| [`TESTES.md`](TESTES.md) | Evidence for each criterion |
| [`RISCOS.md`](RISCOS.md) · [`CUSTOS.md`](CUSTOS.md) | Risks and cost per conversation |
| [`DECISOES.md`](DECISOES.md) · [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md) | Technical decisions and choices to make before serving real customers |
| [`PROGRESSO.md`](PROGRESSO.md) · [`FALHAS.md`](FALHAS.md) | Progress and resolved issues |

## Stack

Python 3.13 (FastAPI, psycopg), PostgreSQL 16 with enforced row-level security (RLS) for tenant
isolation, a queue in Postgres itself, Next.js 15 for the dashboard, and Docker Compose. The
subscription-based AI tools (Claude Code, Codex) are used only for development. Serving customers
requires a paid model accessed through an API. The model choice is pending (P-01).

## Three views

The roadmap is in [`PLANO.md`](PLANO.md), this repository is the kit, and the guide is in
[`guia/`](guia/). The playbook is pending.

## License

The [MIT](LICENSE) license allows you to use, adapt, and distribute the software, including for commercial
purposes, as long as you keep the copyright notice.