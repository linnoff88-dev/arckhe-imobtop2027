# PROGRESSO — por critério aprovado (não por arquivo)

Atualizado em 13/12/2026. Evidências em `TESTES.md`.

| Fase | Situação |
|---|---|
| F0 Pesquisa, inventário, arquitetura | concluída (12/12) |
| F1 Núcleo multiempresa | concluída com motor falso: C1.01–C1.08, C2.01–C2.06, C3.01–C3.07; T1.12 clone limpo ok (14/12); T1.13 reprovou (nota 4) em 14/12, defeitos corrigidos, conferência pendente |
| F2 MVP (imóveis, atendimento, CRM, agenda, canais, painel, auditoria) | T2.01–T2.14 aprovadas em dev; **[real] pendentes**: T2.15 (VPS, P-04), T2.16 (WhatsApp + modelo pago + piloto, P-01/P-02/P-03), T2.17 (custo real) |

**Estado do MVP: pronto para homologação parcial com motor simulado e canais simulados** (termo de CRITERIOS §11).

## Integrações (estados da missão §15)

| Integração | Estado |
|---|---|
| WhatsApp Cloud API (oficial) | Implementada · Testada em dev (servidor simulado) · real bloqueada por P-02/P-06 |
| Evolution API (opcional) | Implementada · Testada em dev (servidor simulado) |
| Telegram (equipe) | Implementada · Testada em dev (servidor simulado) |
| Widget do site | Implementada · Testada em dev (E2E) |
| Importação XML VRSync / CSV | Implementada · Testada em dev |
| Modelo de linguagem pago | Não implementada (P-01): só motores falso/simulado |
| Demais (Kenlo, Jetimob, portais, pagamentos…) | Documentadas na F0; não implementadas (F6) |
