#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente do Agente 05 — Atendimento B2B (Indústria).

NÃO importa o código do agente. Confere relatorio_atendimento.md contra
consultas_clientes.csv, pedidos_clientes.csv, produtos.csv e o gabarito:
desfecho por tipo; conteúdo factual (status e previsão do pedido;
estoque do produto; preço de tabela; prazo cadastrado). Totais;
repetibilidade; falha limpa.

Uso: python3 validacao/validar_agente_05.py [--dados PASTA]
"""

import argparse
import csv
import json
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

FALHAS = []


def ok(cond, msg):
    print(("✔ " if cond else "✘ ") + msg)
    if not cond:
        FALHAS.append(msg)


def ler_csv(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def dinheiro(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt(iso):
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def main():
    parser = argparse.ArgumentParser()
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    args = parser.parse_args()
    dados = Path(args.dados)
    rel = base / "agentes" / "saidas" / "relatorio_atendimento.md"
    if not rel.exists():
        print("relatorio_atendimento.md não existe — rode o Agente 05 antes.")
        return 1
    texto = rel.read_text(encoding="utf-8")
    gab = json.loads((dados / "gabarito.json").read_text(encoding="utf-8"))
    consultas = ler_csv(dados / "consultas_clientes.csv")
    pedidos = {l["pedido_id"]: l for l in ler_csv(dados / "pedidos_clientes.csv")}
    produtos = {l["produto_id"]: l for l in ler_csv(dados / "produtos.csv")}

    linhas = {}
    for l in texto.splitlines():
        if l.startswith("| C"):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            if c[0] != "Consulta":
                linhas[c[0]] = c
    ok(len(linhas) == len(consultas),
       f"relatório tem {len(linhas)} linhas == {len(consultas)} consultas")

    esperado_tipo = {"status_pedido": "RESPONDIDA", "estoque_produto": "RESPONDIDA",
                     "preco": "RESPONDIDA", "prazo": "RESPONDIDA",
                     "negociacao": "ENCAMINHADA", "reclamacao": "ENCAMINHADA",
                     "outro": "ENCAMINHADA"}
    status_txt = {"aguardando_producao": "aguardando produção",
                  "em_producao": "em produção", "expedido": "expedido",
                  "entregue": "entregue"}
    for con in sorted(consultas, key=lambda x: x["consulta_id"]):
        cid = con["consulta_id"]
        if cid not in linhas:
            ok(False, f"{cid}: linha presente")
            continue
        c = linhas[cid]
        ok(c[4] == esperado_tipo[con["tipo"]] == gab["consultas_desfecho"][cid],
           f"{cid} ({con['tipo']}): desfecho {c[4]} == esperado")
        resposta = c[5]
        if con["tipo"] == "status_pedido":
            p = pedidos[con["referencia"]]
            ok(status_txt[p["status"]] in resposta
               and fmt(p["previsao_entrega"]) in resposta,
               f"{cid}: status e previsão da base ({p['status']})")
        elif con["tipo"] == "estoque_produto":
            pr = produtos[con["referencia"]]
            ok(f"{pr['estoque_acabado']} un" in resposta,
               f"{cid}: estoque da base ({pr['estoque_acabado']} un)")
        elif con["tipo"] == "preco":
            pr = produtos[con["referencia"]]
            ok(dinheiro(float(pr["preco_tabela"])) in resposta,
               f"{cid}: preço de tabela da base ({dinheiro(float(pr['preco_tabela']))})")
        elif con["tipo"] == "prazo":
            pr = produtos[con["referencia"]]
            ok(f"{pr['prazo_producao_dias']} dias" in resposta,
               f"{cid}: prazo cadastrado ({pr['prazo_producao_dias']} dias)")

    n_resp = sum(1 for c in linhas.values() if c[4] == "RESPONDIDA")
    n_enc = sum(1 for c in linhas.values() if c[4] == "ENCAMINHADA")
    ok(f"Respondidas pelo agente: {n_resp}" in texto
       and f"Encaminhadas para humano: {n_enc}" in texto,
       f"cabeçalho confere ({n_resp} respondidas, {n_enc} encaminhadas)")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        agente = base / "agentes" / "agente_05_atendimento.py"
        r1, r2 = tmp / "a1.md", tmp / "a2.md"
        for destino in (r1, r2):
            res = subprocess.run([sys.executable, str(agente), "--dados", str(dados),
                                  "--saida", str(destino)],
                                 capture_output=True, text=True)
            if res.returncode != 0:
                ok(False, f"agente rodou na repetibilidade ({res.stderr.strip()})")
                break
        else:
            ok(r1.read_bytes() == r2.read_bytes(), "repetibilidade: idênticas")
        copia = tmp / "dados"
        copia.mkdir()
        for f in dados.iterdir():
            if f.name != "consultas_clientes.csv":
                (copia / f.name).write_bytes(f.read_bytes())
        res = subprocess.run([sys.executable, str(agente), "--dados", str(copia),
                              "--saida", str(tmp / "x.md")],
                             capture_output=True, text=True)
        ok(res.returncode == 2 and "consultas_clientes.csv" in res.stderr
           and not (tmp / "x.md").exists(),
           "falha limpa: sem consultas_clientes.csv -> exit 2, sem relatório")

    print()
    if FALHAS:
        print(f"VALIDAÇÃO FALHOU: {len(FALHAS)} divergência(s).")
        return 1
    print("VALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
