# RISCOS

Avaliação da Fase 0 (12/12/2026). Probabilidade e impacto em Alta/Média/Baixa. Fontes em `PESQUISA.md`.
**Aviso:** os pontos jurídicos abaixo são leitura técnica, não parecer; precisam de revisão por advogado
antes de atender cliente real (pendência P-08).

## 1. Riscos de produto e de execução

| id | Risco | Prob. | Impacto | Resposta |
|---|---|---|---|---|
| R-01 | **Escopo.** A missão pede 12 módulos, 17 integrações e faturamento de uma vez; o projeto pode consumir meses de agentes sem chegar a um cliente | Alta | Alto | MVP = F1 + F2; homologação parcial no fim da F2; cortes em `PLANO.md` seção 6; regra de parada em 3 ciclos sem critério novo |
| R-06 | **Mercado já ocupado.** Plaza, Lais (1.500+ imobiliárias declaradas), Domi do QuintoAndar, e os próprios CRMs (Jetimob, Kenlo, Imobzi, Sami) já vendem pré-atendimento com IA | Alta | Alto | Mirar imobiliária pequena e corretor; diferenciar por auditoria, autonomia regulável, preço público e entrada no mesmo dia; validar com piloto antes de abrir F3 |
| R-07 | **Integrações.** A Plaza anuncia 60+; Kenlo só integra por parceria e Tecimob, Sami e Imovelweb não têm documentação oficial localizada | Alta | Médio | Carga de imóveis por XML/planilha; integração só sob demanda de cliente pagante |
| R-08 | **Um operador só.** Atendimento 24 h a clientes de clientes, com uma pessoa respondendo por incidentes | Alta | Alto | Vigia com alerta, botões de parada, queda automática para humano, poucas peças na arquitetura; não prometer disponibilidade em contrato no início |
| R-09 | **Custo por conversa.** Desde 01/10/2026 a Meta cobra por mensagem de serviço; a tarifa muda até uma vez por trimestre (nova tabela em 01/01/2027) | Alta | Médio | Medir por empresa; plano com franquia; preferir a conta da Meta no nome do cliente (P-06) |
| R-10 | **Qualidade do modelo barato.** Não se sabe se um modelo pequeno atende bem; a diferença de custo até o modelo médio é de ~20 vezes | Média | Alto | Conjunto de avaliação antes de escolher; validador que bloqueia fato sem fonte; trocar de modelo só por quarentena |
| R-11 | **A IA inventa imóvel, preço ou condição** | Média | Alto | Ferramentas tipadas, validador obrigatório, registro de dúvida, AL4 para o que é sensível; termo de uso com limite de responsabilidade |
| R-12 | **Vazamento entre empresas** | Baixa | Muito alto | RLS forçado, três papéis de banco, suíte de isolamento que quebra com tabela sem política, revisão independente |
| R-13 | **Instrução maliciosa** em mensagem, documento ou página | Média | Alto | Conteúdo externo sempre como dado; agente sem SQL, terminal ou credencial; ações passam pela autonomia; casos de teste |
| R-14 | **Dependência de fornecedor** (Meta, provedor de modelo) muda preço, regra ou sai do ar | Média | Alto | Contrato de canal e de motor com mais de um adaptador; alternativa declarada; fila que segura a mensagem |
| R-15 | **Reaproveitar o que não funciona.** Um projeto interno parecia completo no README, mas não tinha testes e referenciava modelos ausentes do próprio esquema | Média | Médio | Reuso só do que teve teste rodado (inventário interno); o resto entra como lista de campos |
| R-16 | **Agentes de código em paralelo** geram conflito e retrabalho | Média | Médio | Sete papéis, dono por pasta, contrato primeiro, integração pelo coordenador |
| R-17 | **Marketing em vídeo** depende de identidade e assinaturas do Nei | Alta | Baixo (fora do MVP) | Fora do MVP; prova de conceito sem avatar na F4 |
| R-18 | **Dado do piloto.** O XML do CRM do cliente pode não existir, vir incompleto ou sem status de disponibilidade | Média | Alto | Confirmar com o piloto antes da T2.16; planilha e cadastro manual como alternativa |

## 2. Riscos jurídicos e de termos de uso

| id | Risco | Prob. | Impacto | Resposta |
|---|---|---|---|---|
| R-02 | **Evolution API com conector Baileys não é canal oficial do WhatsApp.** Usar em produção contraria os termos do WhatsApp e pode levar ao banimento do número da imobiliária | Média | Alto | Canal oficial como padrão de produção; Evolution só em desenvolvimento ou em piloto com aceite escrito do risco, chip dedicado, só responder quem chamou, sem disparo; nunca vender como "integração oficial" |
| R-03 | **Termos do WhatsApp para IA.** Desde 15/01/2026 "AI Providers" de uso geral são restritos; a avaliação é "a critério exclusivo da Meta". Texto integral da cláusula não foi lido | Baixa | Alto | Posicionar e operar como atendimento da imobiliária aos clientes dela, não como assistente genérico; ler a cláusula inteira e registrar antes de T2.16; acompanhar inquérito concorrencial citado pela imprensa |
| R-04 | **Mensagem ativa sem consentimento** (follow-up, recuperação de inativos, contato com proprietários) | Média | Alto | Só para quem aceitou; dentro da janela ou com modelo aprovado; descadastro com prioridade; limite de volume por empresa; recuperação em massa adiada para F5 |
| R-05 | **LGPD.** (a) papéis: imobiliária controladora, plataforma operadora, exige contrato de tratamento; (b) decisão automatizada sobre pessoa (crédito, aprovação de ficha) dá direito a revisão e é o ponto mais sensível; (c) documentos pessoais, renda e antecedentes são dados de alto risco; (d) retenção, exportação e exclusão; (e) dados enviados a provedor de modelo fora do país são transferência internacional | Alta | Alto | Score por IA cortado; documentos só com conferência humana; exportação e exclusão por comando; retenção configurável; registro de fornecedores; revisão jurídica antes de cliente real (P-08) |
| R-19 | **Raspagem de portais** para preços e captação. Termos dos portais não confirmados; envolve dado pessoal de anunciantes; o dado é vendido pelos próprios portais | Alta | Alto | Cortado do plano até existir fonte autorizada ou licença |
| R-20 | **Assinaturas de ferramentas de desenvolvimento como motor de produção.** A missão proíbe quando os termos não permitem | — | Alto | Separação no desenho: assinatura só na construção; produção só com API contratada; teste automatizado garante que o adaptador de assinatura não existe no módulo de produção |
| R-21 | **Cálculos de locação e leitura da Lei do Inquilinato.** Erro de multa ou de responsabilidade gera prejuízo e disputa | Média | Alto | Funções determinísticas com tabela de casos conferida por humano; sempre AL4; classificação de responsabilidade fora do escopo até revisão jurídica |
| R-22 | **Publicidade imobiliária.** Anúncio e conteúdo gerados podem ter exigências do conselho da profissão (identificação do corretor/imobiliária) e não podem alterar característica real do imóvel | Média | Médio | Validador contra a ficha; aprovação humana (AL4); **regras do conselho não pesquisadas nesta rodada** |
| R-23 | **Propriedade intelectual.** Copiar texto, tela ou marca da Plaza ou de outro concorrente | Baixa | Alto | A pesquisa registrou funções, não conteúdo; identidade própria (kit `arckhe-design`); nome de terceiros só em comparação factual |
| R-24 | **Licenças.** Bibliotecas e a Evolution têm licenças próprias | Baixa | Médio | Não copiar código de terceiros; conferir licença de cada dependência na F1 |

## 3. O que depende de contratação ou credencial (resumo)

WhatsApp Business Platform (conta Meta verificada, número, pagamento) · API de modelo paga · VPS e
domínio · portais (credenciamento como integrador) · bureau de crédito (contrato) · provedor de pagamento
(conta) · redes sociais (aprovação de app e autorização de cada imobiliária) · APIs dos CRMs (chave por
cliente; Kenlo, Tecimob e Sami sem documentação pública localizada).

## 4. Revisão

Este arquivo é relido ao fim de cada fase. Risco que se materializa vira linha em `falhas.md` com a
menor correção.
