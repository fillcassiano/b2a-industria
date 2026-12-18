# Resultado da validação — Agente 04 (Pedidos de Compra) — Indústria

Data: 18/12/2026 · Validador: `validacao/validar_agente_04.py` (independente)

## Cenário de aprovação (simulação rotulada)

`dados/aprovacao_cotacao.csv`: 7 itens aprovados, **MP-ELET recusado**
(compra adiada) e **CP-DOBR reduzido** de 118 para 100 pelo humano.

## Resultado real da rodada

- Pedidos gerados: **5** (um por fornecedor com item aprovado)
- Total geral: **R$ 36.178,30** = R$ 37.307,50 da cotação − R$ 960,00 (MP-ELET recusado) − R$ 169,20 (redução do CP-DOBR)
- Destaque "≠ cotada" somente no CP-DOBR ✔

## Conferências do validador

- ✔ Pedidos == aprovados; preço/prazo/chegada idênticos aos da cotação; custo de linha == qtd aprovada × preço
- ✔ Fronteira declarada (rascunho) · ✔ Falha limpa sem o arquivo de aprovação (exit 2)

**Veredito: Agente 04 da Indústria aprovado, sem divergências.**
