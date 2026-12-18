# Projeto Indústria — B2A Agentes de IA

Empresa-modelo fictícia **Ferraz Componentes Metálicos** (indústria PME
— dados sintéticos) com a cadeia principal de agentes construída e
validada, no mesmo padrão do piloto da Distribuidora Horizonte. Desenho
de referência:
`~/workspace/goals/b2a-service-sales-launch/files/projeto-empresa-agentes-industria.md`
(18 agentes desenhados; aqui a cadeia principal de 6).

## A cadeia (ordem de execução)

| # | Agente | Arquivo | O que faz |
|---|---|---|---|
| 01 | Reposição e Ruptura de MP | `agentes/agente_01_reposicao.py` | Detecta ruptura e estoque abaixo do mínimo de matéria-prima e componentes, com urgência por criticidade e cobertura |
| 02 | Planejamento de Produção e Necessidade de MP | `agentes/agente_02_planejamento_producao.py` | Cruza as ordens de produção da janela (30 dias) com a ficha técnica (BOM) e o estoque; sugere compras com data limite |
| 03 | Cotação | `agentes/agente_03_cotacao.py` | Mapa de cotação por material (fornecedor usual + cotações reais se houver), recomenda o menor custo total |
| 04 | Pedidos de Compra | `agentes/agente_04_pedidos.py` | Transforma a cotação APROVADA por humano em pedidos-rascunho por fornecedor |
| 05 | Atendimento e Orçamentos B2B | `agentes/agente_05_atendimento.py` | Responde status de pedido, estoque de produto acabado, preço de tabela e prazo cadastrado; negociação e reclamação vão para humano |
| 06 | Gerente Orquestrador | `agentes/agente_06_orquestrador.py` | Confere os 5 relatórios e entrega o resumo consolidado do dia |

## Dados (sintéticos, gerados com seed)

`python3 gerar_dados.py` recria `dados/` de forma idêntica: 14 materiais,
90 dias de consumo (saídas para produção, 743 linhas), 6 fornecedores,
3 produtos acabados com ficha técnica (BOM), 5 ordens de produção,
4 pedidos de clientes e 8 consultas B2B simuladas. Erros plantados e
gabarito em `dados/gabarito_validacao.md` e `dados/gabarito.json`. A
aprovação da cotação (`dados/aprovacao_cotacao.csv`) é cenário de
simulação rotulado.

## Validação

Um validador independente por agente em `validacao/validar_agente_0X.py`,
resultado real em `validacao/resultado_agente_0X.md`. **Status: 6/6
agentes validados sem divergências** — 6 alertas (3 rupturas),
8 sugestões, cotação de R$ 37.307,50, 5 pedidos totalizando
R$ 36.178,30, 8 atendimentos (5 respondidos, 3 encaminhados).

## Fronteiras

Nenhum agente decide por humano: sugestão não é compra, cotação não
fecha negócio, pedido é rascunho, preço fora da tabela e negociação são
do comercial, e a ficha técnica (BOM) é da engenharia — o Agente 02 a
consome, não a altera. Item com ordem de produção entra no planejamento
mesmo sem mínimo cadastrado (sinalizado no relatório). Falha de entrada
= parar, nomear o erro, exit 2, sem saída parcial.

Backlog do desenho (não construídos nesta fase): Programação e
Apontamentos, Recebimento e Conferência, Qualidade e Não Conformidades,
Manutenção Preventiva, Expedição e Logística, Contas a Pagar/Receber,
Custos e Precificação, RH/Escalas e BI (dos 18 desenhados).
