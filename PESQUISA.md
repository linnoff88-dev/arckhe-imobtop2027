# PESQUISA — Plaza, mercado e viabilidade das integrações

Todas as páginas foram lidas em **12/12/2026**, só conteúdo público, sem login. Cada fato traz a URL.
O que não foi possível ler está escrito como **não confirmado**. Números de resultado são declarações
das próprias empresas, sem verificação independente.

## 1. Plaza (Maya) — referência funcional

Fonte principal: https://www.useplaza.com.br/ e subpáginas.

### 1.1 Posicionamento e números declarados

- "5 módulos integrados", "+130 funcionalidades", "60+ integrações com CRMs e ERPs"
  (https://www.useplaza.com.br/).
- "Centenas de imobiliárias em todo o Brasil" (mesma página). Captação de R$ 5,5 milhões, citada na
  página com link para https://startupi.com.br/plaza-capta-5-milhoes/.
- Implementação completa "leva 28 dias"; dá para começar por um canal ou módulo (FAQ da página inicial).
- Atende "pelo mesmo número de WhatsApp que sua imobiliária já usa hoje", com IA e equipe no mesmo
  número (FAQ). **Como a Plaza faz isso: não confirmado**; o caminho oficial que existe está na seção 2.3.
- Casos declarados: Roque Imóveis 39% dos tickets resolvidos sem humano; Frias Neto 38%; SelfSpin +60%
  de visitas; Novolar +1.200 visitas agendadas em um mês.
- **Preço: não publicado.** O site só oferece "Agendar demo".

### 1.2 Os cinco módulos

| Módulo | O que a página descreve | URL |
|---|---|---|
| IA de Pré-atendimento | Resposta "em menos de 15 segundos, 24h"; qualifica; recomenda imóveis da base com geolocalização; agenda visita; **remarketing automático para leads que esfriaram**; **conversa com proprietários para atualizar anúncio e captar outros imóveis**; pede avaliação no Google quando detecta satisfação | /pre-atendimento |
| Esteira de Atendimento Imediato | Entrega o lead qualificado no WhatsApp do corretor com histórico; respeita a roleta; roteia por região, valor e tipo; manda ao lead o contato do corretor | /atendimento-imediato |
| Análise de Ficha com IA | Coleta CPF/CNPJ no agendamento; consulta bureau de crédito, processos judiciais, renda e antecedentes; emite "Plaza Score" com recomendação aprovar/atenção/recusar. A página de integrações cita "Serasa e Big Boost". A tela traz o aviso "Análise gerada por IA. Não é conclusiva" | /analise-ficha-com-ia |
| Omnichannel | Caixa de entrada única, IA e humanos no mesmo número, transferência entre atendentes e times, comercial e administrativo juntos | /omnichannel |
| Administrativo (Maya ADM) | Manutenção com fotos (IA "avalia responsabilidade pela Lei do Inquilinato", a imobiliária confirma com um clique), rescisão com cálculo de multa, 2ª via de boleto, dúvidas contratuais; "50% dos tickets resolvidos sem intervenção humana" | /administrativo |

Produto financeiro à parte: **Fiança Plaza** (garantia locatícia "a partir de 6% ao mês", cobrança
judicial incluída) — https://www.useplaza.com.br/fiancaplaza. Mostra que a Plaza monetiza também a
locação em si, o que não está no escopo da missão.

### 1.3 Integrações anunciadas

Página https://www.useplaza.com.br/integracoes: ranking de ERPs por profundidade (Kurole, Superlógica,
CasaSoft, Imobzi, Imobiliar, Apresenta.me, Nia, Imoview, Properfy, Socialar, Simob, Nido, Imobsoft,
Pleno, Jetimob, Spaic, Msys, Bitrix) em cinco tipos: boletos, contratos, documentos, tickets, extrato
de repasse. Portais: ZAP Imóveis, Viva Real, OLX, Chaves na Mão, Imovelweb, Net Imóveis. A página
inicial mostra ainda Kenlo, Midas, Sami Sistemas, Sigasoft, Roboticon, Imobi Brasil, CV CRM e RD Station.
A FAQ diz que a equipe de onboarding faz a configuração com as credenciais do cliente.

A Plaza publica no GitHub a especificação do que um CRM precisa oferecer para se integrar a ela: um
webhook de criação de lead e um endpoint que informa qual corretor já atende o cliente —
https://github.com/plazatechnologies/lead-documentation. Ou seja, parte das "60+ integrações" é feita do
lado do CRM, seguindo o contrato da Plaza. É um desenho a considerar na central de integrações (F6):
publicar um contrato de webhook simples em vez de escrever um adaptador por CRM.

### 1.4 Termos de uso (https://www.useplaza.com.br/termos)

- Não se responsabiliza por "decisões equivocadas, análises imprecisas" do conteúdo gerado pela IA.
- Declara dependência de fornecedores como "META (WhatsApp, Facebook, Instagram)".
- LGPD: compromisso genérico de conformidade.

### 1.5 Correção ao quadro "Diferencial pretendido × Plaza" da missão

A missão trata captação como "não confirmada na Plaza". **A página de pré-atendimento confirma**:
a Maya conversa com proprietários, atualiza preço/disponibilidade e pergunta se há outro imóvel
("Capta novos imóveis na mesma conversa"). Remarketing de leads frios e pedido de avaliação no Google
também estão lá. Não encontrei nas páginas da Plaza: vídeo automatizado, inteligência de preços de
mercado, auditoria comercial independente, presença nas IAs, níveis de autonomia configuráveis pelo
cliente. Esses continuam sendo espaço livre **em relação à Plaza**, mas ver `CONCORRENTES.md`: outros
concorrentes cobrem parte deles.

## 2. WhatsApp — o ponto que mais pesa no MVP

### 2.1 Preço da plataforma oficial (mudou em 01/10/2026)

Fonte: https://developers.facebook.com/docs/whatsapp/pricing (atualizada em 11/12/2026) e
https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing/non-template-messages/.

- A Meta cobra **por mensagem entregue**. Categorias: marketing, utilidade, autenticação, serviço e
  Meta Business Agent.
- **Desde 01/10/2026 as mensagens de serviço (respostas livres dentro da janela de 24 h) voltaram a ser
  cobradas**, pela mesma tarifa de utilidade/autenticação do mercado, sem desconto por volume. Estavam
  gratuitas desde 01/11/2024.
- **Franquia: 1.000 mensagens de serviço gratuitas por mês por número de telefone**, sem acúmulo. Sem
  forma de pagamento cadastrada, a Meta para de entregar depois da franquia.
- Janela de atendimento: abre por 24 h a cada mensagem do cliente; fora dela, só modelo (template)
  aprovado. Só se pode escrever a quem aceitou receber mensagens.
- Leads vindos de anúncio "clique para o WhatsApp" abrem janela gratuita de até 7 dias.
- Tarifa para o Brasil: a página de mensagens sem modelo usa **US$ 0,0068 por mensagem** de
  utilidade/autenticação/serviço para o Brasil (referência de 01/07/2026). A tabela oficial em reais é um
  arquivo para baixar que não consegui abrir: **valores em R$ não confirmados na fonte oficial**. Um
  revendedor publica R$ 0,0350 (utilidade/serviço) e R$ 0,3217 (marketing) por mensagem
  (https://chatmaxima.com/whatsapp-api-pricing/brazil/) — usar só como ordem de grandeza.
- Faturamento em reais disponível desde 01/07/2026; contas do Brasil precisam migrar até 30/06/2027.
- Há novo calendário de tarifas valendo em 01/01/2027.

Consequência: com ~18 mensagens entregues por conversa, a entrega no WhatsApp custa mais que o modelo de
IA quando se usa um modelo pequeno (conta em `CUSTOS.md`).

### 2.2 Regra para IA no WhatsApp

Fontes: https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing/ai-providers
e https://www.whatsapp.com/legal/business-solution-terms (o texto integral dos termos não abriu por
script: **cláusula completa não confirmada**; o resumo abaixo vem da página de preços da Meta e de
https://techcrunch.com/2025/10/18/whatssapp-changes-its-terms-to-bar-general-purpose-chatbots-from-its-platform).

- Desde 15/01/2026 os termos definem "AI Providers" (fornecedores de modelos de linguagem e assistentes
  de uso geral) e só os permitem onde a Meta é legalmente obrigada. No **Brasil** eles podem enviar
  mensagens de serviço desde 11/03/2026, pagando a tarifa publicada.
- A Meta declarou que a regra não atinge empresas que usam IA para atender os próprios clientes.
- Leitura para este projeto: um agente que atende **os clientes da imobiliária sobre os imóveis dela** é
  o caso permitido. O risco está na letra "a critério exclusivo da Meta" e em vender o produto como
  "assistente de IA" genérico. Ver `RISCOS.md`.

### 2.3 Manter o número atual da imobiliária ("coexistência")

Fonte: https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users

- A Meta permite que um número em uso no aplicativo WhatsApp Business passe a funcionar também pela
  Cloud API, sem sair do aplicativo. O recurso é ligado pelo fluxo de **cadastro incorporado (Embedded
  Signup) de um parceiro**: a página fala em "your partner business" e em "client".
- Documentações de provedores (não oficiais) acrescentam: só vale para número que já está no aplicativo
  Business; o aplicativo precisa ser aberto periodicamente; há limite de vazão por número —
  https://developers.telnyx.com/docs/messaging/whatsapp/coexistence e
  https://docs.360dialog.com/docs/hub/embedded-signup/whatsapp-coexistence.
- Consequência: para oferecer "IA e equipe no mesmo número", como a Plaza anuncia, o caminho oficial passa
  por a plataforma ser parceira da Meta com cadastro incorporado, **ou** por contratar um provedor que já
  seja. Se a imobiliária pode fazer isso sozinha, com aplicativo próprio na Meta: **não confirmado**.
- Portanto "entrar no ar no mesmo dia" pelo canal oficial é **hipótese não verificada**: depende de
  verificação da empresa na Meta e do cadastro de parceiro (pendência P-12).

### 2.4 Evolution API

Fontes: https://github.com/EvolutionAPI/evolution-api (redireciona para `evolution-foundation`, 10,3 mil
estrelas) e https://doc.evolution-api.com/.

- Código aberto. Hoje oferece **dois conectores**: o baseado em Baileys (WhatsApp Web, não oficial) e o
  da **WhatsApp Cloud API oficial**.
- O risco contratual e de banimento está no conector Baileys, não no software. Fontes de comunidade
  (não oficiais) associam banimento a comportamento de spam:
  https://horadecodar.com.br/evolution-api-vs-api-oficial-whatsapp/.
- Já usada no ecossistema (v2.3.7 em Docker desde 15/11/2026).
- Como ela também fala com a Cloud API oficial, pode servir de porta única para os dois modos; a decisão
  fica para a T2.06/T2.07, com os dois adaptadores atrás do mesmo contrato.

## 3. Integrações da seção 15 — existe API pública documentada?

Estados possíveis nesta fase: **Documentada**, **Não pesquisada** ou **Bloqueada por dependência
externa** (só quando uma fonte diz que o acesso exige contrato ou parceria). Onde procurei e não achei,
escrevo **não confirmado**. Nada foi implementado nem testado.

| Sistema | O que encontrei (12/12/2026) | Estado |
|---|---|---|
| Jetimob | Documentação pública com especificação OpenAPI: XML de integração com portal, envio e leitura de leads; chaves fornecidas pela Jetimob por imobiliária — https://docs.jetimob.com/ | Documentada |
| Vista (hoje Loft/CRM) | API REST em JSON, URL e chave por cliente pedidas por chamado, sandbox público — https://www.vistasoft.com.br/api/ | Documentada |
| Imobzi | Portal "Imobzi REST API" existe em https://developer.imobzi.com/, mas o conteúdo só carrega com JavaScript: **endpoints não confirmados** | Documentada (parcial) |
| Kenlo | A Kenlo tem página "Integração oficial com a Kenlo", que oferece integração "homologada e oficial" a parceiros mediante cadastro — https://plataforma.kenlo.com.br/integre-conosco. **Documentação técnica pública não localizada**; um diretório de terceiros diz que não há API (https://www.getapp.com/real-estate-property-software/a/kenlo), o que conflita com a página da Kenlo | Bloqueada por dependência externa (a própria fonte condiciona o acesso a parceria) |
| Tecimob | Site e preços públicos — https://tecimob.com.br/. Busca dirigida em 12/12/2026 não achou documentação de API: **não confirmado (portal não localizado)** | Não pesquisada a fundo / não confirmado |
| Superlógica | Página https://superlogica.com/developers/ existe (título "API Assinaturas"); **cobertura de locação/imobiliária não confirmada** | Documentada (parcial) |
| Sami Sistemas | Site com ERP de locação e "Sam.ia" — https://www.samisistemas.com.br/. Busca dirigida em 12/12/2026 só achou páginas comparativas de terceiros: **não confirmado (portal não localizado)** | Não pesquisada a fundo / não confirmado |
| RD Station | Portal de desenvolvedores com índice para agentes — https://developers.rdstation.com/ | Documentada |
| HubSpot | Documentação de API e limites — https://developers.hubspot.com/docs/api/usage-details | Documentada |
| OLX / ZAP Imóveis / Viva Real | Portal de integração do Grupo OLX com Feeds, Webhooks, Leads por API e "Aluguel Digital [beta]" — https://developers.grupozap.com/. Formato do feed e regras de credenciamento: **não confirmados** (subpáginas não abriram) | Documentada (parcial); operar exige credenciamento como integrador |
| Imovelweb | Documentação oficial não localizada. Fonte de terceiros (plugin de WordPress) descreve carga por **feed XML no formato "OpenNavent"**, configurado no painel do Imovelweb em "Integração de anúncios → XML" — https://wordpress.org/plugins/?p=295902. Entrega de leads: **não confirmada** | Não confirmado (portal oficial não localizado, 12/12/2026) |
| Google Calendar | API pública; página de cotas lida — https://developers.google.com/workspace/calendar/api/guides/quota. Exigência de verificação do app OAuth: **não confirmada** | Documentada |
| WhatsApp Business Platform | Documentação e preços públicos (seção 2). Exige conta Meta Business verificada, número e forma de pagamento | Documentada; operar depende de contratação |
| Evolution API | Documentação pública (seção 2.4) | Documentada |
| Telegram | Bot API 10.5, pública e gratuita — https://core.telegram.org/bots/api | Documentada |
| Pagamentos (Asaas) | Portal de desenvolvedores — https://docs.asaas.com/; taxas em https://www.asaas.com/precos-e-taxas | Documentada; operar depende de conta |
| Análise cadastral (bureaus) | Serasa Experian tem "portal de integração" e informa que a API será o único meio de acesso aos relatórios de crédito — https://www.serasaexperian.com.br/portal-integracao/ e https://www.serasaexperian.com.br/migracao-string/; contratação por contato comercial, **preço não publicado**. O Asaas documenta consulta Serasa pela própria API, mediante liberação do gerente de conta — https://docs.asaas.com/reference/carry-out-consultation. BigDataCorp: documentação em docs.bigdatacorp.com.br citada em busca, **conteúdo e preço não confirmados** | Documentada (parcial); operar depende de contrato |

Observação prática: Jetimob documenta o **XML que o CRM gera para os portais**. Quase todo CRM
imobiliário gera um arquivo assim. Ler esse XML (com autorização da imobiliária, que é a dona dos dados)
dá o estoque de imóveis sem depender da API de cada CRM. É a aposta do MVP para a carga de imóveis; o
formato exato precisa ser confirmado com o piloto.

## 4. Raspagem de portais (seções 11 e 12 da missão)

- Existem raspadores comerciais de ZAP/Viva Real à venda (ex.: https://apify.com/haketa/zapimoveis-scraper),
  o que mostra a prática, não a permissão.
- **Os termos de uso dos portais sobre coleta automatizada não foram localizados nesta rodada: não
  confirmado.** Até confirmar, tratar como proibido.
- O Grupo OLX vende dados de mercado pelo DataZAP (kits de mídia em https://www.datazap.com.br/), o que
  indica que o dado é ativo comercial deles.

## 5. Preços de modelos de IA (para `CUSTOS.md`)

Preço por milhão de tokens, tabela padrão, lido em 12/12/2026.

| Fornecedor | Modelo | Entrada | Leitura de cache | Saída | Fonte |
|---|---|---|---|---|---|
| Anthropic | Claude Haiku 5.5 (prompt até 100 mil tokens) | US$ 0,10 | US$ 0,01 | US$ 0,50 | https://platform.claude.com/docs/en/about-claude/pricing |
| Anthropic | Claude Sonnet 5.5 | US$ 2 | US$ 0,10 | US$ 10 | idem |
| Anthropic | Claude Opus 5.5 | US$ 4 | US$ 0,20 | US$ 20 | idem |
| Anthropic | Claude Fable 5.2 | US$ 8 | US$ 0,20 | US$ 40 | idem |
| OpenAI | gpt-6-luna | US$ 0,10 | US$ 0,01 | US$ 0,50 | https://developers.openai.com/api/docs/pricing |
| OpenAI | gpt-6.1-terra | US$ 1 | US$ 0,05 | US$ 5 | idem |
| OpenAI | gpt-6.2-sol | US$ 2 | US$ 0,10 | US$ 10 | idem |
| OpenAI | gpt-6.3-astra | US$ 8 | US$ 0,40 | US$ 40 | idem |
| Google | Gemini 4 Hydrogen (primeira faixa listada) | US$ 1,50 | US$ 0,075 | US$ 7,50 | https://ai.google.dev/gemini-api/docs/pricing |
| Google | Gemini 4 Neon | US$ 3 | US$ 0,15 | US$ 15 | idem |

- Lote (batch) custa metade na Anthropic e na OpenAI (mesmas páginas).
- OpenRouter: cobra o preço de lista do provedor e taxa de 5,5% na compra de créditos (plano Standard) —
  https://openrouter.ai/pricing.
- A própria Meta vende o "Meta Business Agent" a US$ 2 por milhão de tokens, estimando 4 a 5 centavos de
  dólar por mensagem (página de preços do WhatsApp). É um concorrente embutido no canal.
- Modelos menores do Google e outras faixas: **não confirmados** (a página só rendeu parte da tabela).

## 6. Outros preços lidos

- Asaas (https://www.asaas.com/precos-e-taxas): cartão de crédito à vista a partir de R$ 0,49 + 2,99%
  (faixas de 1,99% a 4,29% conforme parcelas e promoção); valores de R$ 0,79 e R$ 1,59 aparecem para
  Pix/boleto, mas **a qual produto e período cada um se aplica não ficou confirmado**.
- Cloudflare R2: armazenamento padrão passando de US$ 0,015 para US$ 0,0185 por GB-mês, sem cobrança de
  saída — https://developers.cloudflare.com/r2/pricing/.
- Hetzner Cloud: planos a partir de € 5,49/mês; dedicados a partir de € 36,99/mês —
  https://www.hetzner.com/cloud/. **Especificação de cada plano não confirmada.**
- Câmbio: PTAX de venda de 04/12/2026 = R$ 5,6934, segundo https://brapi.dev/mercado/indicadores/dolar-ptax
  (não conferido no site do Banco Central).

## 7. Oportunidades não atendidas (hipóteses a validar com o piloto)

1. **Imobiliária pequena e corretor independente.** Plaza e Lais vendem com demonstração, onboarding
   assistido e implantação de semanas. Um produto de entrada rápida, com preço publicado e a carga de
   imóveis pelo XML que o cliente já tem, atende quem não entra no funil deles. "No mesmo dia" é
   hipótese: pelo site é viável; pelo WhatsApp oficial depende da Meta (seção 2.3).
2. **Auditoria comercial como produto separado.** Nenhuma página lida oferece um auditor independente que
   aponta lead esquecido e resposta errada com evidência. Pode ser vendido até para quem usa outra IA.
3. **Autonomia visível e regulável pelo cliente** (AL1–AL5): o dono escolhe o que a IA faz sozinha e vê o
   histórico que justificou cada promoção.
4. **Custo transparente por conversa**, mostrado no painel, num mercado em que ninguém publica preço.
5. **Presença nas IAs** como serviço: já existe kit interno com testes.

O que **não** é oportunidade livre: pré-atendimento 24 h, agendamento, roleta, omnichannel e 2ª via de
boleto. Isso já é oferta padrão de Plaza, Lais, Domi (QuintoAndar), Jet.ia (Jetimob) e LYA (Kenlo).

## 8. Limites desta pesquisa

- Uma rodada, sem conversar com clientes nem ver demonstrações.
- Páginas que dependem de JavaScript (Kenlo, Imobzi, Superlógica, subpáginas do Grupo OLX) renderam pouco.
- Preço de todos os concorrentes diretos: não publicado.
- Termos dos portais e texto integral dos termos do WhatsApp: não lidos.
