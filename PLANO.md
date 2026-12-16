# PLANO — fases F0 a F8, tarefas e divisão entre agentes

Estado em 12/12/2026: **F0 concluída (documentos). F1 não iniciada.** Progresso é contado por critério de
aceitação aprovado (`CRITERIOS_ACEITACAO.md`), não por arquivo criado.

## 1. Avaliação franca do tamanho

A missão descreve, de uma vez, o que os concorrentes levaram anos e milhões de reais para montar: 12
módulos de produto, 17 integrações, faturamento, dois painéis e uma camada de governança. Construir tudo
antes de ter um cliente é o maior risco do projeto (R-01). O plano abaixo mantém as fases F0–F8 da
missão, mas:

- define um **MVP vendável = F1 + F2**, para uma imobiliária-piloto;
- põe **homologação parcial já no fim da F2**;
- reordena o resto por valor e risco;
- **corta ou adia** o que depende de contrato, tem risco jurídico ou não diferencia (seção 6).

## 2. MVP vendável (F1 + F2)

**Produto:** pré-atendimento 24 h no WhatsApp e no site, com imóveis reais, CRM leve, agenda de visitas,
passagem ao corretor pelo Telegram e auditoria diária, para uma imobiliária-piloto, já em arquitetura
multiempresa.

**Cenário que precisa passar de ponta a ponta (seção 23 da missão):** cliente procura imóvel → IA
identifica requisitos → consulta disponíveis → recomenda → agenda visita → corretor recebe → CRM
registra → negociação acompanhada → auditoria verifica → painel mostra.

**Por que este recorte:** é o que todo concorrente vende primeiro (logo, é o que o cliente espera), usa o
ativo interno mais maduro (projeto interno de atendimento) e já carrega os dois diferenciais baratos: auditoria por
regras e controle de autonomia.

**O que o MVP não tem:** locação/ERP, documentos, crédito, marketing, vídeo, mercado, captação, portais,
integrações com CRM, cobrança automática.

## 3. Papéis (7 no MVP, em vez de 13)

| Papel | Responsabilidade | Equivale, na sugestão da missão, a |
|---|---|---|
| **A0 Coordenador** | Arquitetura, contrato da API e do banco, ordem das tarefas, integração dos ramos, decisões reversíveis | 00 |
| **A1 Plataforma** | Infra, Compose, banco, RLS, autenticação, fila, vigia, módulos | 01 + 02 |
| **A2 Painéis** | Next.js: painel da imobiliária e painel global | 03 |
| **A3 Atendimento** | Canais, orquestrador, agente, validador, motor, autonomia | parte de 04 + 09 (WhatsApp) |
| **A4 Domínio** | Imóveis, importação, CRM, agenda, auditoria por regras | parte de 04 |
| **A5 Qualidade e segurança** | Testes de isolamento, segurança, E2E, avaliação das respostas; revisão independente de cada fase | 11 |
| **A6 Documentação e demo** | Manuais, empresa de demonstração, site do produto | 12 |

Entram só nas fases seguintes: **A7 Locação e documental** (05 + 06, F3) · **A8 Marketing** (07, F4) ·
**A9 Inteligência** (08, F5) · **A10 Integrações e faturamento** (09 + 10, F6).

Motivo de reduzir: 13 agentes em paralelo num repositório vazio geram conflito de contrato antes de haver
contrato. Sete papéis com dono de pasta definido cobrem o MVP.

**Modelo por papel:** A0 e A5 no nível mais alto disponível; A1 a A4 e A6 no nível executor (como define
`~/.config/arckhe/modelos.env`). Quem escreveu não revisa: a revisão de fase é sempre de A5 em sessão
nova.

### 3.1 Regras para trabalhar em paralelo sem conflito

1. **Cada papel é dono de pastas** (`ARQUITETURA.md`, seção 10). Mexer na pasta de outro só por pedido ao A0.
2. **Um ramo e uma árvore de trabalho git por papel**; A0 integra depois de A5 dar verde.
3. **Contrato primeiro**: `docs/contrato/openapi.yaml` e `docs/contrato/eventos.md` são alterados só pelo
   A0. A2 desenvolve contra o contrato com servidor simulado.
4. **Migrações** numeradas com prefixo do módulo; só A1 mexe nas do núcleo.
5. **Testes de A5 são escritos a partir do contrato**, não do código do colega.
6. Cada fase abre `longrun/<data>-<fase>/` (kit `execucao-longa`) com critério de pronto no formato
   `comando → saída esperada`; espera longa vai para o `continua`.

### 3.2 O que roda em paralelo

```
F1:  T1.01 → T1.02 ─┬─ A1: T1.03, T1.05, T1.06, T1.10
                    ├─ A3: T1.07, T1.08
                    ├─ A5: T1.04 (a partir do contrato)
                    ├─ A6: T1.11
                    └─ A2: T1.09 (depois do contrato de T1.03)
F2:  A4: T2.01–T2.04, T2.13   ║   A3: T2.05–T2.10   ║   A2: T2.12   ║   A5: T2.11, T2.14
     └──────────── integração por A0 ────────────┘ → T2.15 → T2.16 → T2.17 → T2.18
```

## 4. Tarefas

Formato: **id** · objetivo · depende de · papel · aceitação (`comando → saída esperada`). Os comandos são
os que a implementação deve oferecer; ainda não existem.

### F0 — Pesquisa, inventário, arquitetura (concluída)

| id | Objetivo | Depende | Papel | Aceitação |
|---|---|---|---|---|
| T0.01 | Inventário interno verificado no código | — | A0 | inventário interno, não publicado |
| T0.02 | Pesquisa externa com fonte e data | — | A0 | `grep -c "https://" PESQUISA.md → ≥ 30` |
| T0.03 | Arquitetura, plano, critérios, riscos, custos | T0.01, T0.02 | A0 | os 12 arquivos existem na raiz |
| T0.04 | Decisões do Nei listadas | T0.03 | A0 | lista interna; resumo em `ANTES_DE_USAR.md` |

### F1 — Infraestrutura, autenticação, multiempresa, painel básico

| id | Objetivo | Depende | Papel | Aceitação |
|---|---|---|---|---|
| T1.01 | Esqueleto do repositório e Compose de desenvolvimento (api, worker, web, postgres, minio) | — | A1 | `make subir && curl -s localhost:8000/saude → {"ok":true}` |
| T1.02 | Migrações do núcleo, três papéis de banco e RLS forçado | T1.01 | A1 | `make migrar → "0 migrações pendentes"` e `make sql-sem-contexto → "0 linhas"` |
| T1.03 | Login, sessão, RBAC, contexto de empresa por requisição | T1.02 | A1 | `pytest tests/nucleo/test_auth.py -q → 0 failed` |
| T1.04 | Suíte de isolamento entre empresas (toda tabela e toda rota) | T1.02 | A5 | `make teste-isolamento → "0 failed"` e `make tabelas-sem-politica → ""` |
| T1.05 | Fila, saída com idempotência, fila morta e vigia | T1.02 | A1 | `pytest tests/vigia -q → 0 failed` (inclui matar o worker no meio e conferir execução única) |
| T1.06 | Módulos por empresa (manifesto, ligar, desligar) | T1.03 | A1 | `make teste-modulos → rota de módulo desligado responde 403 "modulo_nao_contratado"` |
| T1.07 | Motor de produção: resolução, motor falso, orçamento, registro de uso | T1.02 | A3 | `pytest tests/motor -q → 0 failed` e `make motor-sem-rede → "nenhuma conexão externa"` |
| T1.08 | Autonomia: níveis AL2/AL4/AL5, pedido de aprovação, teto por tipo de ação | T1.05 | A3 | `pytest tests/autonomia -q → 0 failed` |
| T1.09 | Painel: login, base de navegação, painel global enxuto (empresas, módulos, botões de parada) | T1.03, T1.06 | A2 | `make e2e-painel-base → 0 failed` |
| T1.10 | Scripts de backup e restauração com conferência | T1.02 | A1 | `infra/backup.sh && infra/restaurar.sh --verificar → "restauração conferida"` |
| T1.11 | Empresa de demonstração com dados sintéticos | T1.02 | A6 | `make semear-demo → "demo: 120 imóveis, 5 corretores, 40 leads"` |
| T1.12 | `make teste` único e definição do pipeline | T1.03–T1.08 | A5 | `make teste → 0 failed` em clone limpo |
| T1.13 | Revisão independente da F1 | todas | A5 (sessão nova) | relatório em `TESTES.md` com veredito e pendências |

**Entrega utilizável da F1:** plataforma instalável localmente, com duas empresas isoladas, painel de
login e painel global, sem funcionalidade imobiliária.

### F2 — Imóveis, atendimento, CRM, WhatsApp, agendamento (fecha o MVP)

| id | Objetivo | Depende | Papel | Aceitação |
|---|---|---|---|---|
| T2.01 | Imóveis: cadastro, fotos, histórico, disponibilidade | F1 | A4 | `pytest tests/imoveis -q → 0 failed` (inclui "indisponível nunca volta na busca") |
| T2.02 | Importação por planilha e por XML, com relatório de erros e duplicidades | T2.01 | A4 | `make importar-demo → "importados: N, rejeitados: M, duplicados: K"` e reimportar não duplica |
| T2.03 | CRM: contato, lead, funil, origem, roleta | F1 | A4 | `pytest tests/crm -q → 0 failed` |
| T2.04 | Agenda: horários do corretor, visita, confirmação, lembrete | T2.03 | A4 | `pytest tests/agenda -q → 0 failed` (inclui conflito de horário) |
| T2.05 | Canal site: widget e API de mensagens | T1.05 | A3 | `make e2e-widget → 0 failed` |
| T2.06 | Canal WhatsApp Cloud API contra servidor simulado (assinatura do webhook, janela de 24 h, idempotência) | T1.05 | A3 | `pytest tests/canais/whatsapp_cloud -q → 0 failed` |
| T2.07 | Canal Evolution (porta do projeto interno de atendimento) | T1.05 | A3 | `pytest tests/canais/evolution -q → 0 failed` |
| T2.08 | Telegram da equipe: lead novo, assumir, aprovar | T2.03 | A3 | `pytest tests/canais/telegram -q → 0 failed` |
| T2.09 | Orquestrador e portões (descadastro, horário, humano no controle, orçamento) | T2.05 | A3 | `pytest tests/orquestrador -q → 0 failed` |
| T2.10 | Agente de atendimento, ferramentas e validador de resposta | T2.01, T2.04, T2.09, T1.07 | A3 | `pytest tests/atendimento -q → 0 failed` (motor falso) |
| T2.11 | Conjunto de avaliação: 60 conversas, incluindo invenção de imóvel e injeção de instrução | T2.10 | A5 | `make avaliar MOTOR=falso → "0 respostas com fato sem fonte"` |
| T2.12 | Painel: conversas, leads, imóveis, agenda, autonomia, consumo, auditoria | T2.01–T2.04 | A2 | `make e2e-painel → 0 failed` e `make botoes-mortos → ""` |
| T2.13 | Auditoria por regras e relatório diário | T2.03, T2.04 | A4 | `make auditoria-demo → relatório com ≥ 1 achado por regra semeada` |
| T2.14 | E2E do cenário de 10 passos e dos cenários de falha | T2.05–T2.13 | A5 | `make e2e-cenario → "10/10 passos"` e `make e2e-falhas → 0 failed` |
| T2.15 | Homologação parcial: instalar em VPS limpa | T2.14, **P-04** | A1 | `infra/instalar.sh` em máquina limpa `→ /saude ok` em HTTPS |
| T2.16 | Validação real: número de WhatsApp, modelo pago, imobiliária-piloto | T2.15, **P-01, P-02, P-03** | A3 + Nei | integrações passam a "Validada em ambiente real" com evidência em `TESTES.md` |
| T2.17 | Custo medido de 50 conversas reais; atualizar `CUSTOS.md` | T2.16 | A5 | `make custo-relatorio → tabela por conversa` |
| T2.18 | Revisão independente e relatório da F2 | todas | A5 (sessão nova) | veredito "pronto para homologação parcial" ou lista do que falta |

**T2.01 a T2.14 não dependem de nenhuma decisão externa**: usam motor falso, servidor simulado e empresa
de demonstração. T2.15 a T2.17 esperam o Nei.

### F3 — Locação (atendimento), documentos, mais canais

| id | Objetivo | Depende | Papel | Aceitação |
|---|---|---|---|---|
| T3.01 | Papéis proprietário e inquilino; roteamento comercial × administrativo | F2 | A7 | `pytest tests/locacao/test_roteamento.py → 0 failed` |
| T3.02 | Chamado de manutenção com fotos e acompanhamento | T3.01 | A7 | `make e2e-manutencao → 0 failed` |
| T3.03 | Funções de multa e reajuste, determinísticas, sempre em AL4 | T3.01 | A7 | `pytest tests/locacao/test_calculos.py → 0 failed` (tabela de casos conferida por humano) |
| T3.04 | Recebimento de documentos, checklist, extração com conferência humana | T3.01, T1.01 (arquivos) | A7 | `make e2e-documentos → 0 failed` |
| T3.05 | E-mail e formulários como canais; áudio do WhatsApp | T2.09, P-11 | A3 | `pytest tests/canais → 0 failed` |
| T3.06 | Follow-up com modelos aprovados pela Meta | T2.16 e aprovação de modelos pela Meta | A3 | depende de aprovação dos modelos; estado registrado |

### F4 — Marketing

| id | Objetivo | Depende | Papel | Aceitação |
|---|---|---|---|---|
| T4.01 | Título e descrição de anúncio com validador contra a ficha | T2.01, T1.07 | A8 | `make avaliar-anuncios → "0 características não presentes na ficha"` |
| T4.02 | Calendário editorial e fila de aprovação (AL4) | T4.01, T1.08 | A8 | `make e2e-marketing → 0 failed` |
| T4.03 | Prova de conceito: vídeo a partir das fotos em servidor sem GPU, com custo e tempo medidos | T2.01 | A8 | relatório em `TESTES.md` com tempo por vídeo |
| T4.04 | Publicação por contas autorizadas pela imobiliária | T4.02, T6.01 e aprovação de app nas redes | A8 + A10 | bloqueada até aprovação de app nas plataformas |

### F5 — Inteligência do próprio dado, captação na carteira, auditoria com modelo

| id | Objetivo | Depende | Papel | Aceitação |
|---|---|---|---|---|
| T5.01 | Indicadores do estoque e da demanda próprios | T2.01, T2.03 | A9 | `pytest tests/inteligencia → 0 failed`; toda linha com origem e data |
| T5.02 | Auditor por modelo, independente do atendente | T2.11, T2.13, P-01 | A9 + A5 | `make avaliar-auditor → acha ≥ 90% dos erros semeados` |
| T5.03 | Contato com proprietários da carteira (atualizar anúncio, captar) com consentimento | T3.01, T3.06 | A9 | `make e2e-captacao → 0 failed` |
| T5.04 | Promoção de autonomia por evidência e quarentena completa | T1.08, T2.11 | A3 | `pytest tests/autonomia/test_promocao.py → 0 failed` |
| T5.05 | Presença nas IAs dentro do painel | F2 | A9 | reusa testes do kit |

### F6 — Integrações, faturamento, contratação modular

| id | Objetivo | Depende | Papel | Aceitação |
|---|---|---|---|---|
| T6.01 | Central de integrações: credencial cifrada, estado, limite, retentativa, desativação | F1 | A10 | `pytest tests/integracoes/test_central.py → 0 failed` |
| T6.02 | Primeiro adaptador de CRM, escolhido pelo cliente pagante | T6.01 e credencial de cliente | A10 | estado "Testada em dev"; "Validada" só com credencial real |
| T6.03 | Leads de portais | T6.01, P-12 | A10 | bloqueada até credenciamento |
| T6.04 | Planos, limites, recorrência e inadimplência (Asaas) | T1.06, P-10 | A10 | `make e2e-faturamento-sandbox → 0 failed` |
| T6.05 | Google Calendar | T2.04, T6.01 | A10 | estado conforme validação |
| T6.06 | Exportação e exclusão de dados do cliente | F2 | A10 | `make e2e-lgpd → 0 failed` |

### F7 — Segurança, desempenho, recuperação, homologação

| id | Objetivo | Depende | Papel | Aceitação |
|---|---|---|---|---|
| T7.01 | Teste de carga e concorrência; decidir Redis com número na mão | F2 | A5 | relatório com capacidade medida |
| T7.02 | Revisão de segurança independente | F2 | A5 | 0 falha crítica aberta |
| T7.03 | Queda de provedor, reinício no meio de tarefa, restauração de backup em homologação | T2.15 | A5 | `make e2e-recuperacao → 0 failed` |
| T7.04 | Segundo fator, limites de taxa, antiabuso | T1.03 | A1 | `pytest tests/seguranca → 0 failed` |

### F8 — Documentação, demonstração, preparação para produção

| id | Objetivo | Depende | Papel | Aceitação |
|---|---|---|---|---|
| T8.01 | Manuais (instalação, administrador, imobiliária, corretor, agentes, integrações) | F2 (revisto a cada fase) | A6 | instalação refeita por agente novo só com o manual |
| T8.02 | Site do produto e demonstração (skill `projetos-landing-guia`) | T8.01, P-05, P-09 | A6 | `guia/index.html` no ar após autorização de publicar |
| T8.03 | `PLAYBOOK.md` (skill `playbook-implementacao`) | F2 | A6 | arquivo existe e foi revisado |
| T8.04 | Relatório final (seção 29 da missão) | todas | A0 | entregue ao Nei |

## 5. Ordem por valor e risco (depois do MVP)

1. **Follow-up com modelos aprovados e áudio** (F3, parte) — aumenta conversão do que já existe.
2. **Auditor por modelo e promoção de autonomia** (F5, parte) — diferencial, sem dependência externa.
3. **Texto de anúncio** (F4, parte) — barato, vendável como módulo avulso.
4. **Primeira integração de CRM e cobrança** (F6) — quando houver cliente pedindo e pagando.
5. **Atendimento de locação e documentos** (F3) — valor alto, mas risco jurídico e dependência de ERP.
6. **Vídeo, mercado, captação** (F4, F5) — por último.

## 6. O que recomendo cortar ou adiar, e por quê

| Item da missão | Recomendação | Motivo |
|---|---|---|
| Score de crédito e recomendação aprovar/recusar por IA (seção 9) | **Cortar** | Decisão automatizada sobre pessoa (LGPD), depende de contrato com bureau, e a própria missão proíbe aprovar por inferência |
| Monitorar preços de concorrentes e prospectar proprietários em portais (seções 11 e 12) | **Cortar até existir fonte autorizada** | Termos dos portais não confirmados; dado pessoal de terceiros; o dado é produto pago do Grupo OLX |
| Contratos, pagamentos, repasses e garantias (seção 8) | **Cortar** | É um ERP de locação; os concorrentes integram com ERPs existentes em vez de refazer |
| Vídeo com avatar para clientes (seção 10) | **Cortar** | Sistemas internos são presos à identidade do Nei e à assinatura do HeyGen |
| 17 integrações (seção 15) | **Adiar**; fazer 3 no MVP (WhatsApp, Evolution, Telegram) e as demais sob demanda | Sem credencial e sem cliente não há como validar; Kenlo só por parceria, Tecimob, Sami e Imovelweb sem documentação oficial localizada. Alternativa mais barata: publicar um contrato de webhook de lead, como a Plaza faz |
| Faturamento automático (seção 21) | **Adiar para F6** | Primeiros clientes por cobrança manual |
| Redis, pgvector, RPA (seção 4, 16) | **Adiar** até medição | A missão pede evitar complexidade e "necessidade comprovada" |
| Teste de carga para "milhares de imobiliárias" | **Adiar para F7** | Antes do primeiro cliente não há perfil de carga real |
| Painel global completo (MRR, margem, incidentes) | **Adiar para F6** | Só faz sentido com faturamento |
| Expansão a advocacia, contabilidade, seguros | **Fora deste plano** | O núcleo (empresa, fila, motor, autonomia) fica genérico; nada além disso |

## 7. O que depende de fora

| Dependência | Bloqueia | Pendência |
|---|---|---|
| API de modelo paga para atendimento | T2.16, T2.17 | P-01 |
| Conta Meta Business verificada, número, forma de pagamento | T2.16 (canal oficial) | P-02, P-06 |
| Cadastro de parceiro na Meta (cadastro incorporado), se o piloto quiser manter o número atual no aplicativo | T2.16 (canal oficial com número atual) | **P-12, no caminho crítico nesse caso** |
| Imobiliária-piloto e acesso ao XML/planilha dela | T2.16 | P-03 |
| VPS de homologação e domínio | T2.15 | P-04, P-05 |
| Revisão jurídica (termos, privacidade, contrato de tratamento) | abrir para cliente real | P-08 |
| Credenciamento no Grupo OLX | T6.03 | P-12 |
| Contrato com bureau | integração de crédito (fora do plano até haver contrato) | — |
| Conta Asaas da operação | T6.04 | P-10 |
| Aprovação de modelos de mensagem pela Meta | T3.06 | depois de P-02 |
| Aprovação de apps nas redes sociais | T4.04 | futuro |

## 8. Regras de parada

Parar e chamar o Nei quando: três ciclos sem critério novo aprovado; plano de fechamento repetido sem
fechar; qualquer gasto, contratação, publicação ou ação irreversível; credencial ausente; decisão de
negócio. Fora isso, decisões técnicas reversíveis seguem sem aprovação e são registradas em `DECISOES.md`.
