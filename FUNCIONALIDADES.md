# FUNCIONALIDADES — escopo por módulo, prioridade e dependência

Estado de tudo abaixo: **não implementado** (Fase 0). A coluna "Quando" diz em que fase entra;
"Cortar/adiar" traz a recomendação e o motivo. Dependência externa = precisa de contratação,
credencial ou parceria que só o Nei pode autorizar.

Legenda de quando: **MVP** = F1 + F2 · F3 a F8 = fases da missão · **Fora** = recomendo cortar da missão
por enquanto.

## Núcleo (seções 4, 16, 17, 18, 19, 22)

| Funcionalidade | Quando | Dependência externa | Observação |
|---|---|---|---|
| Empresas, usuários, papéis (RBAC), login | MVP | — | |
| Isolamento por RLS + suíte de isolamento | MVP | — | Critério de saída da F1 |
| Módulos ligáveis por empresa | MVP | — | Manifesto por módulo |
| Fila persistente, saída com idempotência, fila morta, vigia | MVP | — | Peça nova |
| Autonomia AL1–AL5 com aprovação humana | MVP (base: AL2, AL4, AL5) | — | Promoção por evidência e quarentena completas na F5 |
| Motor de produção com orçamento e custo por chamada | MVP | **API de modelo paga (P-01)** | Roda com motor falso até a decisão |
| Trilha de auditoria de acessos | MVP | — | |
| Painel global: empresas, módulos, consumo, botões de parada | MVP (enxuto) | — | MRR, margem e incidentes na F6 |
| Segundo fator, limite de taxa completo, antiabuso | F7 | — | |
| Backup com teste de restauração | F1 (script) / F7 (validado em homologação) | — | |

## 5. Atendimento inteligente

| Funcionalidade | Quando | Dependência externa | Observação |
|---|---|---|---|
| WhatsApp (receber e responder) | MVP | **Conta Meta + número (P-02)** ou chip de teste na Evolution | |
| Chat no site (widget) | MVP | — | |
| Identificar cliente e intenção; qualificar | MVP | P-01 | |
| Responder sobre imóveis disponíveis, com fotos e links | MVP | — | Só a partir do banco |
| Recomendar imóveis | MVP | — | Filtro + ordenação simples |
| Agendar visita | MVP | — | Agenda interna |
| Transferir para humano e devolver | MVP | — | Painel + Telegram |
| Avisar corretor no Telegram | MVP | Bot do Telegram por imobiliária | |
| Histórico e retomada de atendimento interrompido | MVP | — | |
| Registrar dúvida sem resposta | MVP | — | Alimenta a base de conhecimento |
| Base de conhecimento da imobiliária (perguntas frequentes, garantias aceitas) | MVP (texto simples) | — | Busca vetorial só com necessidade medida |
| Áudio do cliente (transcrição) | F3 | Serviço de transcrição em produção (P-11) | No MVP, pede texto |
| E-mail e formulários | F3 | — | |
| Leads de portais | F6 | **Credenciamento no Grupo OLX** | |

## 6. Comercial e CRM

| Funcionalidade | Quando | Observação |
|---|---|---|
| Cadastro automático de lead, origem, histórico | MVP | |
| Funil com etapas e classificação (frio/morno/quente) | MVP | |
| Distribuição entre corretores (roleta com regras simples) | MVP | Regras por região/valor na F3 |
| Tempo de primeira resposta e de resposta do corretor | MVP | Base da auditoria |
| Visitas: agendar, confirmar, lembrar | MVP | Lembrete dentro da janela de 24 h; fora dela depende de modelo aprovado pela Meta |
| Follow-up de lead parado | MVP (dentro da janela) / F3 (com modelos aprovados) | Fora da janela custa como marketing |
| Propostas e negociações (registro) | F3 | |
| Recuperação de inativos em volume | F5 | Risco de bloqueio e custo por mensagem; exige consentimento |
| Relatórios de conversão e por corretor | MVP (básico) / F5 | |
| Integração com CRM externo | F6, sob demanda de cliente | Ver seção 15 |

## 7. Imóveis

| Funcionalidade | Quando | Observação |
|---|---|---|
| Cadastro manual com fotos | MVP | |
| Importação por planilha | MVP | |
| Importação por XML (o que o CRM do cliente já gera para portais) | MVP | Formato a confirmar com o piloto |
| Disponibilidade e histórico de alterações | MVP | Indisponível nunca é recomendado: regra com teste |
| Duplicidade e informação incompleta | MVP (alerta) | |
| Filtros e busca por texto | MVP | |
| Busca semântica | F5, se medição pedir | |
| Vídeos, comparação lado a lado | F3 | |
| Auditoria de anúncios | F5 | |
| Sincronização de volta para sistemas externos | F6 | Depende de API de cada CRM |

## 8. Locação e administração

| Funcionalidade | Quando | Recomendação |
|---|---|---|
| Atendimento a inquilino e proprietário (dúvidas, encaminhamento) | F3 | |
| Chamado de manutenção com fotos e acompanhamento | F3 | |
| Simulação de multa e reajuste por função determinística | F3 | Sempre com validação humana (AL4) |
| 2ª via de boleto | F6 | Só lendo do ERP ou do Asaas do cliente |
| Contratos, pagamentos, repasses, garantias | **Fora** | Isso é ERP de locação (Superlógica, Sami, Imobzi). Reconstruir ERP não cabe; a plataforma lê do ERP quando houver integração |
| Classificação de responsabilidade pela Lei do Inquilinato | **Fora** até revisão jurídica | A Plaza anuncia; aqui só como sugestão para humano decidir |

## 9. Documental e cadastral

| Funcionalidade | Quando | Recomendação |
|---|---|---|
| Recebimento seguro de documentos e checklist do que falta | F3 | |
| OCR e extração de campos com conferência humana | F3 | Biblioteca de OCR a escolher; sem modelo local novo sem aprovação |
| Resumo e análise preliminar de contrato | F3 | Sempre marcado como preliminar |
| Integração com bureau de crédito | **Fora do plano até haver contrato** | Serasa vende acesso por API mediante contrato; preço não publicado. Sem contrato não há o que validar |
| Score e recomendação aprovar/recusar por IA | **Fora** | A missão já proíbe aprovar/rejeitar por inferência; decisão automatizada sobre pessoa tem risco de LGPD (ver `RISCOS.md`, R-05) |

## 10. Marketing autônomo

| Funcionalidade | Quando | Recomendação |
|---|---|---|
| Título e descrição de anúncio a partir da ficha do imóvel, com revisão | F4 (pode antecipar: é barato) | Não altera característica real: validador compara com a ficha |
| Calendário editorial e banners | F4 | |
| Vídeo a partir das fotos (9:16 e 16:9), sem avatar | F4, como prova de conceito | Candidato: `pixflow`; medir custo em servidor sem GPU |
| Narração | F4 | Voz por API paga: decisão futura |
| Publicação em redes | F4/F6 | **Cada imobiliária precisa autorizar as próprias contas**; depende de aprovação de app nas plataformas |
| Vídeo com avatar | **Fora** | Sistemas atuais são presos ao avatar do Nei e ao estúdio HeyGen por assinatura |
| Desempenho e custo por publicação | F4 | |

## 11 e 12. Inteligência de mercado e captação

| Funcionalidade | Quando | Recomendação |
|---|---|---|
| Indicadores do próprio estoque e da própria demanda (R$/m², tempo anunciado, demanda × oferta por bairro) | F5 | Dado próprio, sem risco |
| Conversa com proprietários da carteira para atualizar anúncio e captar outro imóvel | F5 | Plaza e Lais já fazem; exige consentimento |
| Monitorar preços de concorrentes em portais | **Fora** até haver fonte autorizada | Termos dos portais não confirmados; dado é vendido pelo DataZAP |
| Prospectar imóveis anunciados por proprietários em portais | **Fora** | Coleta de contato de terceiros sem base legal clara |
| Estimativa de preço | F5, restrita ao dado próprio e rotulada como estimativa | |

## 13. Auditoria comercial

| Funcionalidade | Quando | Observação |
|---|---|---|
| Lead sem resposta, demora, visita sem confirmação, oportunidade parada, falha de integração | MVP (regras em SQL) | Diferencial barato |
| Relatório diário e semanal com evidência (link da conversa) | MVP (diário) / F5 (semanal) | |
| Resposta inadequada ou informação incorreta (leitura por modelo) | F5 | Agente independente, com motor e instruções diferentes do atendente |
| Custos excessivos e falhas recorrentes dos agentes | F5 | |

## 14. Presença nas IAs

| Funcionalidade | Quando | Observação |
|---|---|---|
| Diagnóstico e medição periódica | Serviço avulso desde já | Kit `presenca-na-ia` (41 testes) |
| Auditoria do site e dados estruturados | F5 | |
| Módulo dentro do painel | F5 | Sem promessa de posição |

## 15. Central de integrações — estado em 12/12/2026

| Integração | Estado | Quando |
|---|---|---|
| WhatsApp Business Platform | Documentada | MVP (validação real depende de P-02) |
| Evolution API | Documentada | MVP (dev) |
| Telegram | Documentada | MVP |
| Jetimob | Documentada | F6, sob demanda |
| Vista (Loft/CRM) | Documentada | F6, sob demanda |
| Imobzi | Documentada (parcial) | F6, sob demanda |
| Superlógica | Documentada (parcial) | F6, sob demanda |
| RD Station | Documentada | F6 |
| HubSpot | Documentada | F6 |
| Google Calendar | Documentada | F6 |
| OLX / ZAP / Viva Real | Documentada (parcial) | F6; bloqueada até credenciamento |
| Asaas (pagamentos) | Documentada | F6 |
| Kenlo | Bloqueada por dependência externa (página oficial condiciona a parceria) | sob demanda, após P-12 |
| Tecimob | Não confirmado (documentação não localizada) | — |
| Sami Sistemas | Não confirmado (documentação não localizada) | — |
| Imovelweb | Não confirmado (feed XML "OpenNavent" citado só por terceiros) | F6, se o piloto anunciar lá |
| Análise cadastral (bureaus) | Documentada (parcial); depende de contrato | fora do plano até haver contrato |

Regra da missão mantida: nenhuma integração é dita operacional antes de "Validada em ambiente real".

## 20. Painel da imobiliária

| Tela | Quando |
|---|---|
| Conversas (assumir, devolver, aprovar resposta) | MVP |
| Leads e funil | MVP |
| Imóveis e importações | MVP |
| Agenda e corretores | MVP |
| Auditoria (achados do dia) | MVP |
| Agentes e autonomia; consumo e custo | MVP |
| Integrações (WhatsApp, Telegram) | MVP |
| Dashboard executivo e relatórios | MVP (básico) / F5 |
| Proprietários, inquilinos, locações, documentos | F3 |
| Marketing | F4 |
| Inteligência de mercado | F5 |
| Planos e faturamento | F6 |

Regra: tela só existe com dado real do backend; nada de botão sem função.

## 21. Comercialização e faturamento

| Funcionalidade | Quando | Observação |
|---|---|---|
| Planos, limites e medição de consumo | MVP (medição) / F6 (cobrança) | |
| Teste grátis, cupom, recorrência, inadimplência, cancelamento | F6 | Asaas; padrão `saas-pay` |
| Exportação de dados do cliente | F6 | Também é exigência de LGPD |
| Primeiros clientes | cobrança manual por link | Evita construir faturamento antes de ter o que faturar |
