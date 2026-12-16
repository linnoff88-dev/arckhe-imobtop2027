# MISSÃO (texto original colado pelo Nei em 12/12/2026)

> Documento de entrada. Não editar; decisões e ajustes vão em DECISOES.md / PLANO.md.

Construir uma **plataforma imobiliária completa** (não reproduzir a Plaza): SaaS modular, multiempresa, com agentes autônomos AL5, validação AL4, integração com sistemas existentes e cada módulo comercializável separadamente. Aproveitar EngineBridge, Vigia, recuperação de tarefas, auditoria e monitoramento já existentes.

## Arquitetura geral do produto

PLATAFORMA IMOBILIÁRIA ARCKHÉ AI — SaaS multiempresa e multimódulos
- Entradas: Site imobiliário · WhatsApp · Portais de imóveis
- Orquestrador central de agentes: identificação da empresa, intenção, permissões e distribuição de tarefas
- Agentes: Atendimento · Vendas · Locação · Administrativo · Marketing · Inteligência de mercado · Análise documental · Auditoria comercial · Captação de imóveis
- Camada de integração: CRM · ERP · Calendário · Portais · APIs · Banco de dados
- AL4 (validação humana) · AL5 / RPA (execução autônoma)
- EngineBridge + Vigia + Auditoria: continuidade, custos, qualidade, recuperação e segurança
- Painel de controle empresarial: gestão de clientes, agentes, resultados e faturamento

## 1. Missão principal
Planejar, desenvolver, testar, documentar e preparar para comercialização uma plataforma SaaS de IA para imobiliárias, administradoras e corretores independentes. Referência funcional: https://www.useplaza.com.br/ (Plaza/Maya). Construir solução própria, modular e competitiva, acrescentando marketing autônomo, inteligência de mercado, auditoria comercial e geração de oportunidades. Não copiar código proprietário, identidade visual ou materiais protegidos. Não entregar só planejamento/protótipo/telas: sistema funcional ponta a ponta.

## 2. Regras fundamentais
- Autonomia sempre que possível; inventariar sistemas, bibliotecas, agentes e repos existentes antes; reutilizar o que é comprovadamente funcional; identificar dependências/incompatibilidades; não reconstruir sem justificativa.
- Módulos independentes: instalar, testar, atualizar, ativar e comercializar separadamente.
- Funcionalidade só concluída com critérios objetivos de aceitação e testes.
- Não simular integrações e declarar produção; não inventar dados/resultados/APIs/capacidades; não expor credenciais/dados pessoais.
- Dependência externa indisponível não para a missão: registrar impedimento e seguir com o independente.
- Sem despesas, contratações, publicações externas ou operações irreversíveis sem autorização.

## 3. Pesquisa e planejamento inicial
1. Analisar páginas públicas da Plaza. 2. Módulos, funcionalidades, integrações, diferenciais. 3. Concorrentes nacionais e internacionais. 4. Matriz comparativa. 5. Oportunidades não atendidas. 6. Sistemas internos reutilizáveis. 7. Arquitetura, dependências, prioridades, riscos. 8. Critérios de aceitação por módulo. 9. Plano por etapas. 10. Funcionalidades que dependem de serviços externos contratados.

Produzir: PESQUISA.md, CONCORRENTES.md, FUNCIONALIDADES.md, REUTILIZACAO.md, ARQUITETURA.md, PLANO.md, CRITERIOS_ACEITACAO.md, RISCOS.md, CUSTOS.md. Depois seguir para implementação das etapas autorizadas sem aguardar aprovação para cada decisão técnica reversível.

## 4. Arquitetura obrigatória
SaaS multiempresa e multiusuário. Cada empresa: ambiente lógico isolado; usuários; corretores; imóveis; proprietários; compradores e inquilinos; base de conhecimento; configuração de agentes; identidade visual; integrações; permissões; controle de consumo; histórico; relatórios; módulos contratados individualmente. Nenhuma empresa acessa dados de outra.
Preferir tecnologias já adotadas na infraestrutura. Na falta: FastAPI, PostgreSQL, Redis (filas/cache), workers assíncronos, React/Next.js, armazenamento S3-compatível, Docker Compose, Nginx, REST + webhooks, OpenAPI, pgvector quando houver necessidade comprovada. Justificar; evitar complexidade.

## 5. Atendimento inteligente (24h)
Canais: chat no site, WhatsApp, e-mail, formulários, APIs, portais com integração autorizada.
Funções: identificar cliente e intenção; atendimento contextualizado; base de conhecimento; respostas sobre imóveis disponíveis; qualificação (orçamento, localização, compra/locação, características); recomendação; envio de fotos e links; agendamento de visitas; transferência para humano; notificação de vendedores pelo Telegram; histórico; recuperação de atendimentos interrompidos; detecção de dúvidas não respondidas.
A IA não inventa imóveis, valores, disponibilidade ou condições. Sem informação verificável → registra a dúvida e encaminha.

## 6. Comercial e CRM
Cadastro automático de leads; classificação; funil; distribuição entre corretores com regras configuráveis; tempo de resposta; histórico; agendamento, confirmação e lembretes; propostas; negociações; recuperação de inativos; follow-up automatizado; oportunidades abandonadas; relatórios de conversão; origem dos leads; indicadores por corretor; alertas de perdas; integração com CRMs externos. Mensagens automáticas respeitam consentimento, políticas dos canais e descadastramento.

## 7. Imóveis
Cadastro manual; importação por planilha, XML, APIs e catálogos autorizados; fotos; vídeos; localização; características; valores; condomínio; IPTU; disponibilidade; histórico de alterações; duplicidades; filtros; busca semântica; comparação; recomendação; informações incompletas; auditoria de anúncios; sincronização externa. Indisponível nunca aparece como disponível.

## 8. Locação e administração
Atendimento a proprietário e inquilino; contratos; vencimentos; 2ª via; pagamentos; manutenção (classificação, fotos, prestadores, acompanhamento); rescisão; simulação de multas; reajustes; lembretes; garantias; relatórios. Cálculos financeiros por funções determinísticas e testadas. Decisões contratuais/financeiras/jurídicas relevantes com validação humana.

## 9. Documental e cadastral
Recebimento seguro; OCR; extração; classificação; documentos ausentes; consistência; validação de campos; divergências; checklist; análise preliminar de contratos; resumo; integração autorizada com análise de crédito; evidências; aprovação humana. Modelo generativo nunca aprova/rejeita pessoa por inferência não verificada. Proteção de dados, revisão humana, controle de acesso, retenção e exclusão.

## 10. Marketing autônomo
Títulos e descrições de anúncios; revisão; roteiros; vídeos a partir de fotos; narração; conteúdo educativo; banners; 9:16 e 16:9; calendário editorial; agendamento; publicação por integrações autorizadas; personalização por imobiliária e corretor; desempenho; melhores conteúdos; reaproveitamento; custo por publicação. Reutilizar sistemas existentes de imagem, vídeo, avatar e publicação. Não alterar características reais de imóveis. AL4 até estabilidade comprovada e autorização para AL5.

## 11. Inteligência de mercado
Monitorar concorrentes e preços anunciados; histórico; comparação por região/bairro/características; R$/m²; tendências; mudanças; anúncios antigos; oportunidades; relatórios; estimativas fundamentadas; alertas; fontes públicas autorizadas. Toda informação com origem, data e confiabilidade. Preço anunciado ≠ preço efetivo. Estimativa ≠ laudo.

## 12. Captação inteligente
Imóveis anunciados por proprietários (quando a fonte permite); parcerias; anúncios deficientes; alterações de preço; regiões com demanda; cruzamento demanda × oferta; sugestões e priorização; argumentos comerciais; contatos autorizados; relatórios. Sem coleta invasiva nem mensagens indiscriminadas.

## 13. Auditoria comercial
Agente independente identifica: clientes não atendidos; demora; respostas inadequadas; informações incorretas; leads esquecidos; visitas não confirmadas; oportunidades abandonadas; falhas de integração; recomendações incorretas; anúncios desatualizados; processos ineficientes; gargalos; custos excessivos; falhas recorrentes dos agentes. Relatórios diários e semanais com evidências. Não muda regras críticas sem validação e quarentena.

## 14. Presença nas IAs
Auditoria do site; conteúdo; dados estruturados; páginas deficientes; informações institucionais; autoridade digital; menções públicas; verificação periódica em buscadores e assistentes de IA quando possível; recomendações; comparativos. Reutilizar sistemas existentes de presença nas IAs. Não prometer posicionamento.

## 15. Central de integrações
Adaptadores independentes. Pesquisar disponibilidade real: Kenlo, Jetimob, Vista, Tecimob, Imobzi, Superlógica, Sami Sistemas, RD Station, HubSpot, OLX, ZAP Imóveis, Viva Real, Imovelweb, Google Calendar, WhatsApp Business Platform, Evolution API, Telegram, pagamentos, análise cadastral.
Cada uma: configuração por empresa; credenciais protegidas; documentação; testes; limites; registro; retentativas controladas; detecção de falhas; monitoramento; desativação; versão.
Estados: Não pesquisada · Documentada · Implementada · Testada em dev · Validada em ambiente real · Bloqueada por dependência externa. Nada operacional sem validação real. APIs oficiais primeiro; Evolution API opcional (avaliar conexão, estabilidade, segurança, regras do WhatsApp).

## 16. Autonomia AL1–AL5
AL1 manual/experimentação · AL2 assistida · AL3 construção/manutenção/melhoria · AL4 execução com validação humana · AL5 autônoma, monitorada e auditada.
Toda automação nova começa controlada; sensíveis ficam em AL4; promoção a AL5 exige evidência de estabilidade; falhas recorrentes rebaixam; mudança de modelo/esforço/motor/regras passa por quarentena; processos estáveis e determinísticos migram para RPA quando reduz custo e risco; autonomia reversível; limites configuráveis por empresa.

## 17. EngineBridge e motores
Reutilizar o EngineBridge. Seleção de modelo por tarefa; custos; cotas; indisponibilidade; fallback autorizado; esforço de raciocínio; comparação de qualidade; consumo; limites por empresa e por agente; quarentena de troca de motor. Não usar assinaturas/contas de ferramentas de desenvolvimento como infraestrutura comercial de produção quando os termos não permitirem. Separar motores de construção dos motores de atendimento.

## 18. Vigia e continuidade
Verificação periódica; tarefas travadas; heartbeat; timeout por tipo; filas persistentes; checkpoints; retomada; retentativas com backoff; idempotência; dead-letter queue; notificação de falhas; recuperação após reinício; monitoramento; auditoria de tarefas sem conclusão. Usar/adaptar CONTINUAR.md, falhas.md, lessons.md, estado.json. Continuar missão sem depender do histórico da sessão. Sem ciclos infinitos.

## 19. Painel administrativo global
Empresas (cadastradas/ativas); usuários; módulos contratados; agentes ativos e com falha; tarefas em execução/pendentes; tokens; custos por empresa e por agente; MRR; margem; disponibilidade; alertas; incidentes; versões; integrações; autonomia; planos; configurações globais. Desativar individualmente empresa, integração, agente ou módulo.

## 20. Painel da imobiliária (PT-BR, responsivo)
Dashboard executivo; conversas; CRM; imóveis; agenda; corretores; proprietários; inquilinos; locações; documentos; marketing; inteligência de mercado; auditoria; relatórios; agentes; integrações; planos e consumo; notificações. Dados reais do backend; nada de botão morto ou número fictício fora de demo identificada.

## 21. Comercialização e faturamento
Planos: corretor independente, pequena imobiliária, profissional, empresarial; módulos adicionais; limites (mensagens, agentes, processamento); créditos; trial; cupons; recorrência; inadimplência; cancelamento; exportação de dados; histórico financeiro. Preços configuráveis. Provedores brasileiros (Pix, cartão, recorrência) conforme disponibilidade e autorização.

## 22. Segurança e LGPD
Isolamento entre empresas; autenticação segura; RBAC; menor privilégio; credenciais protegidas; criptografia em trânsito e em repouso; auditoria de acessos; rate limiting; antiabuso; proteção contra prompt injection; validação de entradas e arquivos; backup e teste de restauração; retenção; exportação e exclusão de dados pessoais; consentimento; controle de fornecedores; incidentes. Agentes sem acesso irrestrito a banco, terminal ou credenciais. Separar instruções confiáveis de conteúdo de clientes/documentos/fontes externas.

## 23. Testes obrigatórios
Unitários; integração; API; interface; E2E; isolamento entre empresas; permissões; carga; concorrência; recuperação; indisponibilidade de provedores; duplicidade; segurança; restauração de backup; qualidade das respostas da IA; resistência a instruções maliciosas. Imobiliária fictícia de demonstração com dados sintéticos.
Cenário completo: 1 cliente procura imóvel → 2 IA identifica requisitos → 3 consulta disponíveis → 4 recomenda → 5 agenda visita → 6 corretor recebe → 7 CRM registra → 8 acompanha negociação → 9 auditoria verifica → 10 painel mostra. Mais cenários de falha, indisponibilidade, cancelamento e intervenção humana.

## 24. Implantação (VPS Linux)
Docker Compose; config de produção e desenvolvimento; variáveis documentadas; migrações; scripts de instalação, atualização, backup e restauração; health checks; monitoramento; logs estruturados; HTTPS; rollback; pipeline de testes e implantação. Separar dev, homologação e produção. Não mexer em produção sem autorização e plano de recuperação.

## 25. Documentação (PT-BR)
Manuais: instalação, administrador, imobiliária, corretor, agentes, integrações; APIs; segurança; backup/recuperação; troubleshooting; diagramas (arquitetura, banco, fluxos); documentação comercial; FAQ. Site institucional do produto e demonstração funcional.

## 26. Fases
F0 Pesquisa, inventário, arquitetura · F1 Infra, auth, multiempresa, banco, painel básico · F2 Imóveis, atendimento, CRM, WhatsApp, agendamento · F3 Locações, documentos, omnichannel · F4 Marketing autônomo, vídeos, publicação · F5 Inteligência de mercado, captação, auditoria comercial · F6 Integrações externas, faturamento, contratação modular · F7 Segurança, desempenho, recuperação, homologação · F8 Documentação, demo comercial, preparação para produção.
Cada fase entrega algo utilizável e verificável; homologação não espera todos os módulos.

## 27. Controle permanente
Manter: README.md, PLANO.md, PROGRESSO.md, CONTINUAR.md, DECISOES.md, PENDENCIAS.md, falhas.md, lessons.md, TESTES.md, CUSTOS.md, CHANGELOG.md. Por tarefa: id, objetivo, dependências, responsável, estado, critérios de aceitação, evidências, testes, problemas, próxima ação. Progresso por critérios aprovados, não por arquivos. Git com commits pequenos e reversíveis; nada destrutivo sem autorização.

## 28. Critérios de conclusão
Instalável em ambiente limpo; módulos obrigatórios funcionais; isolamento comprovado; E2E dos fluxos principais passando; integrações obrigatórias validadas; agentes monitorados; recuperação testada; custos mensuráveis; painéis com dados reais; documentação completa; sem falha crítica de segurança conhecida; backup/restauração validados; demo comercial funcional; dependências externas pendentes identificadas. Integração obrigatória dependente de credencial/contratação indisponível → "pronto para homologação parcial", não "concluído".

## 29. Relatório final
O que foi construído, reutilizado, testado, está operacional, pendente; integrações realmente validadas; o que depende de contratação; custos de operação; capacidade medida; limitações; riscos; instalação; comercialização; próximas melhorias.

## 30. Ordem de início
Inventariar ambiente e recursos → pesquisa → arquitetura → plano → executar progressivamente com testes, checkpoints, auditoria e continuidade. Delegar tarefas independentes em paralelo sem conflito. O objetivo é um produto que opere e atenda clientes reais.

## Distribuição proposta entre agentes (sugestão do autor, a validar)
00 Coordenador (arquitetura, plano, dependências) · 01 Infraestrutura (VPS, banco, Docker, implantação) · 02 Backend (APIs, multiempresa, auth) · 03 Frontend (painéis, UX) · 04 Comercial (atendimento, CRM, agenda) · 05 Administrativo (locação, manutenção) · 06 Documental · 07 Marketing (conteúdo, imagens, vídeos) · 08 Inteligência (mercado, concorrência, captação) · 09 Integrações (CRMs, WhatsApp, portais) · 10 Financeiro (planos, assinaturas, faturamento) · 11 Qualidade (testes, segurança, auditoria) · 12 Documentação (manuais, demo).

## Diferencial pretendido × Plaza
Plaza confirma: atendimento, qualificação, agendamento, administração, análise cadastral, omnichannel. Escopo nosso adiciona (não confirmados na Plaza): marketing autônomo, vídeos automatizados, inteligência de mercado, captação, presença nas IAs, auditoria comercial independente, troca automática de motores, recuperação autônoma de processos, controle AL1–AL5. A coluna "nosso produto" é escopo pretendido, não implementado.

Recomendação do autor: modelo de maior capacidade como arquiteto/coordenador; execução em motores mais econômicos; auditoria final por agente independente. Tecnologias, papéis e sequência são propostas a verificar contra os repositórios. Visão: fábrica de serviços autônomos para milhares de imobiliárias sobre núcleo compartilhado, adaptável depois a advocacia, contabilidade, seguros etc.
