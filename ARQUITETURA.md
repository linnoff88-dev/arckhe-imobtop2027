# ARQUITETURA — plataforma imobiliária multiempresa

Estado: **proposta da Fase 0. Nada implementado.** As escolhas reversíveis estão em `DECISOES.md`; as
de quem for usar, em `ANTES_DE_USAR.md`.

## 1. Princípios

1. **Uma fatia vertical que funciona antes de qualquer módulo novo.** O caminho mensagem → resposta →
   visita → corretor → CRM → auditoria → painel precisa estar de pé, com testes, antes de abrir a F3.
2. **A IA conversa; o código decide e calcula.** Preço, disponibilidade, horário, multa e permissão saem
   de funções determinísticas com teste. O modelo só escolhe qual função chamar e redige a resposta.
3. **Empresa é fronteira de dados no banco**, não só no código (RLS do Postgres).
4. **Tudo que sai para o mundo passa por fila persistente**, com chave de idempotência e registro.
5. **Poucas peças.** Cada componente a mais é mais um que pode cair às 3 h da manhã com um só operador.
6. **Módulo é pasta com manifesto, migrações e testes próprios**, ligado por empresa.

## 2. Visão geral

```mermaid
flowchart TB
  subgraph Entradas
    WA[WhatsApp<br/>Cloud API ou Evolution]
    SITE[Widget do site]
    FORM[Formulários / API de leads]
    XML[XML ou planilha de imóveis]
  end

  subgraph Borda
    PROXY[Proxy HTTPS]
    HOOK[Receptor de webhooks<br/>valida assinatura, grava e responde 200]
  end

  subgraph Nucleo["Núcleo (FastAPI)"]
    AUTH[Autenticação, RBAC,<br/>contexto de empresa]
    ORQ[Orquestrador<br/>empresa, contato, intenção,<br/>permissão, autonomia]
    AGT[Agentes<br/>atendimento/comercial no MVP]
    FERR[Ferramentas tipadas<br/>buscar_imoveis, propor_visita,<br/>chamar_corretor, registrar_duvida]
    VAL[Validador de resposta<br/>só fato vindo de ferramenta]
    AUT[Autonomia AL1–AL5<br/>aprovação humana, quarentena]
    MOTOR[Motor de produção<br/>política, orçamento, fallback,<br/>custo por chamada]
  end

  subgraph Dominio["Módulos de domínio"]
    IMO[Imóveis]
    CRM[CRM e funil]
    AGE[Agenda de visitas]
    AUD[Auditoria comercial]
    FAT[Planos e consumo]
  end

  subgraph Trabalho["Execução assíncrona"]
    FILA[(Fila em Postgres<br/>tarefa, saída, morta)]
    WORK[Workers]
    VIG[Vigia<br/>batimento, tempo limite,<br/>retentativa, alerta]
  end

  subgraph Dados
    PG[(PostgreSQL<br/>RLS por empresa)]
    OBJ[(Arquivos<br/>S3-compatível)]
  end

  subgraph Saidas
    TG[Telegram da equipe]
    PAINEL[Painel da imobiliária<br/>e painel global · Next.js]
    LLM[APIs de modelos<br/>contratadas]
  end

  WA --> PROXY
  SITE --> PROXY
  FORM --> PROXY
  PROXY --> HOOK --> FILA
  XML --> WORK
  FILA --> WORK --> ORQ
  ORQ --> AGT --> FERR --> Dominio
  AGT --> MOTOR --> LLM
  AGT --> VAL --> AUT
  AUT -->|AL5: envia| FILA
  AUT -->|AL4: pede aprovação| PAINEL
  AUT -->|AL4: pede aprovação| TG
  WORK --> WA
  WORK --> TG
  Dominio --> PG
  Nucleo --> PG
  IMO --> OBJ
  VIG --> FILA
  VIG --> TG
  PAINEL --> AUTH --> Dominio
  AUD --> PG
```

## 3. Stack e justificativa

| Camada | Escolha | Por quê (o que já existe no ecossistema) | Alternativa descartada |
|---|---|---|---|
| API e workers | **Python 3.12 + FastAPI** | É a linguagem de tudo que tem teste em atendimento (projetos internos); os adaptadores de Evolution/Telegram são Python; a missão também indica FastAPI | Node/Express + Prisma: o projeto imobiliário nessa linha não tem teste e referencia modelos ausentes do próprio esquema |
| Banco | **PostgreSQL 16+ com RLS forçado** | Postgres já roda em vários projetos; há um projeto interno com o SQL de RLS, papéis e auditoria pronto para portar | SQLite por empresa (modelo do projeto interno de atendimento): simples, mas sem painel global, sem faturamento consolidado e com uma migração por cliente |
| Acesso a dados | SQL com migrações versionadas (Alembic) e consultas explícitas | RLS exige controlar a transação (`SET LOCAL app.empresa_id`); menos mágica, mais fácil de auditar | ORM com escopo por código apenas: um `where` esquecido vaza dados |
| Fila e agendamento | **Tabelas no Postgres** (`tarefa`, `saida`, `tarefa_morta`) com `FOR UPDATE SKIP LOCKED` | Uma peça a menos; transação única entre "gravei o lead" e "agendei o aviso"; padrão de fila persistente do projeto interno de fila | Redis + biblioteca de filas: entra só se o teste de carga da F7 mostrar necessidade (D-04) |
| Cache e limite de taxa | Postgres + memória do processo no MVP | Volume do piloto não justifica mais uma peça | Redis desde o início |
| Painéis | **Next.js (App Router) + Tailwind + componentes shadcn** | Já usados em outros projetos; a missão indica React/Next.js | Painel em HTML/JS puro (projeto interno de atendimento): não escala para dezenas de telas |
| Arquivos | Interface S3; **MinIO** no Compose em dev, provedor a decidir em produção | Fotos e documentos; a missão pede S3-compatível | Disco local sem interface: prende à máquina |
| Busca de imóveis | Filtros SQL + índice geográfico simples (bairro/cidade) + texto em português (`tsvector`) | O cliente fala em quartos, bairro e preço: isso é filtro, não vetor | **pgvector fora do MVP**; entra quando houver medição de que o filtro não basta (a missão pede "necessidade comprovada") |
| Proxy | Caddy ou Nginx (decisão do agente de infraestrutura) | Nginx já usado; Caddy simplifica HTTPS | — |
| Implantação | **Docker Compose** em VPS Linux; perfis `dev`, `homolog`, `prod` | Padrão do projeto interno de atendimento (instalador de VPS, contêiner sem root, health check) | Kubernetes: complexidade sem necessidade |
| Observação | Logs JSON, `/saude`, métricas em tabela, alerta no Telegram | Padrão `vistoria` do `continua` | Pilha de observabilidade completa: depois |

## 4. Multiempresa

- **Um banco, um esquema, coluna `empresa_id` em toda tabela de negócio.**
- **RLS com `FORCE ROW LEVEL SECURITY`**: a política compara `empresa_id` com `current_setting('app.empresa_id')`,
  definido por `SET LOCAL` no início de cada transação. Sem contexto, a consulta devolve zero linhas.
- **Três papéis de banco**: `dono_migracao` (só migrações), `app` (API e workers, sem
  `BYPASSRLS`), `auditor_escrita` (só insere na trilha de auditoria).
- **Painel global** usa um caminho separado, com papel próprio, consultas agregadas e registro de cada
  acesso a dado de empresa.
- **Identificação da empresa na entrada**: pelo número/instância do WhatsApp, pela chave pública do
  widget ou pelo token da API. Nunca pelo conteúdo da mensagem.
- **Arquivos**: prefixo por empresa e URL assinada de curta duração.
- **Prova**: suíte `tests/isolamento/` que, para cada tabela e cada rota, tenta ler e escrever dado da
  empresa B com credencial da empresa A e exige falha. Tabela nova sem política quebra o teste.
- **Por empresa**: usuários e papéis, corretores, identidade visual, base de conhecimento, configuração
  dos agentes, integrações com credenciais cifradas, módulos ligados, limites de consumo, nível de
  autonomia por automação.

## 5. Orquestrador e agentes

Fluxo de uma mensagem recebida (cada passo é uma tarefa persistida):

1. **Recepção**: o webhook valida a assinatura, grava o evento cru com chave de idempotência e responde.
2. **Contexto**: resolve empresa, canal e contato; junta mensagens picadas (espera curta); transcreve
   áudio se o módulo estiver ligado.
3. **Portões determinísticos**: descadastro ("sair"), consentimento, horário, conversa em mãos de humano,
   orçamento da empresa, agente desativado. Qualquer portão pode encerrar o fluxo sem chamar modelo.
4. **Roteamento**: classifica a intenção (comercial, administrativo, humano, fora de escopo) e escolhe o
   agente. No MVP existe um agente: **atendimento/comercial**.
5. **Agente**: laço com ferramentas tipadas. O agente não tem SQL, terminal nem credenciais; só chama
   funções que já recebem a empresa do contexto.
6. **Validador**: toda menção a imóvel, valor, disponibilidade ou horário precisa bater com o retorno de
   uma ferramenta daquele turno. Não bateu → a resposta é descartada, a dúvida é registrada e a conversa
   vai para humano.
7. **Autonomia**: consulta o nível da ação (seção 6). AL5 enfileira o envio; AL4 cria pedido de
   aprovação no painel e no Telegram.
8. **Saída**: tabela `saida` (padrão "outbox"); o worker envia pelo adaptador do canal e registra o
   retorno. Reenvio usa a mesma chave, sem duplicar.

**Agentes previstos e quando entram:** atendimento/comercial (MVP) · auditor comercial (MVP, por regras;
com modelo depois) · administrativo de locação (F3) · documental (F3) · marketing (F4) · inteligência de
mercado e captação (F5). Cada agente é um módulo com: instruções versionadas, lista de ferramentas
permitidas, perfil de motor e casos de avaliação.

**Proteção contra instrução maliciosa:** texto do cliente, de documento ou de página externa entra sempre
como dado, em bloco delimitado, nunca nas instruções; ferramentas validam argumentos; ações com efeito
passam pela autonomia; há casos de teste com tentativas de injeção (`tests/seguranca/`).

## 6. Autonomia AL1–AL5

| Nível | Significado no produto |
|---|---|
| AL1 | Manual: a automação só existe como rascunho para testes internos |
| AL2 | Assistida: sugere a resposta ao humano, que envia |
| AL3 | Construção/manutenção: a automação roda em sombra (registra o que faria, não envia) |
| AL4 | Executa após aprovação humana por ação |
| AL5 | Executa sozinha, monitorada e auditada |

- O nível é guardado por **empresa × automação** (ex.: "responder dúvida de imóvel", "agendar visita",
  "follow-up de lead parado", "alterar preço de imóvel", "enviar 2ª via").
- **Teto por tipo de ação**, definido no código: ações financeiras, contratuais, de crédito e alteração
  de dados cadastrais nunca passam de AL4.
- **Promoção** exige evidência registrada: número mínimo de execuções, taxa de aprovação sem edição e
  dias sem incidente, com limites configuráveis. A promoção é um ato de um humano com papel de gestor.
- **Rebaixamento automático** quando a taxa de falha ou de correção humana passa do limite.
- **Quarentena**: trocar modelo, esforço, instruções ou regra crítica cria uma versão nova que roda em
  sombra (AL3) ao lado da atual até ser comparada e liberada.
- **RPA**: fluxo estável e determinístico (lembrete de visita, 2ª via) vira regra de código sem modelo.
- Tudo é reversível por empresa e há botão de parada por agente, integração, módulo e empresa.

## 7. Motor de produção (o "EngineBridge" do produto)

Separação exigida pela seção 17 da missão:

| | Motores de construção | Motores de atendimento |
|---|---|---|
| Quem usa | Agentes que escrevem o código deste projeto | A plataforma, atendendo clientes das imobiliárias |
| Transporte | Assinaturas Claude Code e Codex, pelo controle interno de assinaturas atual | **API paga contratada** (decisão em `ANTES_DE_USAR.md`, P-01) |
| Governança | controle interno de assinaturas, como está | Módulo novo `motor`, dentro da plataforma |

O módulo `motor` herda de ferramentas internas anteriores:

- **Resolução** chamada > etapa > agente > empresa > global, devolvendo um registro com modelo, esforço e
  hash da configuração, guardado junto de cada resposta.
- **Adaptadores HTTP** por provedor atrás de uma interface única, mais um **motor falso determinístico**
  usado em todos os testes e no desenvolvimento (nenhuma API é chamada sem autorização).
- **Orçamento** por empresa e por agente (dia e mês); ao bater, bloqueia, avisa e cai para o humano.
- **Pool de cota e pausa** por chave; alternativa só a declarada na configuração; nunca troca
  silenciosa.
- **Custo** gravado a partir do uso informado pelo provedor (tokens de entrada, cache, saída), por
  chamada, empresa e agente.
- **Comparação de qualidade**: o mesmo conjunto de conversas de avaliação roda em cada perfil antes de
  uma troca (quarentena da seção 6).
- **Chave** só vai a hosts de uma lista permitida (padrão de projeto interno anterior).

## 8. Vigia e continuidade do produto

Peça nova, com os padrões do `continua`, da `vistoria` e do `execucao-longa/vigia.py`:

- Toda tarefa tem: tipo, empresa, chave de idempotência, tentativas, próxima execução, tempo limite do
  tipo, batimento do worker e estado (`pendente`, `rodando`, `feita`, `falhou`, `morta`).
- **Retentativa com espera crescente** e teto por tipo; passou do teto → `tarefa_morta` + alerta.
- **Varredor**: tarefa `rodando` sem batimento além do limite volta para `pendente` (ou morre, se já
  estourou as tentativas). Reinício do servidor não perde nada: o estado está no banco.
- **Sem ciclo infinito**: teto de tentativas, teto de passos por conversa e teto de gasto por conversa.
- **Vigiar o vigia**: um verificador externo ao processo (timer do sistema) confere se o vigia rodou nos
  últimos minutos e avisa no Telegram se não.
- **Relatório diário**: tarefas mortas, conversas sem resposta, falhas por integração, gasto do dia.

Para a **construção**, continuam valendo os arquivos e ferramentas já existentes: notas de continuidade,
`falhas.md`, `lessons.md`, pasta `longrun/` por fase, `continua.py --add` para esperas longas.

## 9. Canais

Contrato único de canal: `receber(evento) → mensagens normalizadas` e `enviar(mensagem) → recibo`.

| Canal | Adaptador | Estado planejado no MVP |
|---|---|---|
| WhatsApp oficial | Cloud API da Meta | Implementado e testado contra servidor simulado; validação real depende de conta e número (P-02) |
| WhatsApp não oficial | Evolution API (conector Baileys) | Opcional, para desenvolvimento e para piloto que aceite o risco por escrito |
| Chat do site | Widget próprio | Implementado |
| Equipe | Telegram (Bot API) | Implementado: lead novo, pedido de aprovação, alerta do vigia |
| E-mail, formulários, portais | — | F3 e F6 |

## 10. Módulos e comercialização

- Cada módulo vive em `modulos/<nome>/` com `manifesto.yaml` (nome, versão, dependências, permissões,
  ferramentas que expõe aos agentes, medidores de consumo), `migracoes/`, `rotas.py`, `servicos.py`,
  `testes/`.
- A tabela `empresa_modulo` liga e desliga por empresa; rota e ferramenta de módulo desligado respondem
  "módulo não contratado".
- Medidores (mensagens, conversas, tokens, tarefas) alimentam `consumo`, base dos planos e do
  faturamento (F6).
- Dependências permitidas: módulos de domínio dependem do **núcleo**, nunca uns dos outros diretamente;
  conversam por eventos na fila (ex.: `visita.agendada`).

Estrutura proposta do repositório:

```
imobtop2027/
  apps/api/          FastAPI (núcleo + carregador de módulos)
  apps/worker/       workers e vigia
  apps/web/          Next.js (painel da imobiliária e painel global)
  modulos/
    nucleo/          empresas, usuários, RBAC, auditoria, fila, autonomia
    motor/           motor de produção
    canais/          whatsapp_cloud, evolution, site, telegram
    imoveis/  crm/  agenda/  atendimento/  auditoria/  consumo/
  infra/             compose, proxy, scripts de instalar/atualizar/backup/restaurar
  tests/             e2e, isolamento, seguranca, carga
  docs/              manuais e diagramas
  longrun/           uma pasta por fase (execucao-longa)
```

## 11. Dados principais (MVP)

`empresa`, `usuario`, `papel`, `corretor`, `empresa_modulo`, `integracao` (credencial cifrada),
`contato` (pessoa: lead, proprietário, inquilino), `consentimento`, `imovel`, `imovel_foto`,
`imovel_historico`, `importacao`, `lead`, `necessidade`, `recomendacao` (lead × imóvel), `visita`,
`conversa`, `mensagem`, `duvida_sem_resposta`, `tarefa`, `saida`, `tarefa_morta`, `automacao`,
`autonomia`, `aprovacao`, `uso_modelo`, `consumo`, `auditoria_acesso`, `achado_auditoria`.

Origem dos campos: projetos internos anteriores (como lista, não como
código).

## 12. Segurança e LGPD no desenho

- Papel das partes: a imobiliária é a **controladora**; a plataforma é **operadora**. Exige contrato de
  tratamento de dados (pendência jurídica P-08).
- Senhas com algoritmo de derivação forte; sessão curta com renovação; segundo fator para papéis de
  gestão (F7); RBAC por papel e por módulo.
- Credenciais de integrações cifradas em repouso, com chave fora do banco.
- Exportação e exclusão de dados de um contato por comando; retenção configurável por empresa;
  descadastro tem prioridade sobre qualquer automação.
- Trilha de auditoria somente de inserção, com sequência monotônica.
- Backup diário com **teste de restauração automatizado** (a restauração é o critério, não o backup).
- Limite de taxa por contato, por empresa e por IP.

## 13. Ambientes e implantação

- `dev` (máquina local, motor falso, Evolution local com chip de teste), `homolog` (VPS, dados
  sintéticos), `prod` (VPS, só com autorização e plano de retorno).
- `infra/instalar.sh`, `atualizar.sh` (com migração e retorno à versão anterior), `backup.sh`,
  `restaurar.sh`; health check em todo contêiner; contêiner sem root.
- Pipeline: testes unitários, de isolamento e de segurança em todo commit; E2E antes de homologar.

## 14. O que esta arquitetura deixa de fora de propósito

Redis, pgvector, Kubernetes, microsserviços, busca vetorial, score de crédito por IA, raspagem de
portais, avatar em vídeo. Cada um tem a condição de entrada escrita em `DECISOES.md` ou `PLANO.md`.
