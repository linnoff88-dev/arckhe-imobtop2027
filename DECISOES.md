# DECISOES

Decisões técnicas reversíveis tomadas na Fase 0 (12/12/2026) pelo arquiteto-planejador. Cada uma traz o
motivo e a alternativa descartada. O Nei pode derrubar qualquer uma; decisões que são **dele** estão em
`ANTES_DE_USAR.md`. Só acrescentar; decisão revista ganha linha nova com data.

| id | Decisão | Motivo | Alternativa descartada | Reverte se |
|---|---|---|---|---|
| D-01 | MVP = F1 + F2: pré-atendimento (WhatsApp + site), imóveis, CRM leve, agenda, Telegram da equipe, auditoria por regras, para uma imobiliária-piloto | É o que o mercado espera primeiro e usa o ativo interno mais maduro; a missão inteira antes de um cliente é o maior risco | Construir os 12 módulos em sequência antes de homologar | O Nei definir outro recorte (P-07) |
| D-02 | Backend em Python 3.12 + FastAPI | Linguagem de tudo que tem teste em atendimento no ecossistema; adaptadores existentes são Python; indicado pela missão | Node/Express/Prisma (projeto interno anterior: sem testes e com rotas que referenciam 5 modelos ausentes do esquema; build não rodado) | — |
| D-03 | Um banco PostgreSQL, esquema compartilhado, `empresa_id` + RLS forçado, três papéis de banco | Isolamento garantido pelo banco; referência pronta em projeto interno; painel global e faturamento num lugar só | Um SQLite ou um contêiner por imobiliária | Cliente grande exigir banco dedicado: vira opção de plano |
| D-04 | Fila e agendamento em tabelas do Postgres; **sem Redis no MVP** | Menos uma peça; transação única entre dado e tarefa | Redis + biblioteca de filas | Teste de carga da F7 mostrar gargalo |
| D-05 | **Sem pgvector no MVP**; busca por filtros e texto em português | Procura de imóvel é filtro; a missão pede "necessidade comprovada" | Busca vetorial desde o início | Avaliação mostrar que o filtro não encontra o que o cliente descreve |
| D-06 | Painéis em Next.js + Tailwind, um só aplicativo para imobiliária e global | Já usado no portal e em outros projetos | HTML/JS puro; dois aplicativos | — |
| D-07 | Motor de produção é **módulo novo** da plataforma, só com API contratada; o controle interno de assinaturas atual continua governando só os motores de construção | Os adaptadores do controle interno de assinaturas são de assinatura; a missão proíbe assinatura como infraestrutura comercial | Ligar o atendimento ao controle interno de assinaturas/`claude -p` | Nunca para assinatura; a política pode voltar a um pacote comum se o controle interno de assinaturas ganhar adaptadores de API |
| D-08 | Vigia do produto é peça nova sobre a fila; `continua` e `execucao-longa` ficam para a construção | Os existentes vigiam sessões de desenvolvimento, não tarefas de cliente | Adaptar o `continua` | — |
| D-09 | Contrato único de canal com dois adaptadores de WhatsApp (Cloud API oficial e Evolution); oficial é o padrão de produção | Missão: "APIs oficiais primeiro; Evolution opcional"; risco de banimento no conector não oficial | Só Evolution (mais barato) ou só oficial (trava o desenvolvimento sem conta Meta) | P-02 |
| D-10 | Sete papéis de agente no MVP em vez de 13; mais quatro entram por fase | Menos conflito num repositório vazio; dono por pasta | Os 13 em paralelo desde a F1 | Fases com mais frentes independentes |
| D-11 | Carga de imóveis por planilha e pelo XML que o CRM do cliente já gera para portais | Não depende da API de cada CRM | Integrar por API com cada CRM antes do MVP | O piloto não ter XML utilizável (R-18) |
| D-12 | Validador de resposta obrigatório: fato sobre imóvel, valor, disponibilidade ou horário só passa se veio de ferramenta no mesmo turno | Regra da missão ("a IA não inventa"); padrão do projeto interno de atendimento | Confiar só nas instruções do modelo | — |
| D-13 | Todos os testes e o desenvolvimento usam motor falso e servidores simulados | Regra do dono: nenhuma API sem autorização; testes repetíveis | Testar contra API real | — |
| D-14 | Projetos internos anteriores sem testes não entram como base de código | Sem testes, com modelos inexistentes ou derivados de terceiros | Partir de um deles por já ter "tudo" no README | — |
| D-15 | Score de crédito por IA, raspagem de portais, ERP de locação e vídeo com avatar ficam fora do plano | Risco jurídico, dependência de contrato ou prisão à identidade do Nei | Manter no plano como a missão pede | O Nei decidir manter e houver fonte/contrato (P-07) |
| D-16 | Agenda interna no MVP; Google Calendar como integração da F6 | Evita dependência de aprovação de app antes do piloto | Google Calendar desde o início | Piloto exigir |
| D-17 | Cliente-alvo inicial: imobiliária pequena e corretor independente | Faixa não atendida por implantação de 28 dias e venda por demonstração | Disputar imobiliária média/grande com a Plaza | Piloto for de outro porte (P-03) |
| D-18 | Documentos de controle: nesta fase existem README, PLANO, PROGRESSO, CONTINUAR, DECISOES, PENDENCIAS, CUSTOS; `falhas.md`, `lessons.md`, `TESTES.md` e `CHANGELOG.md` nascem na T1.01 | Ainda não há código, teste nem falha para registrar | Criar arquivos vazios agora | — |
| D-19 | Commit local, sem remoto e sem publicação; autor `linnoff88-dev <linnoff88-dev@gmail.com>` | Regra da tarefa | — | P-09 |
