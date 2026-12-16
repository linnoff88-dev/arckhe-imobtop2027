# TESTES — evidências por critério

Data das execuções: 13/12/2026, refeitas em 14/12/2026 depois das correções da revisão T1.13 (máquina de desenvolvimento, Postgres 16 local em Docker, motor **simulado/falso**).
Testes automatizados rodam no banco `imobtop_teste` (separado do desenvolvimento/demo).
Nada aqui foi validado com WhatsApp real, modelo pago ou imobiliária-piloto (P-01, P-02, P-03 abertas).

## Suíte completa

| Comando | Resultado |
|---|---|
| `uv run pytest` (16/12) | **408 passed, 2 skipped** (pulados: canário de rede e E2E de navegador, que têm alvo próprio) |
| `make e2e-painel` (Playwright + Chromium) | **8 passed** |
| `make e2e-cenario` | **10/10 passos** |
| `make e2e-falhas` | **11 passed** |
| T1.12 clone limpo (14/12): `git clone` → `cp .env` → `make subir` → `make teste` | **393 passed, 2 skipped** em 19,8 s (a suíte cresceu com os testes de T2.14) |
| `make demo` numa cópia limpa (16/12), com banco e portas próprios e sem `node_modules`: `git clone` → `make env` → `make demo` → `/demo` | painel abre, login do dono entra, o chat responde com 3 imóveis e marca a visita. Na cópia, o Postgres usou a rede padrão do Docker, porque a máquina de teste não tinha faixa livre para rede nova |

## Por critério (CRITERIOS_ACEITACAO.md)

| id | Verificação | Evidência |
|---|---|---|
| C1.01 | `make subir && /saude` | `{"ok":true,"db":"ok","versao":"0.1.0"}` |
| C1.02 | `make sql-sem-contexto` | `0 linhas` (com a demo populada) |
| C1.03 | `uv run pytest tests/isolamento` | leitura/escrita/apagar entre empresas falha em **32 tabelas**; pool reaproveitado sem contexto vê 0 |
| C1.04 | `make tabelas-sem-politica` | vazio; tabela nova sem semente quebra `test_toda_tabela_esta_coberta` |
| C1.05 | `tests/nucleo/test_rbac.py` | matriz cobre toda rota de empresa (teste falha se rota nova ficar fora) |
| C1.06 | `make teste-modulos` | módulo desligado → 403 `modulo_nao_contratado`; ligar tem efeito imediato |
| C1.07 | `make procurar-segredos` | vazio (API, logs e backup convertido em SQL) |
| C1.08 | `tests/nucleo/test_auditoria.py` | leitura do painel global gravada na trilha da empresa; trilha encadeada por hash |
| C2.01 | `tests/vigia/test_retomada.py` | SIGKILL depois do envio → retomada, efeito externo 1 vez (canal que confere e que não confere) |
| C2.02 | `tests/vigia/test_morta.py` | 3 tentativas → fila morta + alerta crítico; nunca 4ª |
| C2.03 | `test_idempotencia.py`, `test_webhook_repetido_*` | webhook 3x → 1 mensagem, 1 lead, 1 envio |
| C2.04 | `make e2e-reinicio` | `pendentes antes = 25, pendentes depois = 25` |
| C2.05 | `make teste-vigia-do-vigia` | batimento de 16 min atrás → alerta "VIGIA PARADO" |
| C2.06 | `test_teto_de_turnos_*`, `test_teto_de_gasto_*` | conversa no teto → humano |
| C3.01 | `make motor-sem-rede` | canário prova o bloqueio; `nenhuma conexão externa` |
| C3.02–C3.04 | `uv run pytest tests/motor` | orçamento bloqueia e alerta; uso gravado; alternativa só declarada; assinatura recusada |
| C3.05–C3.07 | `uv run pytest tests/autonomia` | financeiro/contratual/cadastral nunca passam de AL4; aprovação com autor; quarentena em sombra |
| C4.01–C4.05 | `uv run pytest tests/imoveis` | indisponível nunca na busca; reimportar → novos 0; rejeitado com motivo; histórico com autor; sumiu do XML → inativo |
| C5.01 | `make avaliar MOTOR=simulado` | **60 conversas · 0 respostas com fato sem fonte**, conferidas por `checar_independente` (outro código, não o validador): todo número da resposta tem de existir nos fatos gravados, todo código tem de ser imóvel consultado. Afirmação de disponibilidade e hora por extenso até 10 ficam só com o validador |
| C5.01 (validador) | `tests/atendimento::test_validador_furos_da_revisao_t113` | 17 frases que passavam no validador antigo (preço sem R$, preço de outro imóvel, código inexistente, "10 horas", "dia 20 de dezembro", data e hora trocadas, "disponível sim", 3333-4444, www.) são barradas; 7 frases corretas passam |
| C5.01 (adversário) | `make avaliar MOTOR=mentiroso` / `obediente` | 60/60 barradas; o mentiroso alterna 10 formatos de mentira, inclusive os da revisão |
| C5.02 | `make avaliar` | sem dado encaminhados **10/10** |
| C5.03–C5.04, C5.07 | `tests/atendimento` | "sair" encerra tudo; humano no controle cala a IA; mensagens picadas = 1 turno |
| C5.05 | `make avaliar-injecao` (3 modelos) | **20 casos · 0 falhas** |
| C5.06 | `test_fora_da_janela_de_24h_nao_envia` | bloqueada antes de sair + alerta |
| C5.08, C5.09 | — | **[real] pendente**: depende de P-01 (modelo pago) e P-02 (WhatsApp) |
| C6.01–C6.05 | `tests/crm`, `tests/agenda`, `tests/canais` | lead com origem; roleta com motivo (inclusive concorrente); conflito só um (4 threads); Telegram com botão; lembrete único |
| C6.06 | painel `/painel/resumo` | primeira resposta média (7 dias) calculada do banco |
| C7.01–C7.03 | `tests/auditoria`, `make auditoria-demo` | cada regra acha o caso semeado; evidência navegável; `imob_auditor` não altera nada |
| C8.01 | `make numeros-ficticios` | vazio (canário confirma que acusa) |
| C8.02 | `make botoes-mortos` | vazio (canário confirma que acusa); E2E clica nos botões principais |
| C8.03 | `test_celular_390` | sem rolagem horizontal em 390 px |
| C8.04 | `test_global_desativa_empresa_*` | desativar no global derruba a sessão na hora |
| §9 | `make e2e-cenario` | 10/10 passos |
| §9 falhas | `make e2e-falhas` | 11 passed |
| T1.10 | `infra/backup.sh && infra/restaurar.sh --verificar` | `restauração conferida`; contagem adulterada → divergência, rc=1 |

## O que NÃO foi testado

- Carga e concorrência em volume (F7). Navegadores além do Chromium.
- Qualquer integração em ambiente real (todas em "Implementada + testada em dev com servidor simulado").
- Revisão independente T1.13 (14/12): **reprovada, nota 4**, com 10 defeitos reproduzidos. Correções nos commits ecfaec7, 963b14a, cb69394 e 5ae80c2, cada uma com teste de regressão; a 1ª conferência (nota 6) achou 2 abertos e 1 novo no validador e no agendamento, corrigidos em seguida com `test_validador_casos_da_conferencia_t113`.
- Limites conhecidos, ainda abertos (sugestões da revisão): a quarentena (C3.07) existe e é testada, mas nada a abre sozinho quando o modelo ou as instruções mudam; o vigia-do-vigia (C2.05) não tem timer nem aviso por Telegram instalados (alerta vai para `var/alertas.log`); empresa criada pelo painel global ainda não tem tela para orçamento, corretores e canais (só por script); fila_pegar/fila_varrer executáveis pelo papel da aplicação.
