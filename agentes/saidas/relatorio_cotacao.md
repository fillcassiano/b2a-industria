# Relatório de Cotação — Mapa por Custo Total

**Ferraz Componentes Metálicos (empresa-modelo fictícia — dados sintéticos)**  
Data de referência: 17/12/2026 · Sugestões do Agente 02 consideradas: 8 · Agente 03 — Cotação
Cotações concorrentes: cotacoes.csv não encontrado — comparação limitada ao custo cadastrado do fornecedor usual

> 8 itens cotados a partir das sugestões do Agente 02; custo total recomendado R$ 37.307,50. 0 com mais de uma cotação, 8 só com o fornecedor usual (sem base de comparação); 0 com recomendação diferente do fornecedor usual.

## Mapa de cotação (para aprovação humana)

| Código | Descrição | Urgência (Ag. 01) | Qtd | Fornecedor recomendado | Preço unit. | Custo total | Prazo | Chegada prevista | Fonte do preço | Cotações | Alertas |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CP-DOBR | Dobradiça industrial | CRÍTICA | 118 un | Ferragens Sul (F05) | R$ 9,40 | **R$ 1.109,20** | 9 dias | 26/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente; fornecedor com atraso médio de 4.2 dias |
| MP-ACO1 | Chapa de aço 2mm | CRÍTICA | 1030 kg | Aços Brasil Metais (F01) | R$ 18,50 | **R$ 19.055,00** | 7 dias | 24/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente |
| MP-TINTA | Tinta em pó cinza | ALTA | 58 kg | TintasPro Industrial (F02) | R$ 46,00 | **R$ 2.668,00** | 6 dias | 23/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente; fornecedor com atraso médio de 3.9 dias |
| MP-TUBO | Tubo de aço 20x20 | ALTA | 606 m | Aços Brasil Metais (F01) | R$ 12,80 | **R$ 7.756,80** | 7 dias | 24/12/2026 | custo cadastrado | 1 | sem concorrente |
| MP-ELET | Eletrodo de solda | MÉDIA | 30 kg | SoldaTech Insumos (F04) | R$ 32,00 | **R$ 960,00** | 5 dias | 22/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente |
| MP-PARF | Parafuso M6 | BAIXA | 6950 un | Parafusos & Cia (F03) | R$ 0,35 | **R$ 2.432,50** | 4 dias | 21/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente |
| CP-RODI | Rodízio giratório | PLANEJADO | 140 un | Ferragens Sul (F05) | R$ 14,50 | **R$ 2.030,00** | 9 dias | 26/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente; fornecedor com atraso médio de 4.2 dias |
| MP-EMBA | Caixa de embalagem | PLANEJADO | 405 un | Embalagens Prime (F06) | R$ 3,20 | **R$ 1.296,00** | 3 dias | 20/12/2026 | custo cadastrado | 1 | PEDIR JÁ (Ag. 02); sem concorrente |

## Resumo por fornecedor

| Fornecedor | Itens | Custo total recomendado | Pedido mínimo | Situação | Condição de pagamento |
|---|---|---|---|---|---|
| Aços Brasil Metais (F01) | MP-ACO1, MP-TUBO | R$ 26.811,80 | R$ 2.000,00 | ok | 28 dias |
| TintasPro Industrial (F02) | MP-TINTA | R$ 2.668,00 | R$ 800,00 | ok | 21 dias |
| Parafusos & Cia (F03) | MP-PARF | R$ 2.432,50 | R$ 300,00 | ok | à vista |
| SoldaTech Insumos (F04) | MP-ELET | R$ 960,00 | R$ 500,00 | ok | 28 dias |
| Ferragens Sul (F05) | CP-DOBR, CP-RODI | R$ 3.139,20 | R$ 1.000,00 | ok | 21/42 dias |
| Embalagens Prime (F06) | MP-EMBA | R$ 1.296,00 | R$ 400,00 | ok | à vista |

## Resumo por urgência

| Urgência | Itens | Custo total |
|---|---|---|
| CRÍTICA | 2 | R$ 20.164,20 |
| ALTA | 2 | R$ 10.424,80 |
| MÉDIA | 1 | R$ 960,00 |
| BAIXA | 1 | R$ 2.432,50 |
| PLANEJADO | 2 | R$ 3.326,00 |

---
Como cada linha foi calculada: custo total = quantidade sugerida pelo Agente 02 × preço unitário (mercadoria; a base não tem frete, imposto nem desconto por volume). Preço do fornecedor usual = custo cadastrado em materiais.csv; preço de outro fornecedor só existe se estiver em cotacoes.csv — o agente não estima preço. Recomendação = menor custo total (empate: menor prazo, depois menor código). Chegada prevista = data de referência + prazo. Este relatório RECOMENDA para aprovação humana: não fecha compra e não emite pedido (Agente 04) e não contata fornecedor.
