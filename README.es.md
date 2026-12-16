# Imobiliária 24h (imobtop2027) — atención con IA para inmobiliarias

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Imobiliária 24h](capa/capa.png)](https://linnoff88-dev.github.io/arckhe-imobtop2027/guia/es/)

## 📖 Guía de uso

Empieza aquí, sin entrar en detalles técnicos: **https://linnoff88-dev.github.io/arckhe-imobtop2027/guia/es/**

> **Estado al 14/12/2026: MVP (fases F1 y F2) desarrollado y probado en un entorno de desarrollo, con el motor y los canales simulados.** Nada está en producción. Aún no se han utilizado WhatsApp real, un modelo de pago ni una inmobiliaria piloto. Esto depende de las decisiones P-01 a P-04 en [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md).

## Qué es

Un asistente de IA para inmobiliarias que responde por WhatsApp y en el chat del sitio web las 24 horas. Consulta los inmuebles registrados, recomienda solo los que están disponibles, agenda la visita y deriva al cliente al agente inmobiliario de turno. Antes de enviar cada respuesta, un validador comprueba el precio, el código, la fecha y el enlace con la base de datos. El equipo supervisa todo desde un panel y decide qué puede hacer la IA por su cuenta. Sirve de base para quienes quieran crear su propio sistema. Actualmente funciona en tu computadora con la IA y WhatsApp simulados. En [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md) se detalla qué falta para atender a clientes reales.

La referencia funcional es Plaza (Maya). El producto es propio y modular, sin código, marca ni material de terceros. La misión original está en [`MISSAO.md`](MISSAO.md) (no editar).

## Qué funciona ya

| Parte | Qué hace | Evidencia |
|---|---|---|
| Núcleo multiempresa | inicio de sesión, roles (lectura, agente inmobiliario, gestor, propietario), módulos que se pueden activar por empresa, registro de auditoría encadenado mediante hashes y panel global del operador | una empresa no puede leer ni modificar datos de otra en **32 tablas** (`make teste-isolamento`) |
| Inmuebles | registro e importación mediante CSV y XML VRSync (Viva Real/ZAP) | al cliente nunca se le muestra un inmueble que no esté disponible |
| Atención | orquestador, agente con herramientas y validador final | todos los números, códigos, fechas, horas y enlaces de la respuesta deben proceder de la base de datos en esa conversación. El precio se coteja con el inmueble mencionado. Si la respuesta no pasa la validación, se bloquea y el caso se deriva a un agente inmobiliario. Verificado con 17 formas de inventar datos y 60 conversaciones (`TESTES.md`) |
| CRM y agenda | asignación rotativa de agentes inmobiliarios con el motivo registrado, visitas sin conflictos de horario y recordatorios que se envían una sola vez | `tests/crm`, `tests/agenda` |
| Canales | WhatsApp oficial (Cloud), Evolution, chat del sitio web y Telegram del equipo con la opción «Tomar el control de la conversación» | probados con servidores simulados |
| Panel | 11 pantallas (conversaciones, leads, agenda, inmuebles, aprobaciones, autonomía, consumo, auditoría…) | `make e2e-painel` → 8 passed |
| Cola y monitor | cola persistente en Postgres, ejecución única de efectos externos (outbox), cola de mensajes fallidos y monitor con señal periódica de actividad | `make e2e-falhas` → 11 passed |
| Auditoría comercial | 7 reglas diarias | `tests/auditoria` |

Los resultados completos por criterio están en [`TESTES.md`](TESTES.md). Resultado de la suite de pruebas: **408 passed** (16/12/2026). La revisión independiente del 14/12 rechazó la primera versión (nota 4). Se corrigieron los 10 defectos con pruebas y la revisión posterior aprobó la versión corregida (nota 8).

## Instalación técnica

Necesitas Linux con Docker, `make`, [uv](https://docs.astral.sh/uv/) (instala Python) y Node.js con npm.

```bash
git clone https://github.com/linnoff88-dev/arckhe-imobtop2027 && cd imobtop2027
make env          # crea el .env con secretos aleatorios
make demo         # base de datos, API, datos ficticios, panel y asistente simulado
make teste        # suite de pruebas completa
```

`make demo` abre el chat con el asistente simulado en http://localhost:8740/demo y el panel en
http://localhost:3740. El usuario es `dono@demo.local` y la contraseña es el valor de `DEMO_SENHA` en el archivo `.env`. Se verificó en una copia limpia el 16/12/2026.

## El proceso, de principio a fin

🧠 = decisión de una persona · ⚙️ = script/temporizador · 🤖 = `claude -p` o agente en una sesión nueva

| # | Paso | Comando | Quién |
|---|---|---|---|
| 1 | Misión entregada y registrada | `cat MISSAO.md` | 🧠 |
| 2 | Fase 0 completada (investigación, inventario, arquitectura, plan, riesgos y costes) | `ls *.md` | 🤖 |
| 3 | Crear el `.env` con secretos aleatorios (el sistema rechaza los valores de ejemplo) | `make env` | ⚙️ |
| 4 | Levantar Postgres, aplicar las migraciones e iniciar la API (puerto 8740) | `make subir` | ⚙️ |
| 5 | Ejecutar la suite de pruebas completa (en la base de datos separada `imobtop_teste`) | `make teste` | ⚙️ |
| 6 | Iniciar el worker (cola, comprobación del monitor cada 60 s y auditoría diaria a las 7 h) | `make worker` | ⚙️ |
| 7 | Compilar e iniciar el panel (puerto 3740) | `make web-build && make web-fundo` | ⚙️ |
| 8 | Cargar datos en la inmobiliaria de demostración (120 inmuebles, 5 agentes inmobiliarios, 40 leads) | `make semear-demo` | ⚙️ |
| 9 | Evaluar la atención con 60 conversaciones y 20 intentos de manipulación | `make avaliar` · `make avaliar-injecao` | ⚙️ |
| 10 | Escenario completo y escenarios de fallo | `make e2e-cenario` · `make e2e-falhas` · `make e2e-painel` | ⚙️ |
| 11 | Comprobaciones de seguridad | `make tabelas-sem-politica` · `make sql-sem-contexto` · `make procurar-segredos` | ⚙️ |
| 12 | Copia de seguridad y verificación de la restauración | `make backup` · `make restaurar-verificar` | ⚙️ |
| 13 | Revisión independiente de cada fase | agente `general-purpose` nuevo, plantilla `~/.claude/runbooks/revisor-independente.md` | 🤖 |
| 14 | Decidir el modelo de pago y el límite de gasto (P-01), el canal de WhatsApp (P-02), el piloto (P-03) y el servidor (P-04) | `cat ANTES_DE_USAR.md` | 🧠 |
| 15 | Validación real con WhatsApp, un modelo de pago y una inmobiliaria piloto | `make avaliar MOTOR=<perfil>` | 🧠 (credenciales y gasto) |
| 16 | Fases F3 a F8 según `PLANO.md`, cada una con revisión independiente | `make teste` por fase | 🤖 |

Los pasos 15 y 16 aún no están implementados porque dependen de las decisiones del paso 14. Si cambia el proceso, esta tabla se actualiza en el mismo commit.

## Puertos

API 8740 · Postgres 55440 · panel 3740 · MinIO 9740/9741 (todavía sin uso).

## Documentos

Los documentos enlazados solo están disponibles en portugués.

| Archivo | Contenido |
|---|---|
| [`PESQUISA.md`](PESQUISA.md) | Plaza, WhatsApp, integraciones y precios, con fuente y fecha |
| [`CONCORRENTES.md`](CONCORRENTES.md) | Competidores nacionales e internacionales |
| [`FUNCIONALIDADES.md`](FUNCIONALIDADES.md) | Alcance por módulo, fase y estado de las integraciones |
| [`ARQUITETURA.md`](ARQUITETURA.md) | Diagrama, tecnologías, arquitectura multiempresa, orquestador, autonomía, motor y monitor |
| [`PLANO.md`](PLANO.md) | Fases F0–F8 y tareas |
| [`CRITERIOS_ACEITACAO.md`](CRITERIOS_ACEITACAO.md) | Criterios verificables |
| [`TESTES.md`](TESTES.md) | Evidencia de cada criterio |
| [`RISCOS.md`](RISCOS.md) · [`CUSTOS.md`](CUSTOS.md) | Riesgos y coste por conversación |
| [`DECISOES.md`](DECISOES.md) · [`ANTES_DE_USAR.md`](ANTES_DE_USAR.md) | Decisiones técnicas y decisiones pendientes antes de usar el sistema con clientes reales |
| [`PROGRESSO.md`](PROGRESSO.md) · [`FALHAS.md`](FALHAS.md) | Avances y fallos corregidos |

## Tecnologías

Python 3.13 (FastAPI, psycopg), PostgreSQL 16 con aislamiento obligatorio mediante RLS, cola en el propio Postgres,
Next.js 15 para el panel y Docker Compose. Los motores de IA por suscripción (Claude Code, Codex) se utilizan únicamente para el desarrollo. Para atender a clientes se necesita un modelo de pago por API que aún está por elegir (P-01).

## Tres perspectivas

La hoja de ruta está en [`PLANO.md`](PLANO.md). El kit es este repositorio. La guía está en [`guia/`](guia/). El manual de implementación aún está pendiente.

## Licencia

La licencia [MIT](LICENSE) permite usar, adaptar y distribuir el proyecto, incluso con fines comerciales, siempre que se conserve el aviso de autoría.