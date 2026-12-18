# Relatório de Planejamento — Sugestões de Compra

**Ferraz Componentes Metálicos (empresa-modelo fictícia — dados sintéticos)**  
Data de referência: 17/12/2026 · Itens avaliados: 9 · Agente 02 — Planejamento de Safra e Necessidade

> 8 sugestões de compra a partir das ordens da janela de 30 dias e dos alertas do Agente 01; 7 com data limite já vencida (pedir já): CP-DOBR, MP-ACO1, MP-TINTA, MP-ELET, MP-PARF, CP-RODI, MP-EMBA.

## Sugestões de compra (para aprovação humana)

| Código | Descrição | Urgência (Ag. 01) | Estoque | Mínimo | Demanda | Em trânsito | Qtd sugerida | Fornecedor usual | Prazo | Data limite |
|---|---|---|---|---|---|---|---|---|---|---|
| CP-DOBR | Dobradiça industrial | CRÍTICA | 0 | 18 | 100 | 0 | **118 un** | Ferragens Sul (F05) | 9 dias | 17/12/2026 — PEDIR JÁ |
| MP-ACO1 | Chapa de aço 2mm | CRÍTICA | 0 | 30 | 1000 | 0 | **1030 kg** | Aços Brasil Metais (F01) | 7 dias | 17/12/2026 — PEDIR JÁ |
| MP-TINTA | Tinta em pó cinza | ALTA | 0 | 10 | 63 | 15 | **58 kg** | TintasPro Industrial (F02) | 6 dias | 17/12/2026 — PEDIR JÁ |
| MP-TUBO | Tubo de aço 20x20 | ALTA | 4 | 10 | 600 | 0 | **606 m** | Aços Brasil Metais (F01) | 7 dias | 29/12/2026 |
| MP-ELET | Eletrodo de solda | MÉDIA | 3 | 9 | 24 | 0 | **30 kg** | SoldaTech Insumos (F04) | 5 dias | 17/12/2026 — PEDIR JÁ |
| MP-PARF | Parafuso M6 | BAIXA | 1200 | 5000 | 3200 | 50 | **6950 un** | Parafusos & Cia (F03) | 4 dias | 17/12/2026 — PEDIR JÁ |
| CP-RODI | Rodízio giratório | PLANEJADO | 60 | — (sem mínimo) | 200 | 0 | **140 un** | Ferragens Sul (F05) | 9 dias | 17/12/2026 — PEDIR JÁ |
| MP-EMBA | Caixa de embalagem | PLANEJADO | 300 | 5 | 700 | 0 | **405 un** | Embalagens Prime (F06) | 3 dias | 17/12/2026 — PEDIR JÁ |

## Atenção — fornecedor com atraso médio alto

O atraso médio é fato da base, mostrado para o humano decidir; não entra no cálculo da data limite.

| Fornecedor | Atraso médio | Itens |
|---|---|---|
| TintasPro Industrial (F02) | 3.9 dias | MP-TINTA |
| Ferragens Sul (F05) | 4.2 dias | CP-DOBR, CP-RODI |

## Sem necessidade de compra nesta rodada

Itens com ordem na janela em que estoque + trânsito já cobrem a demanda + o mínimo: nada a comprar agora.

| Código | Descrição | Motivo |
|---|---|---|
| CP-FECH | Fechadura industrial | estoque + trânsito cobrem a demanda da janela |

---
Relatório gerado pelo Agente 02. Demanda = soma das quantidades das ordens que começam em até 30 dias (ordens.csv + bom.csv) ou, para alertas sem ordem na janela, previsão de consumo (média diária de 30 dias × 30). Quantidade sugerida = demanda + estoque mínimo − estoque − trânsito. O agente sugere; quem aprova e compra é humano. Nenhuma decisão agronômica é tomada aqui.
