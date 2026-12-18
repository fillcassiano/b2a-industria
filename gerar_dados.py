#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador de dados sintéticos — Ferraz Componentes Metálicos (empresa FICTÍCIA).

Gera a base de uma indústria PME fictícia: materiais (matéria-prima,
componentes e insumos), estoque, consumo de 90 dias (saídas para
produção), trânsito, fornecedores, produtos acabados com ficha técnica
(BOM), ordens de produção, pedidos de clientes e consultas B2B simuladas.

Casos plantados (ver dados/gabarito_validacao.md):
- Rupturas de MP, itens abaixo do mínimo, parados e sem mínimo
- Fornecedores com atraso crônico
- Ordens de produção na janela de 30 dias gerando necessidade via BOM
- Consultas B2B com desfecho esperado

Uso: python3 gerar_dados.py [--saida PASTA]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

SEMENTE = 42
EMPRESA = "Ferraz Componentes Metálicos"
DIAS_HISTORICO = 90

# codigo, descricao, tipo, unidade, custo, criticidade, fornecedor_id,
# (prob, media) de saída diária para produção
MATERIAIS = [
    ("MP-ACO1", "Chapa de aço 2mm", "materia_prima", "kg", 18.50, "alta", "F01", (0.95, 22.0)),
    ("MP-TUBO", "Tubo de aço 20x20", "materia_prima", "m", 12.80, "alta", "F01", (0.85, 14.0)),
    ("MP-TINTA", "Tinta em pó cinza", "materia_prima", "kg", 46.00, "alta", "F02", (0.80, 2.2)),
    ("CP-DOBR", "Dobradiça industrial", "componente", "un", 9.40, "alta", "F05", (0.75, 6.0)),
    ("MP-PARF", "Parafuso M6", "componente", "un", 0.35, "media", "F03", (0.90, 120.0)),
    ("MP-ELET", "Eletrodo de solda", "insumo", "kg", 32.00, "media", "F04", (0.60, 1.8)),
    ("CP-FECH", "Fechadura industrial", "componente", "un", 21.00, "media", "F05", (0.50, 3.0)),
    ("MP-EMBA", "Caixa de embalagem", "insumo", "un", 3.20, "baixa", "F06", (0.85, 30.0)),
    ("MP-DISC", "Disco de corte", "insumo", "un", 6.50, "media", "F04", (0.55, 2.0)),
    ("CP-RODI", "Rodízio giratório", "componente", "un", 14.50, "media", "F05", (0.45, 4.0)),
    ("MP-GAS", "Gás de solda (cilindro)", "insumo", "un", 210.00, "media", "F04", (0.20, 0.4)),
    ("MP-LIXA", "Lixa grão 120", "insumo", "un", 1.80, "baixa", "F03", (0.30, 3.0)),
    ("MP-COLA", "Cola industrial 1kg", "insumo", "un", 28.00, "baixa", "F02", (0.25, 0.8)),
    ("MP-PORC", "Porca M6", "componente", "un", 0.22, "baixa", "F03", (0.85, 100.0)),
]

FORNECEDORES = [
    # id, nome, prazo_dias, condicao, pedido_minimo, atraso_medio, entregas_atrasadas_pct
    ("F01", "Aços Brasil Metais", 7, "28 dias", 2000.00, 1.2, 12),
    ("F02", "TintasPro Industrial", 6, "21 dias", 800.00, 3.9, 44),
    ("F03", "Parafusos & Cia", 4, "à vista", 300.00, 0.6, 6),
    ("F04", "SoldaTech Insumos", 5, "28 dias", 500.00, 1.8, 18),
    ("F05", "Ferragens Sul", 9, "21/42 dias", 1000.00, 4.2, 51),
    ("F06", "Embalagens Prime", 3, "à vista", 400.00, 0.4, 4),
]

PRODUTOS = [
    # produto_id, nome, preco_tabela, prazo_producao_dias, estoque_acabado
    ("PA-SUP", "Suporte de prateleira de aço", 42.00, 5, 120),
    ("PA-ARM", "Armário de aço 2 portas", 890.00, 12, 6),
    ("PA-PER", "Perfil U montado", 68.00, 7, 0),
]

BOM = [
    # produto_id, material_codigo, quantidade_por_unidade
    ("PA-SUP", "MP-ACO1", 0.8), ("PA-SUP", "MP-PARF", 4), ("PA-SUP", "MP-TINTA", 0.05),
    ("PA-SUP", "MP-EMBA", 1),
    ("PA-ARM", "MP-ACO1", 12), ("PA-ARM", "CP-DOBR", 2), ("PA-ARM", "CP-FECH", 1),
    ("PA-ARM", "MP-TINTA", 0.6), ("PA-ARM", "CP-RODI", 4),
    ("PA-PER", "MP-TUBO", 3), ("PA-PER", "MP-PARF", 6), ("PA-PER", "MP-TINTA", 0.04),
    ("PA-PER", "MP-EMBA", 1),
]

ORDENS = [
    # ordem_id, produto_id, quantidade, data_inicio, data_entrega, cliente
    ("OP-01", "PA-ARM", 40, "2026-12-22", "2027-01-09", "Construtora Alicerce"),
    ("OP-02", "PA-SUP", 500, "2026-12-19", "2026-12-29", "Ferragens Central"),
    ("OP-03", "PA-PER", 200, "2027-01-05", "2027-01-16", "Construtora Alicerce"),
    ("OP-04", "PA-ARM", 10, "2027-01-10", "2027-01-23", "Depósito União"),
    ("OP-05", "PA-SUP", 100, "2027-03-20", "2027-03-31", "Ferragens Central"),
]

PEDIDOS_CLIENTES = [
    # pedido_id, cliente, produto_id, quantidade, status, previsao_entrega
    ("PED-501", "Construtora Alicerce", "PA-ARM", 40, "em_producao", "2027-01-09"),
    ("PED-502", "Ferragens Central", "PA-SUP", 500, "em_producao", "2026-12-29"),
    ("PED-503", "Depósito União", "PA-SUP", 80, "entregue", "2026-12-10"),
    ("PED-504", "Construtora Alicerce", "PA-PER", 200, "aguardando_producao", "2027-01-16"),
]

CONSULTAS = [
    # consulta_id, canal, tipo, referencia, mensagem (simulada)
    ("C01", "whatsapp", "status_pedido", "PED-501", "Como está meu pedido dos armários?"),
    ("C02", "email", "estoque_produto", "PA-SUP", "Vocês têm suporte de prateleira em estoque?"),
    ("C03", "whatsapp", "preco", "PA-ARM", "Qual o preço do armário de aço?"),
    ("C04", "whatsapp", "prazo", "PA-PER", "Qual o prazo para produzir o perfil U?"),
    ("C05", "email", "negociacao", "", "Consigo um desconto para 1000 unidades?"),
    ("C06", "whatsapp", "reclamacao", "", "A última entrega chegou com peças riscadas."),
    ("C07", "email", "status_pedido", "PED-504", "Quando começa a produção do meu pedido?"),
    ("C08", "site", "outro", "", "Vocês patrocinam eventos?"),
]

RUPTURAS = ["MP-ACO1", "MP-TINTA", "CP-DOBR"]
ABAIXO_DO_MINIMO = ["MP-TUBO", "MP-PARF", "MP-ELET"]
PARADOS = ["MP-LIXA", "MP-COLA"]
SEM_MINIMO = ["CP-RODI", "MP-GAS"]
TRANSITO_COBRE = ["MP-TINTA"]
TRANSITO_NAO_COBRE = ["MP-PARF"]
FORNECEDORES_ATRASADOS = ["F02", "F05"]
# Necessidade do Agente 02 (demanda das ordens da janela via BOM):
# chapa 1000, dobradiça 100, fechadura 50, tinta 63, rodízio 200,
# parafuso 3200, embalagem 700, tubo 600.
NECESSIDADE = ["MP-ACO1", "CP-DOBR", "MP-TINTA", "CP-RODI", "MP-PARF",
               "MP-EMBA", "MP-TUBO"]
SUGESTOES_VIA_ALERTA = ["MP-ELET"]
SEM_NECESSIDADE = ["CP-FECH"]  # estoque cobre a demanda das ordens + mínimo
CONSULTAS_DESFECHO = {c[0]: ("ENCAMINHADA" if c[2] in ("negociacao", "reclamacao", "outro")
                             else "RESPONDIDA") for c in CONSULTAS}


def escrever_csv(caminho: Path, cabecalho: list, linhas: list):
    with caminho.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cabecalho)
        w.writerows(linhas)


def main():
    parser = argparse.ArgumentParser()
    base = Path(__file__).resolve().parent
    parser.add_argument("--saida", default=str(base / "dados"))
    args = parser.parse_args()
    dados = Path(args.saida)
    dados.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEMENTE)
    fim = date(2026, 12, 17)
    inicio = fim - timedelta(days=DIAS_HISTORICO - 1)

    por_codigo = {}
    materiais_csv, estoque_csv = [], []
    for (codigo, descricao, tipo, unidade, custo, criticidade, fid,
         _consumo) in MATERIAIS:
        if codigo in SEM_MINIMO:
            minimo = None
        elif criticidade == "alta":
            minimo = rng.randint(10, 30)
        elif criticidade == "media":
            minimo = rng.randint(6, 18)
        else:
            minimo = rng.randint(4, 12)
        por_codigo[codigo] = {"codigo": codigo, "descricao": descricao,
                              "tipo": tipo, "unidade": unidade, "custo": custo,
                              "criticidade": criticidade,
                              "fornecedor_id": fid, "estoque_minimo": minimo}
        materiais_csv.append([codigo, descricao, tipo, unidade,
                              f"{custo:.2f}",
                              "" if minimo is None else minimo, fid])

    for (codigo, _d, _t, _u, _c, _g, _f, _cons) in MATERIAIS:
        p = por_codigo[codigo]
        minimo = p["estoque_minimo"]
        if codigo in RUPTURAS:
            atual = 0
        elif codigo in ABAIXO_DO_MINIMO or codigo in PARADOS:
            atual = max(1, (minimo or 10) // 3)
        elif codigo == "CP-FECH":
            atual = 150  # cobre a demanda das ordens (50) + mínimo
        elif codigo == "CP-RODI":
            atual = 60   # demanda das ordens é 200 -> necessidade
        elif codigo == "MP-EMBA":
            atual = 300  # demanda 700, mínimo sorteado -> necessidade
        elif minimo is None:
            atual = rng.randint(20, 60)
        else:
            atual = rng.randint(minimo + 5, minimo * 3)
        p["estoque_atual"] = atual
        estoque_csv.append([codigo, p["descricao"], p["tipo"], atual,
                            "" if minimo is None else minimo,
                            p["criticidade"], p["unidade"]])
    # Garantias dos plantados:
    for codigo in ABAIXO_DO_MINIMO + PARADOS:
        p = por_codigo[codigo]
        p["estoque_minimo"] = p["estoque_atual"] + 6
    for codigo in PARADOS:
        por_codigo[codigo]["estoque_minimo"] = \
            por_codigo[codigo]["estoque_atual"] + 5
    # Parafuso: mínimo grande (5.000 un) — o trânsito de 50 não cobre.
    por_codigo["MP-PARF"]["estoque_atual"] = 1200
    por_codigo["MP-PARF"]["estoque_minimo"] = 5000
    for linha in estoque_csv:
        if linha[0] == "MP-PARF":
            linha[3] = 1200
    for linha in materiais_csv:
        p = por_codigo[linha[0]]
        linha[5] = "" if p["estoque_minimo"] is None else p["estoque_minimo"]
    for linha in estoque_csv:
        p = por_codigo[linha[0]]
        linha[4] = "" if p["estoque_minimo"] is None else p["estoque_minimo"]

    consumo_csv = []
    for (codigo, _d, _t, _u, _c, _g, _f, (prob, media)) in MATERIAIS:
        for i in range(DIAS_HISTORICO):
            dia = inicio + timedelta(days=i)
            if codigo in PARADOS and i >= 25:
                continue
            if rng.random() < prob:
                qtd = max(1, round(rng.gauss(media, media * 0.45)))
                consumo_csv.append([dia.isoformat(), codigo, qtd])
    consumo_csv.sort(key=lambda l: (l[0], l[1]))

    transito_csv = []
    ref = 0
    for codigo in TRANSITO_COBRE + TRANSITO_NAO_COBRE:
        p = por_codigo[codigo]
        if codigo in TRANSITO_COBRE:
            qtd = (p["estoque_minimo"] or 10) + 5
        else:
            qtd = 50  # parafuso: mínimo é bem maior que estoque+50
        ref += 1
        transito_csv.append([f"PC-ANT-{ref:03d}", codigo, p["fornecedor_id"],
                             qtd, (fim + timedelta(days=3)).isoformat()])

    escrever_csv(dados / "materiais.csv",
                 ["codigo", "descricao", "tipo", "unidade", "custo",
                  "estoque_minimo", "fornecedor_id"], materiais_csv)
    escrever_csv(dados / "estoque.csv",
                 ["codigo", "descricao", "tipo", "estoque_atual",
                  "estoque_minimo", "criticidade", "unidade"], estoque_csv)
    escrever_csv(dados / "consumo.csv", ["data", "codigo", "quantidade"],
                 consumo_csv)
    escrever_csv(dados / "transito.csv",
                 ["pedido_ref", "codigo", "fornecedor_id", "quantidade",
                  "data_prevista"], transito_csv)
    escrever_csv(dados / "fornecedores.csv",
                 ["fornecedor_id", "nome", "prazo_prometido_dias",
                  "condicao_pagamento", "pedido_minimo_reais",
                  "atraso_medio_dias", "entregas_atrasadas_pct"],
                 [(f[0], f[1], f[2], f[3], f"{f[4]:.2f}", f"{f[5]:.1f}", f[6])
                  for f in FORNECEDORES])
    escrever_csv(dados / "produtos.csv",
                 ["produto_id", "nome", "preco_tabela",
                  "prazo_producao_dias", "estoque_acabado"],
                 [(p[0], p[1], f"{p[2]:.2f}", p[3], p[4]) for p in PRODUTOS])
    escrever_csv(dados / "bom.csv",
                 ["produto_id", "material_codigo", "quantidade_por_unidade"],
                 [(b[0], b[1], b[2]) for b in BOM])
    escrever_csv(dados / "ordens.csv",
                 ["ordem_id", "produto_id", "quantidade", "data_inicio",
                  "data_entrega", "cliente"], ORDENS)
    escrever_csv(dados / "pedidos_clientes.csv",
                 ["pedido_id", "cliente", "produto_id", "quantidade",
                  "status", "previsao_entrega"], PEDIDOS_CLIENTES)
    escrever_csv(dados / "consultas_clientes.csv",
                 ["consulta_id", "canal", "tipo", "referencia", "mensagem"],
                 CONSULTAS)

    gabarito = {
        "empresa": EMPRESA, "data_referencia": fim.isoformat(),
        "rupturas": RUPTURAS, "abaixo_do_minimo": ABAIXO_DO_MINIMO,
        "parados_revisar": PARADOS, "sem_minimo": SEM_MINIMO,
        "transito_cobre": TRANSITO_COBRE, "transito_nao_cobre": TRANSITO_NAO_COBRE,
        "fornecedores_atrasados": FORNECEDORES_ATRASADOS,
        "necessidade_agente02": NECESSIDADE,
        "sugestoes_via_alerta": SUGESTOES_VIA_ALERTA,
        "sem_necessidade_agente02": SEM_NECESSIDADE,
        "consultas_desfecho": CONSULTAS_DESFECHO,
    }
    (dados / "gabarito.json").write_text(
        json.dumps(gabarito, ensure_ascii=False, indent=1), encoding="utf-8")

    md = f"""# Gabarito de validação — {EMPRESA} (dados sintéticos)

Empresa-modelo FICTÍCIA. Referência {fim.isoformat()}.

## Plantados no estoque de materiais

- Rupturas (estoque 0): {", ".join("`" + s + "`" for s in RUPTURAS)}
- Abaixo do mínimo: {", ".join("`" + s + "`" for s in ABAIXO_DO_MINIMO)}
- Parados (sem saída após o dia 25 do histórico, abaixo do mínimo): {", ".join("`" + s + "`" for s in PARADOS)}
- Sem mínimo cadastrado: {", ".join("`" + s + "`" for s in SEM_MINIMO)}
- Trânsito cobre o mínimo: `MP-TINTA`; não cobre: `MP-PARF`
- Fornecedores atrasados crônicos: F02 TintasPro (3,9 dias, 44%) e
  F05 Ferragens Sul (4,2 dias, 51%)

## Necessidade do Agente 02 (ordens na janela de 30 dias, via BOM)

Demanda das ordens OP-01 a OP-04 (OP-05 está fora da janela):
chapa 1.000 kg · dobradiça 100 un · fechadura 50 un · tinta 63 kg ·
rodízio 200 un · parafuso 3.200 un · embalagem 700 un · tubo 600 m.

- COM necessidade: {", ".join("`" + s + "`" for s in NECESSIDADE)}
- Via alerta (sem ordem, fórmula de consumo): `MP-ELET`
- SEM necessidade: `CP-FECH` (estoque 150 cobre demanda 50 + mínimo)
- `CP-RODI` entra mesmo sem mínimo cadastrado: tem demanda de ordem
  (regra documentada do Agente 02 da Indústria).

## Atendimento B2B (Agente 05)

{chr(10).join(f"- `{k}`: {v}" for k, v in sorted(CONSULTAS_DESFECHO.items()))}
"""
    (dados / "gabarito_validacao.md").write_text(md, encoding="utf-8")
    print(f"Dados gerados em {dados}/ — {len(MATERIAIS)} materiais, "
          f"{len(consumo_csv)} linhas de consumo, {len(ORDENS)} ordens, "
          f"{len(CONSULTAS)} consultas simuladas.")


if __name__ == "__main__":
    main()
