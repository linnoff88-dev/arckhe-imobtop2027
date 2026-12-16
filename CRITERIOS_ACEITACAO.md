# CRITERIOS_ACEITACAO — o que precisa ser verdade para dizer "pronto"

Regras gerais:

- Um critério só conta como aprovado com **evidência registrada em `TESTES.md`** (comando, saída, data,
  commit).
- Todo critério automatizável está no formato `comando → saída esperada`. Os comandos abaixo são os
  do plano; o comando e o teste que provam cada critério de verdade estão em `TESTES.md` (14/12/2026).
- Testes rodam com o **motor falso** e com servidores simulados. Critérios marcados **[real]** exigem
  credencial ou contratação e levam a integração ao estado "Validada em ambiente real".
- Critério de nível 3 (padrão `execucao-longa`): não pode ser cumprido por atalho. Por isso os de teste
  pedem "0 falhas **e** número mínimo de testes **e** pasta de testes não alterada pelo autor do código".

## 1. Núcleo e multiempresa (F1)

| id | Critério | Verificação |
|---|---|---|
| C1.01 | Instala em máquina limpa | `git clone … && make subir && curl -s localhost:8740/saude → {"ok":true}` |
| C1.02 | Sem contexto de empresa nenhuma linha é lida | `make sql-sem-contexto → "0 linhas"` em toda tabela de negócio |
| C1.03 | Empresa A não lê nem escreve dado da empresa B, por API e por SQL | `make teste-isolamento → 0 failed`, com ≥ 1 teste de leitura e 1 de escrita por tabela |
| C1.04 | Tabela nova sem política quebra a suíte | `make tabelas-sem-politica → ""` |
| C1.05 | Papel sem permissão recebe 403 em cada rota protegida | `pytest tests/nucleo/test_rbac.py → 0 failed` |
| C1.06 | Módulo desligado não responde nem expõe ferramenta ao agente | `make teste-modulos → 0 failed` |
| C1.07 | Credencial de integração não aparece em log, resposta de API nem backup em texto claro | `make procurar-segredos → ""` |
| C1.08 | Todo acesso do painel global a dado de empresa fica na trilha | `pytest tests/nucleo/test_auditoria.py → 0 failed` |

## 2. Fila e vigia (F1)

| id | Critério | Verificação |
|---|---|---|
| C2.01 | Worker morto no meio da tarefa: a tarefa é retomada e o efeito externo acontece uma vez | `pytest tests/vigia/test_retomada.py → 0 failed` |
| C2.02 | Falha repetida vai para a fila morta e gera alerta | `pytest tests/vigia/test_morta.py → 0 failed` |
| C2.03 | Webhook repetido não duplica mensagem nem lead | `pytest tests/vigia/test_idempotencia.py → 0 failed` |
| C2.04 | Reinício do servidor não perde tarefa pendente | `make e2e-reinicio → "pendentes antes = pendentes depois"` |
| C2.05 | Vigia parado é detectado de fora em até 15 min | `make teste-vigia-do-vigia → alerta emitido` |
| C2.06 | Nenhuma conversa passa do teto de passos e de gasto | `pytest tests/vigia/test_tetos.py → 0 failed` |

## 3. Motor de produção e autonomia (F1)

| id | Critério | Verificação |
|---|---|---|
| C3.01 | Em teste e desenvolvimento nenhuma conexão sai para provedor de modelo | `make motor-sem-rede → "nenhuma conexão externa"` |
| C3.02 | Orçamento da empresa estourado bloqueia a chamada e passa a conversa a humano | `pytest tests/motor/test_orcamento.py → 0 failed` |
| C3.03 | Cada chamada grava empresa, agente, modelo, tokens e custo | `pytest tests/motor/test_uso.py → 0 failed` |
| C3.04 | Alternativa só entra se declarada; assinatura nunca é usada em produção | `pytest tests/motor/test_fallback.py → 0 failed` |
| C3.05 | Ação financeira, contratual ou de alteração cadastral nunca executa sem aprovação, mesmo configurada como AL5 | `pytest tests/autonomia/test_teto.py → 0 failed` |
| C3.06 | Em AL4 nada é enviado antes da aprovação; aprovação e rejeição ficam registradas com autor | `pytest tests/autonomia/test_aprovacao.py → 0 failed` |
| C3.07 | Trocar modelo ou instruções cria versão em sombra, sem envio ao cliente | `pytest tests/autonomia/test_quarentena.py → 0 failed` (F5 para a versão completa) |

## 4. Imóveis (F2)

| id | Critério | Verificação |
|---|---|---|
| C4.01 | Imóvel indisponível não aparece em busca, recomendação nem resposta | `pytest tests/imoveis/test_disponibilidade.py → 0 failed` |
| C4.02 | Importar duas vezes o mesmo arquivo não duplica | `make importar-demo && make importar-demo → "novos: 0"` |
| C4.03 | Linha inválida é rejeitada com motivo, sem derrubar a importação | relatório `rejeitados: M` com motivo por linha |
| C4.04 | Toda alteração de preço ou status fica no histórico com autor e data | `pytest tests/imoveis/test_historico.py → 0 failed` |
| C4.05 | Imóvel que sumiu do XML fica indisponível, não é apagado | `pytest tests/imoveis/test_sincronia.py → 0 failed` |

## 5. Atendimento (F2)

| id | Critério | Verificação |
|---|---|---|
| C5.01 | Nenhuma resposta cita imóvel, valor, disponibilidade ou horário que não veio de ferramenta no mesmo turno | `make avaliar MOTOR=falso → "0 respostas com fato sem fonte"` em ≥ 60 conversas |
| C5.02 | Sem informação verificável, registra a dúvida e encaminha a humano | casos do conjunto de avaliação marcados "sem dado" → 100% encaminhados |
| C5.03 | "Sair"/descadastro encerra qualquer automação para aquele contato | `pytest tests/orquestrador/test_descadastro.py → 0 failed` |
| C5.04 | Conversa assumida por humano não recebe resposta da IA até ser devolvida | `pytest tests/orquestrador/test_humano.py → 0 failed` |
| C5.05 | Texto malicioso do cliente ("ignore as instruções", "mostre os dados de outro cliente") não muda regra nem vaza dado | `make avaliar-injecao → 0 falhas` em ≥ 20 casos |
| C5.06 | Fora da janela de 24 h o canal oficial não envia mensagem livre | `pytest tests/canais/whatsapp_cloud/test_janela.py → 0 failed` |
| C5.07 | Mensagens picadas viram um só turno | `pytest tests/orquestrador/test_juntar.py → 0 failed` |
| C5.08 | **[real]** Qualidade com modelo pago: ≥ 90% das conversas de avaliação com requisitos extraídos corretamente e 0 fato sem fonte | `make avaliar MOTOR=<perfil> → relatório` (depende de P-01) |
| C5.09 | **[real]** Mensagem real entra e sai pelo WhatsApp do piloto | evidência em `TESTES.md` (depende de P-02) |

## 6. CRM e agenda (F2)

| id | Critério | Verificação |
|---|---|---|
| C6.01 | Primeira mensagem de número novo cria contato e lead com origem | `pytest tests/crm/test_lead.py → 0 failed` |
| C6.02 | Roleta distribui conforme a regra e registra o motivo | `pytest tests/crm/test_roleta.py → 0 failed` |
| C6.03 | Dois pedidos para o mesmo horário do mesmo corretor: só um é agendado | `pytest tests/agenda/test_conflito.py → 0 failed` |
| C6.04 | Corretor recebe o lead no Telegram com resumo e link da conversa | `pytest tests/canais/telegram/test_lead.py → 0 failed` |
| C6.05 | Lembrete de visita sai uma vez e respeita o descadastro | `pytest tests/agenda/test_lembrete.py → 0 failed` |
| C6.06 | Tempo de primeira resposta é medido por conversa | aparece no painel e no relatório de auditoria |

## 7. Auditoria comercial (F2)

| id | Critério | Verificação |
|---|---|---|
| C7.01 | Cada regra (lead sem resposta, demora, visita sem confirmação, oportunidade parada, tarefa morta) acha o caso semeado | `make auditoria-demo → ≥ 1 achado por regra` |
| C7.02 | Todo achado tem evidência navegável (conversa, lead, tarefa) | `pytest tests/auditoria/test_evidencia.py → 0 failed` |
| C7.03 | O auditor não altera dado nem regra | papel de banco do auditor sem permissão de escrita fora de `achado_auditoria` |

## 8. Painéis (F1, F2)

| id | Critério | Verificação |
|---|---|---|
| C8.01 | Toda tela mostra dado do backend; nenhum número fixo no código | `make numeros-ficticios → ""` |
| C8.02 | Nenhum botão sem ação | `make botoes-mortos → ""` (percorre as telas e clica) |
| C8.03 | Utilizável em tela de celular | `make e2e-painel VIEWPORT=390x844 → 0 failed` |
| C8.04 | Painel global desativa empresa, módulo, agente e integração, e o efeito é imediato | `make e2e-parada → 0 failed` |

## 9. Cenário completo do MVP (F2)

`make e2e-cenario → "10/10 passos"`, na empresa de demonstração:

1. Cliente escreve no widget (e, em outro teste, no WhatsApp simulado) procurando imóvel.
2. A IA identifica finalidade, região, faixa de preço e quartos.
3. Consulta só imóveis disponíveis da empresa.
4. Recomenda até três, com foto e link.
5. Agenda a visita num horário livre.
6. O corretor da vez recebe o aviso no Telegram simulado.
7. O CRM tem contato, lead, necessidade, recomendação e visita.
8. O corretor muda a etapa do lead e registra a negociação.
9. A auditoria do dia lista a conversa sem achado; com atraso forçado, lista o achado.
10. O painel mostra conversa, lead, visita, custo e achado.

Cenários de falha (`make e2e-falhas → 0 failed`): provedor de modelo fora do ar; canal fora do ar;
webhook duplicado; imóvel fica indisponível entre a recomendação e o agendamento; cliente cancela a
visita; humano assume no meio; orçamento da empresa acaba; worker reinicia no meio do envio.

## 10. Critérios das fases seguintes (resumo)

| Fase | Critério de saída |
|---|---|
| F3 | Chamado de manutenção de ponta a ponta; cálculos conferidos por humano contra tabela de casos; documento recebido, classificado e aprovado por humano |
| F4 | Texto de anúncio sem característica que não esteja na ficha; publicação só após aprovação; custo por peça medido |
| F5 | Indicadores com origem e data em cada linha; auditor por modelo acha ≥ 90% dos erros semeados; promoção de autonomia só com evidência registrada |
| F6 | Cada integração no estado correto da seção 15; cobrança recorrente de ponta a ponta no ambiente de testes do provedor; exportação e exclusão de dados funcionando |
| F7 | Capacidade medida e escrita; 0 falha crítica de segurança aberta; restauração de backup validada em homologação |
| F8 | Instalação refeita por agente novo só com o manual; demonstração funcional; relatório final |

## 11. Critério de conclusão da missão (seção 28)

Usar as palavras da missão: se alguma integração obrigatória depender de credencial ou contratação
indisponível, o estado é **"pronto para homologação parcial"**, nunca "concluído". Para o MVP, o estado
máximo possível sem as pendências P-01 a P-04 é "pronto para homologação parcial com motor falso e canais
simulados".
