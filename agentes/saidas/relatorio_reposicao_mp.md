# Relatório de Reposição e Ruptura de Matéria-Prima — Ferraz Componentes Metálicos

**Ferraz Componentes Metálicos (empresa-modelo fictícia — dados sintéticos)**  
Data de referência: 17/12/2026 · Itens monitorados: 14 · Agente 01 — Reposição e Ruptura de Matéria-Prima

> Hoje 3 itens em ruptura, 2 em nível crítico exigindo ação imediata: CP-DOBR, MP-ACO1.

## Resumo por urgência

| Urgência | Itens |
|---|---|
| CRÍTICA | 2 |
| ALTA | 2 |
| MÉDIA | 1 |
| BAIXA | 1 |
| Revisar mínimo (parados) | 2 |
| Sem mínimo definido | 2 |

## CRÍTICA

| Código | Descrição | Estoque | Mínimo | Cobertura | Em trânsito |
|---|---|---|---|---|---|
| CP-DOBR | Dobradiça industrial | 0 | 18 | 0.0 dias | não |
| MP-ACO1 | Chapa de aço 2mm | 0 | 30 | 0.0 dias | não |

## ALTA

| Código | Descrição | Estoque | Mínimo | Cobertura | Em trânsito |
|---|---|---|---|---|---|
| MP-TINTA | Tinta em pó cinza | 0 | 10 | 0.0 dias | sim — cobre o mínimo |
| MP-TUBO | Tubo de aço 20x20 | 4 | 10 | 0.4 dias | não |

## MÉDIA

| Código | Descrição | Estoque | Mínimo | Cobertura | Em trânsito |
|---|---|---|---|---|---|
| MP-ELET | Eletrodo de solda | 3 | 9 | 3.8 dias | não |

## BAIXA

| Código | Descrição | Estoque | Mínimo | Cobertura | Em trânsito |
|---|---|---|---|---|---|
| MP-PARF | Parafuso M6 | 1200 | 5000 | 13.1 dias | sim |

## Revisar mínimo — itens parados (sem urgência)

Sem consumo há 60 dias ou mais: não é alerta de ruptura; o mínimo cadastrado precisa ser revisto.

| Código | Descrição | Estoque | Mínimo | Último consumo |
|---|---|---|---|---|
| MP-COLA | Cola industrial 1kg | 1 | 6 | 28/09/2026 |
| MP-LIXA | Lixa grão 120 | 4 | 9 | 13/10/2026 |

## Sem mínimo definido — sem alerta de ruptura

Itens sem estoque mínimo cadastrado: cadastrar o mínimo para entrarem no monitoramento.

| Código | Descrição | Estoque | Giro |
|---|---|---|---|
| CP-RODI | Rodízio giratório | 60 | media |
| MP-GAS | Gás de solda (cilindro) | 21 | media |

---
Relatório gerado pelo Agente 01 a partir de estoque.csv, consumo.csv e transito.csv. Cobertura = estoque ÷ média diária de consumo dos últimos 30 dias. O agente não sugere quantidade de compra (Agente 02) nem contata fornecedores.
