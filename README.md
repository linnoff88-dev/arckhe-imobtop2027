# Imobiliária 24h (imobtop2027) — atendimento com IA para imobiliárias

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Imobiliária 24h](capa/capa.png)](https://linnoff88-dev.github.io/arckhe-imobtop2027/guia/)

## 📖 Guia de uso

Comece por aqui, sem parte técnica: **https://linnoff88-dev.github.io/arckhe-imobtop2027/guia/**

> **Estado em 14/12/2026: MVP (fases F1 e F2) construído e testado em desenvolvimento, com motor e canais
> simulados.** Nada está em produção. Nenhum WhatsApp real, modelo pago ou imobiliária-piloto foi usado
> ainda: isso depende das decisões P-01 a P-04 em [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md).

## O que é

Um atendente de IA para imobiliárias, que responde no WhatsApp e no chat do site 24 horas. Ele consulta os
imóveis cadastrados, recomenda só o que está disponível, marca a visita e passa o cliente ao corretor da
vez. Antes de cada resposta sair, um conferente compara preço, código, data e link com o banco de dados. A
equipe acompanha tudo num painel e escolhe o que a IA pode fazer sozinha. Serve de base para quem quer
montar o próprio sistema: hoje roda no seu computador com a IA e o WhatsApp simulados, e
[`ANTES_DE_USAR.md`](ANTES_DE_USAR.md) mostra o que falta para atender clientes reais.

A referência funcional é a Plaza (Maya). O produto é próprio e modular, sem código, marca ou material de
terceiros. A missão original está em [`MISSAO.md`](MISSAO.md) (não editar).

## O que já funciona

| Parte | O que faz | Prova |
|---|---|---|
| Núcleo multiempresa | login, papéis (leitura, corretor, gestor, dono), módulos ligáveis por empresa, trilha de auditoria encadeada por hash, painel global do operador | uma empresa não lê nem altera dado de outra em **32 tabelas** (`make teste-isolamento`) |
| Imóveis | cadastro, importação por CSV e XML VRSync (Viva Real/ZAP) | imóvel indisponível nunca chega ao cliente |
| Atendimento | orquestrador, agente com ferramentas, validador final | todo número, código, data, hora e link da resposta precisa vir do banco naquela conversa (preço conferido com o imóvel citado); senão a resposta é barrada e vai a um corretor. Conferido contra 17 formatos de invenção e 60 conversas (`TESTES.md`) |
| CRM e agenda | roleta de corretores com motivo registrado, visitas sem conflito, lembrete enviado uma vez | `tests/crm`, `tests/agenda` |
| Canais | WhatsApp oficial (Cloud), Evolution, chat do site, Telegram da equipe com "Assumir conversa" | testados contra servidores simulados |
| Painel | 11 telas (conversas, leads, agenda, imóveis, aprovações, autonomia, consumo, auditoria…) | `make e2e-painel` → 8 passed |
| Fila e vigia | fila persistente no Postgres, efeito externo único (outbox), fila de mortos, vigia com batimento | `make e2e-falhas` → 11 passed |
| Auditoria comercial | 7 regras diárias | `tests/auditoria` |

Resultados completos por critério: [`TESTES.md`](TESTES.md). Suíte: **408 passed** (16/12/2026). A revisão independente de 14/12 reprovou a primeira versão (nota 4); os 10 defeitos foram corrigidos com teste e a conferência aprovou (nota 8).

## Instalação técnica

Precisa de Linux com Docker, `make`, [uv](https://docs.astral.sh/uv/) (instala o Python) e Node.js com npm.

```bash
git clone https://github.com/linnoff88-dev/arckhe-imobtop2027 && cd imobtop2027
make env          # cria o .env com segredos aleatórios
make demo         # banco, API, dados fictícios, painel e atendente simulado
make teste        # suíte inteira
```

`make demo` abre o chat com o atendente simulado em http://localhost:8740/demo e o painel em
http://localhost:3740. O acesso é `dono@demo.local`, com a senha `DEMO_SENHA` do arquivo `.env`. Conferido
numa cópia limpa em 16/12/2026.

## O processo, do início ao fim

🧠 = decisão de uma pessoa · ⚙️ = script/timer · 🤖 = `claude -p` ou agente em sessão nova

| # | Passo | Comando | Quem |
|---|---|---|---|
| 1 | Missão entregue e gravada | `cat MISSAO.md` | 🧠 |
| 2 | Fase 0: pesquisa, inventário, arquitetura, plano, riscos e custos (feito) | `ls *.md` | 🤖 |
| 3 | Criar o `.env` com segredos aleatórios (o sistema recusa os valores de exemplo) | `make env` | ⚙️ |
| 4 | Subir Postgres, aplicar migrações e iniciar a API (porta 8740) | `make subir` | ⚙️ |
| 5 | Rodar a suíte inteira (banco `imobtop_teste`, separado) | `make teste` | ⚙️ |
| 6 | Iniciar o worker (fila, vigia a cada 60 s, auditoria diária às 7 h) | `make worker` | ⚙️ |
| 7 | Compilar e iniciar o painel (porta 3740) | `make web-build && make web-fundo` | ⚙️ |
| 8 | Popular a imobiliária de demonstração (120 imóveis, 5 corretores, 40 leads) | `make semear-demo` | ⚙️ |
| 9 | Avaliar o atendimento: 60 conversas e 20 tentativas de manipulação | `make avaliar` · `make avaliar-injecao` | ⚙️ |
| 10 | Cenário completo e cenários de falha | `make e2e-cenario` · `make e2e-falhas` · `make e2e-painel` | ⚙️ |
| 11 | Conferências de segurança | `make tabelas-sem-politica` · `make sql-sem-contexto` · `make procurar-segredos` | ⚙️ |
| 12 | Backup e restauração conferida | `make backup` · `make restaurar-verificar` | ⚙️ |
| 13 | Revisão independente de cada fase | agente `general-purpose` novo, modelo `~/.claude/runbooks/revisor-independente.md` | 🤖 |
| 14 | Decidir modelo pago e teto (P-01), canal WhatsApp (P-02), piloto (P-03), servidor (P-04) | `cat ANTES_DE_USAR.md` | 🧠 |
| 15 | Validação real com WhatsApp, modelo pago e imobiliária-piloto | `make avaliar MOTOR=<perfil>` | 🧠 (credenciais e gasto) |
| 16 | Fases F3 a F8 conforme `PLANO.md`, cada uma com revisão independente | `make teste` por fase | 🤖 |

Os passos 15 e 16 ainda não existem em código: dependem das decisões do passo 14. Mudou o fluxo, esta
tabela muda no mesmo commit.

## Portas

API 8740 · Postgres 55440 · painel 3740 · MinIO 9740/9741 (ainda não usado).

## Documentos

| Arquivo | Conteúdo |
|---|---|
| [`PESQUISA.md`](PESQUISA.md) | Plaza, WhatsApp, integrações, preços, com fonte e data |
| [`CONCORRENTES.md`](CONCORRENTES.md) | Concorrentes nacionais e internacionais |
| [`FUNCIONALIDADES.md`](FUNCIONALIDADES.md) | Escopo por módulo, fase e estado das integrações |
| [`ARQUITETURA.md`](ARQUITETURA.md) | Diagrama, stack, multiempresa, orquestrador, autonomia, motor, vigia |
| [`PLANO.md`](PLANO.md) | Fases F0–F8 e tarefas |
| [`CRITERIOS_ACEITACAO.md`](CRITERIOS_ACEITACAO.md) | Critérios verificáveis |
| [`TESTES.md`](TESTES.md) | Evidência de cada critério |
| [`RISCOS.md`](RISCOS.md) · [`CUSTOS.md`](CUSTOS.md) | Riscos e custo por conversa |
| [`DECISOES.md`](DECISOES.md) · [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md) | Decisões técnicas e o que decidir antes de usar com clientes reais |
| [`PROGRESSO.md`](PROGRESSO.md) · [`FALHAS.md`](FALHAS.md) | Andamento e falhas corrigidas |

## Stack

Python 3.13 (FastAPI, psycopg), PostgreSQL 16 com isolamento por RLS forçado, fila no próprio Postgres,
Next.js 15 no painel, Docker Compose. Motores de IA de assinatura (Claude Code, Codex) servem só para
construir: o atendimento a clientes exige um modelo pago por API, ainda não escolhido (P-01).

## Três visões

Roadmap: [`PLANO.md`](PLANO.md). Kit: este repositório. Guia: [`guia/`](guia/). Playbook: ainda não existe.

## Licença

[MIT](LICENSE): use, adapte e distribua, inclusive comercialmente, mantendo o aviso de autoria.
