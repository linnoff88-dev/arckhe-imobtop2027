# CUSTOS — estimativa de operação

Estado: **estimativa da Fase 0. Nenhum custo foi medido**; não há sistema rodando. Cada preço tem fonte e
data em `PESQUISA.md` (seções 2, 5 e 6), lidos em 12/12/2026. Câmbio usado: **R$ 5,70 por dólar**
(PTAX de venda de 04/12/2026 = R$ 5,6934, fonte secundária). A partir da F2 este arquivo passa a
registrar custo **medido** pela tabela `uso_modelo` e pelos recibos da Meta.

## 0. Fontes dos preços (lidas em 12/12/2026)

| Preço | Fonte |
|---|---|
| Modelos Anthropic (Haiku 5.5, Sonnet 5.5, Opus 5.5) | https://platform.claude.com/docs/en/about-claude/pricing |
| Modelos OpenAI (gpt-6-luna, gpt-6.1-terra, gpt-6.2-sol) | https://developers.openai.com/api/docs/pricing |
| Modelos Google (Gemini 4 Hydrogen) | https://ai.google.dev/gemini-api/docs/pricing |
| Taxa do OpenRouter | https://openrouter.ai/pricing |
| WhatsApp: regras, franquia de 1.000 e cobrança de serviço desde 01/10/2026 | https://developers.facebook.com/docs/whatsapp/pricing |
| WhatsApp: US$ 0,0068 por mensagem para o Brasil | https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing/non-template-messages/ |
| WhatsApp em reais (R$ 0,0350 e R$ 0,3217; revendedor, não oficial) | https://chatmaxima.com/whatsapp-api-pricing/brazil/ |
| Asaas | https://www.asaas.com/precos-e-taxas |
| Cloudflare R2 | https://developers.cloudflare.com/r2/pricing/ |
| Hetzner Cloud | https://www.hetzner.com/cloud/ |
| Tecimob (referência de mercado) | https://tecimob.com.br/planos |
| Câmbio (PTAX de 04/12/2026, fonte secundária) | https://brapi.dev/mercado/indicadores/dolar-ptax |

## 1. Custo de construção

| Item | Custo adicional | Observação |
|---|---|---|
| Agentes de código (Claude Code, Codex) | R$ 0 além das assinaturas já pagas | Limitado pela cota das assinaturas; o controle interno de assinaturas alterna entre elas |
| Máquina de desenvolvimento | R$ 0 | Já existente |
| APIs de modelo durante o desenvolvimento | R$ 0 | Testes usam o motor falso; nenhuma API é chamada sem autorização |

## 2. Custo variável por conversa (fórmula)

```
custo_conversa = custo_modelo + custo_whatsapp

custo_modelo   = chamadas × (entrada × P_entrada + cache × P_cache + saída × P_saída) / 1.000.000
custo_whatsapp = mensagens_cobradas × tarifa_serviço
```

### 2.1 Premissas (a medir na F2; hoje são hipóteses)

| Premissa | Valor | Por quê |
|---|---|---|
| Respostas da IA por conversa | 12 | Qualificar, recomendar e agendar; exemplo das páginas dos concorrentes tem 6 a 10 |
| Chamadas ao modelo por resposta | 1,6 | Parte das respostas usa ferramenta (busca de imóvel, agenda) e exige segunda chamada |
| Chamadas por conversa | 19 | 12 × 1,6 |
| Tokens de entrada novos por chamada | 3.000 | Histórico recente + retorno de ferramentas |
| Tokens lidos de cache por chamada | 3.000 | Instruções e definição das ferramentas, fixas |
| Tokens de saída por chamada | 250 | Resposta curta de WhatsApp |
| Mensagens entregues por conversa | 18 | 12 de texto + 6 de foto/link |

Não entram na conta: gravação de cache, transcrição de áudio, classificação de intenção por modelo
separado e auditoria por modelo. Na família Claude a contagem de tokens para o mesmo texto é cerca de 30%
maior (aviso da página de preços da Anthropic); somar essa margem ao comparar.

### 2.2 Custo do modelo por conversa

Por conversa: 57.000 tokens de entrada, 57.000 de cache e 4.750 de saída.

| Modelo | Conta (US$) | US$ | R$ |
|---|---|---|---|
| Claude Haiku 5.5 ou gpt-6-luna | 0,057×0,10 + 0,057×0,01 + 0,00475×0,50 | 0,0086 | **0,05** |
| gpt-6.1-terra | 0,057×1 + 0,057×0,05 + 0,00475×5 | 0,084 | **0,48** |
| Gemini 4 Hydrogen | 0,057×1,5 + 0,057×0,075 + 0,00475×7,5 | 0,125 | **0,71** |
| Claude Sonnet 5.5 ou gpt-6.2-sol | 0,057×2 + 0,057×0,10 + 0,00475×10 | 0,167 | **0,95** |
| Claude Opus 5.5 | 0,057×4 + 0,057×0,20 + 0,00475×20 | 0,334 | **1,91** |

Qual modelo atende com qualidade suficiente **não se sabe**: depende da avaliação da F2 (conjunto de
conversas de teste). A diferença entre a primeira e a última linha é de quase 40 vezes.

### 2.3 Custo do WhatsApp por conversa (API oficial)

- Tarifa de serviço para o Brasil: **US$ 0,0068 por mensagem** (exemplo da própria Meta, base
  01/07/2026) = R$ 0,039. Revendedor publica R$ 0,035. Tabela oficial em reais: não confirmada.
- 18 mensagens × R$ 0,039 = **R$ 0,70 por conversa**, depois da franquia.
- Franquia: 1.000 mensagens de serviço por mês por número ≈ **55 conversas grátis por mês**.
- Lead vindo de anúncio "clique para o WhatsApp": janela gratuita de até 7 dias.
- Mensagem fora da janela de 24 h exige modelo aprovado: utilidade ≈ R$ 0,039; **marketing ≈ R$ 0,32
  por mensagem** (valor de revendedor, não confirmado). Reativar 1.000 leads frios custaria perto de
  R$ 320.
- Tarifas mudam até uma vez por trimestre; há nova tabela em 01/01/2027.

Com Evolution/Baileys o custo por mensagem é zero, mas o canal não é oficial (ver `RISCOS.md`, R-02).

### 2.4 Resumo por conversa

| Cenário | Modelo | WhatsApp | Total |
|---|---|---|---|
| Modelo pequeno + API oficial | R$ 0,05 | R$ 0,70 | **R$ 0,75** |
| Modelo médio + API oficial | R$ 0,95 | R$ 0,70 | **R$ 1,65** |
| Modelo pequeno + Evolution | R$ 0,05 | R$ 0 | **R$ 0,05** |

**Achado:** depois da mudança de 01/10/2026, com modelo pequeno a entrega no WhatsApp custa cerca de 14
vezes mais que a IA. A escolha de quem paga a Meta (pendência P-06) muda a margem mais do que a escolha
do modelo.

## 3. Custo variável por imobiliária e por mês

Um número de WhatsApp por imobiliária; franquia de 1.000 mensagens descontada.

| Conversas/mês | Mensagens cobradas | WhatsApp | Modelo pequeno | Modelo médio (terra) | Modelo médio-alto (Sonnet/sol) |
|---|---|---|---|---|---|
| 300 | 4.400 | R$ 171 | R$ 15 | R$ 144 | R$ 285 |
| 1.000 | 17.000 | R$ 660 | R$ 49 | R$ 480 | R$ 950 |
| 5.000 | 89.000 | R$ 3.453 | R$ 245 | R$ 2.400 | R$ 4.750 |

## 4. Custo fixo estimado

| Item | Estimativa | Fonte / observação |
|---|---|---|
| Servidor de homologação + produção | € 5,49 a € 36,99 por servidor por mês | Hetzner Cloud; especificação por plano não confirmada. O Nei já opera VPS; usar a existente é decisão dele (P-04) |
| Armazenamento de fotos e documentos | US$ 0,015 a 0,0185 por GB-mês, sem custo de saída | Cloudflare R2. 10 mil imóveis × 20 fotos × 300 KB ≈ 60 GB ≈ US$ 1,11/mês |
| Domínio e certificado | Domínio a contratar; HTTPS gratuito (Let's Encrypt) | Preço do domínio não pesquisado |
| Telegram (equipe) | R$ 0 | Bot API gratuita |
| Evolution API | R$ 0 de licença | Código aberto, hospedada no mesmo servidor |
| Cobrança dos clientes (Asaas) | cartão a partir de R$ 0,49 + 2,99% por cobrança; Pix/boleto entre R$ 0,79 e R$ 1,59 | Faixa e período promocional não confirmados |
| Análise de crédito (bureau) | Não estimado | Depende de contrato; fora do MVP |
| Transcrição de áudio em produção | Não estimado | Preço por minuto não confirmado; decisão em P-11 |
| Vídeo com avatar para clientes | Não estimado | Exige API paga de avatar; fora do MVP |

## 5. O que os números dizem para o preço (hipótese, decisão do Nei)

- Imobiliária pequena com 300 conversas por mês custa, em variável, de **R$ 186** (modelo pequeno) a
  **R$ 456** (modelo médio-alto), se a plataforma pagar a Meta.
- Se a conta da Meta ficar no nome e no cartão da imobiliária, o variável da plataforma cai para
  **R$ 15 a R$ 285**.
- Um plano precisa embutir franquia de conversas e cobrar excedente; "ilimitado" não fecha a conta.
- Referência de mercado com preço público: Tecimob (site + CRM, sem IA de atendimento) a R$ 129,90/mês.
  Plaza, Lais e Domi não publicam preço.

## 6. Como este arquivo será mantido

- F2 em diante: tabela `uso_modelo` grava tokens e custo informado pelo provedor a cada chamada;
  `consumo` grava mensagens por categoria. Relatório mensal por empresa e por agente substitui as
  premissas da seção 2.1.
- Toda troca de modelo registra custo e qualidade antes e depois (quarentena).
- Preços de terceiros são relidos a cada fase, com data.
