# Imobiliária 24h (imobtop2027) — atención con IA para inmobiliarias

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Imobiliária 24h](guia/assets/banner-es.jpg)](https://inematds.github.io/imobtop2027/guia/es/)

## 📖 Guía de uso

Empieza aquí para conocer el sistema sin entrar en detalles técnicos. **https://inematds.github.io/imobtop2027/guia/es/**

> **Estado al 14/12/2026. El MVP (fases F1 y F2) se implementó y probó en desarrollo, con el motor y los canales
> simulados.** Nada está en producción. Aún no se ha usado WhatsApp real, ningún modelo de pago ni ninguna
> inmobiliaria piloto. Eso depende de las decisiones P-01 a P-04 en [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md).

## Qué es

Un asistente de IA para inmobiliarias que responde por WhatsApp y en el chat del sitio web las 24 horas. Consulta
los inmuebles registrados, recomienda únicamente los que están disponibles, agenda la visita y deriva al cliente
al agente inmobiliario de turno. Antes de enviar cada respuesta, un validador coteja el precio, el código, la fecha
y el enlace con la base de datos. El equipo sigue todo desde un panel y elige qué puede hacer la IA por su cuenta.
Sirve de base para quien quiera montar su propio sistema. Actualmente funciona en tu computadora con la IA y
WhatsApp simulados. En [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md) se explica qué falta para atender a clientes reales.

La referencia funcional es Plaza (Maya). El producto es propio y modular, sin código, marca ni material de
terceros. La misión original está en [`MISSAO.md`](MISSAO.md) (no editar).

## Qué funciona ya

| Componente | Qué hace | Evidencia |
|---|---|---|
| Núcleo multiempresa | inicio de sesión, roles (lectura, agente inmobiliario, gestor, propietario), módulos que se pueden activar por empresa, registro de auditoría encadenado mediante hashes y panel global del operador | una empresa no puede leer ni modificar los datos de otra en **32 tablas** (`make teste-isolamento`) |
| Inmuebles | registro e importación mediante CSV y XML VRSync (Viva Real/ZAP) | solo se muestran al cliente los inmuebles disponibles |
| Atención | orquestador, agente con herramientas y validador final | cada número, código, fecha, hora y enlace de la respuesta debe proceder de la base de datos en esa conversación (el precio se coteja con el inmueble mencionado). Si la comprobación falla, se bloquea la respuesta y se deriva la conversación a un agente inmobiliario. Verificado con 17 formas de inventar datos y 60 conversaciones (`TESTES.md`) |
| CRM y agenda | asignación rotativa de agentes con el motivo registrado, visitas sin solapamientos y recordatorios que se envían una sola vez | `tests/crm`, `tests/agenda` |
| Canales | WhatsApp oficial (Cloud), Evolution, chat del sitio web y Telegram del equipo con la opción «Tomar la conversación» | probados con servidores simulados |
| Panel | 11 pantallas (conversaciones, leads, agenda, inmuebles, aprobaciones, autonomía, consumo, auditoría…) | `make e2e-painel` → 8 passed |
| Cola y supervisión | cola persistente en Postgres, cada efecto externo se ejecuta una sola vez (outbox), cola de mensajes fallidos y supervisor con señal periódica de actividad | `make e2e-falhas` → 11 passed |
| Auditoría comercial | 7 reglas diarias | `tests/auditoria` |

Los resultados completos por criterio están en [`TESTES.md`](TESTES.md). La suite registró **407 passed** (14/12/2026). La revisión independiente del 14/12 no aprobó la primera versión (nota 4). Se corrigieron los 10 defectos con pruebas y la revisión posterior aprobó la versión corregida (nota 8).

## Instalación técnica

Se necesita Linux con Docker, `make`, [uv](https://docs.astral.sh/uv/) (instala Python) y Node.js con npm.

```bash
git clone https://github.com/inematds/imobtop2027 && cd imobtop2027
make env          # crea el .env con secretos aleatorios
make subir        # base de datos, migraciones y API
make teste        # suite completa
make semear-demo  # inmobiliaria de demostración
make web-build && make web-fundo   # panel en http://localhost:3740
```

## El proceso, de principio a fin

🧠 = decisión de una persona · ⚙️ = script o temporizador · 🤖 = `claude -p` o agente en una sesión nueva

| # | Paso | Comando | Quién |
|---|---|---|---|
| 1 | Entregar y registrar la misión (hecho) | `cat MISSAO.md` | 🧠 |
| 2 | Fase 0 de investigación, inventario, arquitectura, planificación, riesgos y costes (hecha) | `ls *.md` | 🤖 |
| 3 | Crear el `.env` con secretos aleatorios (el sistema rechaza los valores de ejemplo) | `make env` | ⚙️ |
| 4 | Iniciar Postgres, aplicar las migraciones e iniciar la API (puerto 8740) | `make subir` | ⚙️ |
| 5 | Ejecutar la suite completa (base de datos independiente `imobtop_teste`) | `make teste` | ⚙️ |
| 6 | Iniciar el worker (cola, supervisión cada 60 s y auditoría diaria a las 7 h) | `make worker` | ⚙️ |
| 7 | Compilar e iniciar el panel (puerto 3740) | `make web-build && make web-fundo` | ⚙️ |
| 8 | Cargar los datos de la inmobiliaria de demostración (120 inmuebles, 5 agentes inmobiliarios y 40 leads) | `make semear-demo` | ⚙️ |
| 9 | Evaluar la atención con 60 conversaciones y 20 intentos de manipulación | `make avaliar` · `make avaliar-injecao` | ⚙️ |
| 10 | Probar el escenario completo y los escenarios de fallo | `make e2e-cenario` · `make e2e-falhas` · `make e2e-painel` | ⚙️ |
| 11 | Realizar las comprobaciones de seguridad | `make tabelas-sem-politica` · `make sql-sem-contexto` · `make procurar-segredos` | ⚙️ |
| 12 | Hacer una copia de seguridad y verificar la restauración | `make backup` · `make restaurar-verificar` | ⚙️ |
| 13 | Revisar cada fase de forma independiente | agente `general-purpose` nuevo, plantilla `~/.claude/runbooks/revisor-independente.md` | 🤖 |
| 14 | Decidir el modelo de pago y el límite de gasto (P-01), el canal de WhatsApp (P-02), el piloto (P-03) y el servidor (P-04) | `cat ANTES_DE_USAR.md` | 🧠 |
| 15 | Validar con WhatsApp real, un modelo de pago y una inmobiliaria piloto | `make avaliar MOTOR=<perfil>` | 🧠 (credenciales y gasto) |
| 16 | Implementar las fases F3 a F8 según `PLANO.md`, cada una con revisión independiente | `make teste` por fase | 🤖 |

Los pasos 15 y 16 aún no están implementados. Dependen de las decisiones del paso 14. Si cambia el flujo, esta
tabla se actualiza en el mismo commit.

## Puertos

API 8740 · Postgres 55440 · panel 3740 · MinIO 9740/9741 (aún sin uso).

## Documentos

Los documentos enlazados en esta sección solo están disponibles en portugués.

| Archivo | Contenido |
|---|---|
| [`PESQUISA.md`](PESQUISA.md) | Plaza, WhatsApp, integraciones y precios, con fuente y fecha |
| [`CONCORRENTES.md`](CONCORRENTES.md) | Competidores nacionales e internacionales |
| [`FUNCIONALIDADES.md`](FUNCIONALIDADES.md) | Alcance por módulo, fase y estado de las integraciones |
| [`ARQUITETURA.md`](ARQUITETURA.md) | Diagrama, stack, arquitectura multiempresa, orquestador, autonomía, motor y supervisor |
| [`PLANO.md`](PLANO.md) | Fases F0–F8 y tareas |
| [`CRITERIOS_ACEITACAO.md`](CRITERIOS_ACEITACAO.md) | Criterios verificables |
| [`TESTES.md`](TESTES.md) | Evidencia de cada criterio |
| [`RISCOS.md`](RISCOS.md) · [`CUSTOS.md`](CUSTOS.md) | Riesgos y coste por conversación |
| [`DECISOES.md`](DECISOES.md) · [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md) | Decisiones técnicas y decisiones pendientes antes de usar el sistema con clientes reales |
| [`PROGRESSO.md`](PROGRESSO.md) · [`FALHAS.md`](FALHAS.md) | Avances y fallos corregidos |

## Stack

Python 3.13 (FastAPI, psycopg), PostgreSQL 16 con aislamiento mediante RLS forzado, cola en el propio Postgres,
Next.js 15 en el panel y Docker Compose. Las herramientas de IA por suscripción (Claude Code, Codex) se usan
solo para desarrollar el sistema. La atención a clientes requiere un modelo de pago por API que aún está por
elegir (P-01).

## Tres perspectivas

- Hoja de ruta ([`PLANO.md`](PLANO.md))
- Kit (este repositorio)
- Guía ([`guia/`](guia/))
- Playbook (aún no existe)

## Licencia

La licencia [MIT](LICENSE) permite usar, adaptar y distribuir el proyecto, incluso con fines comerciales, siempre que se conserve el aviso de autoría.