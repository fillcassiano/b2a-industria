#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador independente do Agente 02 — Planejamento de Produção (Indústria).

NÃO importa o código do agente. Recalcula a demanda das ordens da janela
via BOM (ordens.csv + bom.csv), a fórmula de consumo para os alertas sem
ordem, e confere relatorio_planejamento_producao.md contra o gabarito:
  1. Sugestões == necessidade (ordens) ∪ via alerta; sem necessidade ==
     gabarito. CP-RODI entra sem mínimo cadastrado (demanda de ordem).
  2. Quantidades: teto(demanda + mínimo − estoque − trânsito), mínimo
     ausente = 0.
  3. Fornecedor/prazo conferem; data limite (com ordem) = início da
     ordem mais cedo − prazo.
  4. Repetibilidade; falha limpa sem ordens.csv.

Uso: python3 validacao/validar_agente_02.py [--dados PASTA]
"""

import argparse
import csv
import json
import math
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

FALHAS = []


def ok(cond, msg):
    print(("✔ " if cond else "✘ ") + msg)
    if not cond:
        FALHAS.append(msg)


def ler_csv(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def secao(texto, titulo):
    if titulo not in texto:
        return ""
    return texto.split(titulo, 1)[1].split("\n## ", 1)[0]


def linhas_tabela(sec):
    out = []
    for l in sec.splitlines():
        if l.startswith("|") and "---" not in l and "Código" not in l:
            out.append([c.strip() for c in l.strip().strip("|").split("|")])
    return out


def main():
    parser = argparse.ArgumentParser()
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    args = parser.parse_args()
    dados = Path(args.dados)
    rel = base / "agentes" / "saidas" / "relatorio_planejamento_producao.md"
    if not rel.exists():
        print("relatorio_planejamento_producao.md não existe — rode o Agente 02 antes.")
        return 1
    texto = rel.read_text(encoding="utf-8")
    gab = json.loads((dados / "gabarito.json").read_text(encoding="utf-8"))

    estoque = {l["codigo"]: l for l in ler_csv(dados / "estoque.csv")}
    consumo = ler_csv(dados / "consumo.csv")
    transito_l = ler_csv(dados / "transito.csv")
    materiais = {l["codigo"]: l for l in ler_csv(dados / "materiais.csv")}
    forn = {l["fornecedor_id"]: l for l in ler_csv(dados / "fornecedores.csv")}
    ordens = ler_csv(dados / "ordens.csv")
    bom_l = ler_csv(dados / "bom.csv")
    referencia = max(date.fromisoformat(l["data"]) for l in consumo)
    corte = referencia - timedelta(days=29)
    consumo_30d = {}
    for l in consumo:
        if date.fromisoformat(l["data"]) >= corte:
            consumo_30d[l["codigo"]] = consumo_30d.get(l["codigo"], 0) + int(l["quantidade"])
    transito = {}
    for l in transito_l:
        transito[l["codigo"]] = transito.get(l["codigo"], 0) + int(l["quantidade"])
    bom = {}
    for l in bom_l:
        bom.setdefault(l["produto_id"], []).append(
            (l["material_codigo"], float(l["quantidade_por_unidade"])))
    demanda, inicio_cedo = {}, {}
    for l in ordens:
        ini = date.fromisoformat(l["data_inicio"])
        if referencia <= ini <= referencia + timedelta(days=30):
            for codigo, qpu in bom[l["produto_id"]]:
                demanda[codigo] = demanda.get(codigo, 0.0) + int(l["quantidade"]) * qpu
                if codigo not in inicio_cedo or ini < inicio_cedo[codigo]:
                    inicio_cedo[codigo] = ini

    tab = {c[0]: c for c in linhas_tabela(secao(texto, "## Sugestões de compra"))}
    esperado = set(gab["necessidade_agente02"]) | set(gab["sugestoes_via_alerta"])
    ok(set(tab) == esperado,
       f"sugestões == necessidade ∪ via alerta ({len(tab)} itens)")

    for codigo in sorted(esperado & set(tab)):
        c = tab[codigo]
        est = int(estoque[codigo]["estoque_atual"])
        bruto = estoque[codigo]["estoque_minimo"]
        minimo = int(bruto) if bruto != "" else 0
        tr = transito.get(codigo, 0)
        if codigo in demanda:
            dem = demanda[codigo]
        else:
            dem = consumo_30d.get(codigo, 0) / 30 * 30
        qtd_esp = math.ceil(dem + minimo - est - tr)
        qtd_rel = int(c[7].replace("*", "").split()[0])
        minimo_ok = (c[4] == "— (sem mínimo)") if bruto == "" else (int(c[4]) == minimo)
        ok(qtd_rel == qtd_esp and int(c[3]) == est and minimo_ok
           and int(c[6]) == tr,
           f"{codigo}: qtd {qtd_rel} == recálculo {qtd_esp}; estoque/mínimo/trânsito batem")
        fid = materiais[codigo]["fornecedor_id"]
        ok(f"({fid})" in c[8] and int(c[9].split()[0]) == int(forn[fid]["prazo_prometido_dias"]),
           f"{codigo}: fornecedor usual {fid} e prazo conferem")
        if codigo in demanda:
            limite_esp = inicio_cedo[codigo] - timedelta(days=int(forn[fid]["prazo_prometido_dias"]))
            limite_esp = max(limite_esp, referencia)
            ok(c[10].startswith(limite_esp.strftime("%d/%m/%Y")),
               f"{codigo}: data limite {c[10][:10]} == {limite_esp.strftime('%d/%m/%Y')}")

    sn = {c[0] for c in linhas_tabela(secao(texto, "## Sem necessidade de compra"))}
    ok(sn == set(gab["sem_necessidade_agente02"]),
       f"sem necessidade == gabarito ({sorted(sn)})")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        agente = base / "agentes" / "agente_02_planejamento_producao.py"
        r1, r2 = tmp / "p1.md", tmp / "p2.md"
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
            if f.name != "ordens.csv":
                (copia / f.name).write_bytes(f.read_bytes())
        res = subprocess.run([sys.executable, str(agente), "--dados", str(copia),
                              "--saida", str(tmp / "x.md")],
                             capture_output=True, text=True)
        ok(res.returncode == 2 and "ordens.csv" in res.stderr
           and not (tmp / "x.md").exists(),
           "falha limpa: sem ordens.csv -> exit 2, sem relatório")

    print()
    if FALHAS:
        print(f"VALIDAÇÃO FALHOU: {len(FALHAS)} divergência(s).")
        return 1
    print("VALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
