# Imobiliária 24h (imobtop2027) — AI customer service for real estate agencies

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Imobiliária 24h](capa/capa.png)](https://linnoff88-dev.github.io/arckhe-imobtop2027/guia/en/)

## 📖 User guide

Start here for a nontechnical introduction: **https://linnoff88-dev.github.io/arckhe-imobtop2027/guia/en/**

> **Status as of 14/12/2026: The MVP (phases F1 and F2) has been built and tested in development with a
> simulated AI engine and simulated channels.** Nothing is in production. Live WhatsApp, a paid model,
> and a pilot real estate agency are all pending decisions P-01 through P-04 in
> [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md).

## What it is

An AI assistant for real estate agencies that answers customers on WhatsApp and website chat 24 hours
a day. It searches property listings, recommends only available properties, schedules viewings, and
hands the customer over to the next agent in the rotation. Before sending each reply, a validator
checks prices, codes, dates, and links against the database. The team can track everything from a
dashboard and decide what the AI can do on its own. It gives you a starting point for building your
own system. It currently runs on your computer with simulated AI and WhatsApp, and
[`ANTES_DE_USAR.md`](ANTES_DE_USAR.md) explains what still needs to happen before you can serve real
customers.

Plaza (Maya) served as the functional reference. This is an original, modular product built without
third-party code, branding, or materials from the reference product. The original mission is in
[`MISSAO.md`](MISSAO.md) (do not edit).

## What already works

| Component | What it does | Evidence |
|---|---|---|
| Multi-tenant core | Login, roles (read-only, agent, manager, owner), modules that can be enabled per agency, hash-chained audit trail, global operator dashboard | Cross-agency reads and writes are blocked across **32 tables** (`make teste-isolamento`) |
| Properties | Listing management, CSV import, and VRSync XML import (Viva Real/ZAP) | Customers are never shown unavailable properties |
| Customer service | Orchestrator, AI agent with tools, final validator | Every number, code, date, time, and link in a reply must come from data retrieved from the database during that conversation. The validator checks the price against the property mentioned in the reply. If validation fails, the system blocks the reply and hands the conversation over to a real estate agent. Tested against 17 forms of fabricated data and 60 conversations (`TESTES.md`) |
| CRM and scheduling | Round-robin agent assignment with the reason logged, conflict-free viewings, reminders sent only once | `tests/crm`, `tests/agenda` |
| Channels | Official WhatsApp (Cloud), Evolution, website chat, and Telegram for the team with a “Take over conversation” action | Tested against simulated servers |
| Dashboard | 11 screens (conversations, leads, calendar, properties, approvals, autonomy, usage, audit…) | `make e2e-painel` → 8 passed |
| Queue and watchdog | Persistent Postgres queue, outbox to ensure each external action happens only once, dead-letter queue, watchdog with heartbeat | `make e2e-falhas` → 11 passed |
| Sales audit | 7 rules checked daily | `tests/auditoria` |

See [`TESTES.md`](TESTES.md) for the full results for each criterion. Test suite: **408 passed**
(16/12/2026). The independent review on 14/12 rejected the first version (score of 4). All 10 defects
were fixed and covered by tests, and the follow-up review approved the changes (score of 8).

## Technical setup

Requires Linux with Docker, `make`, [uv](https://docs.astral.sh/uv/) (installs Python), and Node.js with npm.

```bash
git clone https://github.com/linnoff88-dev/arckhe-imobtop2027 && cd imobtop2027
make env          # creates .env with random secrets
make demo         # database, API, sample data, dashboard, and simulated assistant
make teste        # full test suite
```

`make demo` opens the chat with the simulated assistant at http://localhost:8740/demo and the
dashboard at http://localhost:3740. Sign in as `dono@demo.local` with the `DEMO_SENHA` password from
`.env`. Verified in a clean checkout on 16/12/2026.

## The process from start to finish

🧠 = human decision · ⚙️ = script/timer · 🤖 = `claude -p` or an agent in a new session

| # | Step | Command | Who |
|---|---|---|---|
| 1 | Deliver and record the mission | `cat MISSAO.md` | 🧠 |
| 2 | Phase 0 covers research, inventory, architecture, planning, risks, and costs (complete) | `ls *.md` | 🤖 |
| 3 | Create `.env` with random secrets (the system rejects the example values) | `make env` | ⚙️ |
| 4 | Start Postgres, apply migrations, and start the API (port 8740) | `make subir` | ⚙️ |
| 5 | Run the full test suite (using the separate `imobtop_teste` database) | `make teste` | ⚙️ |
| 6 | Start the worker (queue, watchdog every 60 s, daily audit at 7 h) | `make worker` | ⚙️ |
| 7 | Build and start the dashboard (port 3740) | `make web-build && make web-fundo` | ⚙️ |
| 8 | Seed the demo agency (120 properties, 5 real estate agents, 40 leads) | `make semear-demo` | ⚙️ |
| 9 | Evaluate the assistant with 60 conversations and 20 manipulation attempts | `make avaliar` · `make avaliar-injecao` | ⚙️ |
| 10 | Run the full scenario and failure scenarios | `make e2e-cenario` · `make e2e-falhas` · `make e2e-painel` | ⚙️ |
| 11 | Run security checks | `make tabelas-sem-politica` · `make sql-sem-contexto` · `make procurar-segredos` | ⚙️ |
| 12 | Create a backup and verify restoration | `make backup` · `make restaurar-verificar` | ⚙️ |
| 13 | Independently review each phase | New `general-purpose` agent, template at `~/.claude/runbooks/revisor-independente.md` | 🤖 |
| 14 | Choose the paid model and spending cap (P-01), WhatsApp channel (P-02), pilot agency (P-03), and server (P-04) | `cat ANTES_DE_USAR.md` | 🧠 |
| 15 | Validate with live WhatsApp, a paid model, and a pilot real estate agency | `make avaliar MOTOR=<perfil>` | 🧠 (credentials and spending) |
| 16 | Implement phases F3 through F8 as described in `PLANO.md`, with an independent review for each phase | `make teste` for each phase | 🤖 |

Implementation of steps 15 and 16 is pending the decisions in step 14. When the process changes,
update this table in the same commit.

## Ports

API 8740 · Postgres 55440 · dashboard 3740 · MinIO 9740/9741 (not yet in use).

## Documents

The documents linked in this section are available only in Portuguese.

| File | Contents |
|---|---|
| [`PESQUISA.md`](PESQUISA.md) | Plaza, WhatsApp, integrations, and pricing, with sources and dates |
| [`CONCORRENTES.md`](CONCORRENTES.md) | Brazilian and international competitors |
| [`FUNCIONALIDADES.md`](FUNCIONALIDADES.md) | Scope by module and phase, plus integration status |
| [`ARQUITETURA.md`](ARQUITETURA.md) | Diagram, technology stack, multi-tenancy, orchestrator, autonomy, AI engine, and watchdog |
| [`PLANO.md`](PLANO.md) | Phases F0–F8 and their tasks |
| [`CRITERIOS_ACEITACAO.md`](CRITERIOS_ACEITACAO.md) | Verifiable acceptance criteria |
| [`TESTES.md`](TESTES.md) | Evidence for each criterion |
| [`RISCOS.md`](RISCOS.md) · [`CUSTOS.md`](CUSTOS.md) | Risks and cost per conversation |
| [`DECISOES.md`](DECISOES.md) · [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md) | Technical decisions and choices to make before serving real customers |
| [`PROGRESSO.md`](PROGRESSO.md) · [`FALHAS.md`](FALHAS.md) | Progress and resolved issues |

## Stack

Python 3.13 (FastAPI, psycopg), PostgreSQL 16 with enforced row-level security (RLS) for tenant
isolation, a queue in Postgres, Next.js 15 for the dashboard, and Docker Compose. Subscription-based
AI tools (Claude Code, Codex) are used only for development. Serving real customers requires a paid
model accessed through an API. The model is pending decision P-01.

## Three views

**Roadmap** — [`PLANO.md`](PLANO.md). **Kit** — This repository. **Guide** — [`guia/`](guia/).
**Playbook** — Pending.

## License

[MIT](LICENSE). Use, adapt, and distribute the project, including commercially, as long as you retain
the copyright notice.