# Resultado da validação — Agente 01 (Reposição e Ruptura de MP) — Indústria

Data: 18/12/2026 · Validador: `validacao/validar_agente_01.py` (independente)

## Resultado real da rodada

- Materiais monitorados: **14**
- Alertas: **6** — rupturas **3/3** (MP-ACO1, MP-TINTA, CP-DOBR), abaixo do mínimo **3/3** (MP-TUBO, MP-PARF, MP-ELET), 0 inventados
- Regra 4 (trânsito): MP-TINTA rebaixada CRÍTICA → ALTA (trânsito cobre o mínimo) ✔; MP-PARF não coberto ✔
- Revisar mínimo: MP-LIXA, MP-COLA ✔ · Sem mínimo: CP-RODI, MP-GAS ✔
- Fornecedores atrasados crônicos da base: F02 TintasPro (3,9 dias, 44%) e F05 Ferragens Sul (4,2 dias, 51%)

## Conferências do validador

- ✔ Níveis por item == recálculo independente; conjuntos == gabarito
- ✔ Repetibilidade byte a byte · ✔ Falha limpa sem transito.csv (exit 2)

**Veredito: Agente 01 da Indústria aprovado, sem divergências.**
