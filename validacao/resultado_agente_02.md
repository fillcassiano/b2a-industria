# Resultado da validação — Agente 02 (Planejamento de Produção) — Indústria

Data: 18/12/2026 · Validador: `validacao/validar_agente_02.py` (independente)

## Resultado real da rodada

- Sugestões de compra: **8**
  - Pela demanda das ordens da janela via BOM: MP-ACO1 (1.030 kg), CP-DOBR (118 un), MP-TINTA (58 kg), MP-TUBO (606 m), MP-PARF (6.950 un), MP-EMBA (405 un), CP-RODI (140 un)
  - Pelo alerta sem ordem (fórmula de consumo): MP-ELET (30 kg)
- Sem necessidade: **CP-FECH** (estoque 150 cobre demanda 50 + mínimo) ✔
- OP-05 (março/2027) fora da janela, corretamente ignorada
- CP-RODI entrou mesmo sem mínimo cadastrado (demanda de ordem), sinalizado no relatório

## Conferências do validador

- ✔ Demanda recalculada do BOM (ordem × quantidade_por_unidade), item a item
- ✔ Quantidades, fornecedor, prazo e data limite conferidos; conjuntos == gabarito
- ✔ Repetibilidade · ✔ Falha limpa sem ordens.csv (exit 2)

**Veredito: Agente 02 da Indústria aprovado, sem divergências.**
