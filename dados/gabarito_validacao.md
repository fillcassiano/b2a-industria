# Gabarito de validação — Ferraz Componentes Metálicos (dados sintéticos)

Empresa-modelo FICTÍCIA. Referência 2026-12-17.

## Plantados no estoque de materiais

- Rupturas (estoque 0): `MP-ACO1`, `MP-TINTA`, `CP-DOBR`
- Abaixo do mínimo: `MP-TUBO`, `MP-PARF`, `MP-ELET`
- Parados (sem saída após o dia 25 do histórico, abaixo do mínimo): `MP-LIXA`, `MP-COLA`
- Sem mínimo cadastrado: `CP-RODI`, `MP-GAS`
- Trânsito cobre o mínimo: `MP-TINTA`; não cobre: `MP-PARF`
- Fornecedores atrasados crônicos: F02 TintasPro (3,9 dias, 44%) e
  F05 Ferragens Sul (4,2 dias, 51%)

## Necessidade do Agente 02 (ordens na janela de 30 dias, via BOM)

Demanda das ordens OP-01 a OP-04 (OP-05 está fora da janela):
chapa 1.000 kg · dobradiça 100 un · fechadura 50 un · tinta 63 kg ·
rodízio 200 un · parafuso 3.200 un · embalagem 700 un · tubo 600 m.

- COM necessidade: `MP-ACO1`, `CP-DOBR`, `MP-TINTA`, `CP-RODI`, `MP-PARF`, `MP-EMBA`, `MP-TUBO`
- Via alerta (sem ordem, fórmula de consumo): `MP-ELET`
- SEM necessidade: `CP-FECH` (estoque 150 cobre demanda 50 + mínimo)
- `CP-RODI` entra mesmo sem mínimo cadastrado: tem demanda de ordem
  (regra documentada do Agente 02 da Indústria).

## Atendimento B2B (Agente 05)

- `C01`: RESPONDIDA
- `C02`: RESPONDIDA
- `C03`: RESPONDIDA
- `C04`: RESPONDIDA
- `C05`: ENCAMINHADA
- `C06`: ENCAMINHADA
- `C07`: RESPONDIDA
- `C08`: ENCAMINHADA
