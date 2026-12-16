# Antes de usar com clientes reais — o que você precisa decidir

O sistema roda inteiro no seu computador com a IA e o WhatsApp simulados, sem gastar nada. Para atender
clientes de verdade, quem for usar precisa decidir os pontos abaixo. Os códigos (P-01, P-02…) são os
mesmos citados nos outros documentos.

Os valores são estimativas de 12/12/2026, ainda sem medição com clientes. Fontes e contas em
[`CUSTOS.md`](CUSTOS.md).

## Para funcionar de verdade

### P-01 — Qual modelo de IA paga e qual teto de gasto

O atendimento precisa de uma API paga de modelo. Assinaturas do Claude Code e do Codex servem para
instalar e mexer no projeto, não para atender clientes. **A ligação com um modelo pago ainda não está
construída**: hoje só existem os motores falso e simulado.

| Opção | Custo estimado por conversa | 300 conversas por mês |
|---|---|---|
| Modelo pequeno | R$ 0,05 | R$ 15 |
| Modelo médio | R$ 0,48 a R$ 0,71 | R$ 144 a R$ 213 |
| Modelo médio-alto | R$ 0,95 | R$ 285 |
| Modelo alto | R$ 1,91 | R$ 573 |

Sugestão: comece pelo pequeno, com teto mensal, e só suba se a qualidade não passar na avaliação.

### P-02 — WhatsApp oficial ou Evolution

- **API oficial da Meta** (recomendada para produção): cerca de R$ 0,70 por conversa depois da cota grátis.
  Exige conta Meta Business verificada, número e forma de pagamento.
- **Evolution com conector Baileys**: sem custo por mensagem, mas contraria os termos do WhatsApp e o
  número pode ser banido. Use só para testar, com um chip separado.

O mais simples é um número novo só para a IA. Manter o número atual com a equipe no aplicativo exige um
parceiro da Meta (P-12).

### P-03 — Uma imobiliária para testar

Comece com uma só. Confirme se ela consegue entregar a lista de imóveis (planilha CSV ou XML VRSync) e
quem da equipe assume as conversas que a IA passar adiante.

### P-04 — Servidor

Precisa ficar ligado 24 horas. Estimativa: € 5,49 a € 36,99 por mês. A instalação em servidor limpo ainda
não foi testada.

### P-08 — Revisão jurídica

Antes do primeiro cliente real: termos de uso, política de privacidade, contrato de tratamento de dados
(LGPD) e os termos do WhatsApp sobre IA. Procure um advogado; este projeto não traz esses textos.

## Se você for oferecer para outras imobiliárias

- **P-05 — Nome, marca e domínio:** use os seus.
- **P-06 — Quem paga a Meta:** a imobiliária, na conta dela, ou você, repassando no preço.
- **P-07 — O que entra na primeira versão:** aqui são atendimento, imóveis, CRM, agenda e auditoria.
  Ficaram fora score de crédito por IA, raspagem de portais, ERP de locação e vídeo com avatar.
- **P-10 — Preço:** prefira uma franquia de conversas com excedente; o custo cresce com o uso.
- **P-11 — Áudio do cliente:** ainda não é transcrito em produção. O mais simples é pedir texto.
- **P-12 — Cadastros de parceiro:** Meta (conectar números de clientes) e Grupo OLX (receber contatos dos
  portais).
