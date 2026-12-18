#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validador do Agente 01 — Ruptura (Varejo). NÃO importa o código do agente.

Confere, de forma independente:
 1) o conjunto de alertas por nível no relatório é igual ao recalculado
    aqui a partir dos CSVs (regras 1–5 reimplementadas);
 2) as rupturas (estoque 0 alertadas) são exatamente as do gabarito;
 3) "revisar mínimo" == gabarito.parados_revisar; "sem mínimo" ==
    gabarito.sem_minimo;
 4) repetibilidade: duas rodadas do agente geram saída idêntica;
 5) falha limpa: sem transito.csv, o agente sai com código 2 e não gera
    relatório.

Uso: python3 validacao/validar_agente_01.py [--dados PASTA]
Sai com 0 se tudo confere; 1 listando as divergências.
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ERROS = []
NIVEIS = ["CRÍTICA", "ALTA", "MÉDIA", "BAIXA"]


def ok(cond, msg):
    print(("✔ " if cond else "✘ ") + msg)
    if not cond:
        ERROS.append(msg)
    return cond


def ler_csv(caminho, colunas):
    with caminho.open(newline="", encoding="utf-8-sig") as f:
        leitor = csv.DictReader(f)
        for c in colunas:
            if c not in leitor.fieldnames:
                print(f"ERRO: coluna {c} ausente em {caminho.name}", file=sys.stderr)
                sys.exit(1)
        return list(leitor)


def skus_da_secao(texto, titulo):
    if f"## {titulo}" not in texto:
        return set()
    bloco = texto.split(f"## {titulo}", 1)[1].split("\n## ", 1)[0]
    skus = set()
    for linha in bloco.splitlines():
        if linha.startswith("|") and not linha.startswith("|---") and "Código" not in linha:
            c = [x.strip() for x in linha.strip("|").split("|")]
            if c and c[0]:
                skus.add(c[0])
    return skus


def main():
    base = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Validador do Agente 01 — Ruptura")
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--relatorio", default=str(base / "agentes" / "saidas" / "relatorio_reposicao_mp.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    gab = json.loads((dados / "gabarito.json").read_text(encoding="utf-8"))

    estoque_l = ler_csv(dados / "estoque.csv",
                        ["codigo", "estoque_atual", "estoque_minimo", "criticidade"])
    vendas_l = ler_csv(dados / "consumo.csv", ["data", "codigo", "quantidade"])
    transito_l = ler_csv(dados / "transito.csv", ["codigo", "quantidade"])
    itens = {}
    for l in estoque_l:
        bruto = (l["estoque_minimo"] or "").strip()
        itens[l["codigo"]] = {"estoque": int(l["estoque_atual"]),
                           "minimo": None if bruto == "" else int(bruto),
                           "criticidade": l["criticidade"].strip().lower()}
    datas = [date.fromisoformat(l["data"]) for l in vendas_l]
    referencia = max(datas)
    corte = referencia - timedelta(days=29)
    v30, ultima = {}, {}
    for l, d in zip(vendas_l, datas):
        if l["codigo"] not in itens:
            continue
        if d >= corte:
            v30[l["codigo"]] = v30.get(l["codigo"], 0) + int(l["quantidade"])
        if l["codigo"] not in ultima or d > ultima[l["codigo"]]:
            ultima[l["codigo"]] = d
    transito = {}
    for l in transito_l:
        if l["codigo"] in itens:
            transito[l["codigo"]] = transito.get(l["codigo"], 0) + int(l["quantidade"])

    esperado = {n: set() for n in NIVEIS}
    esp_revisar, esp_sem_minimo = set(), set()
    for codigo, it in itens.items():
        if it["minimo"] is None:
            esp_sem_minimo.add(codigo)
            continue
        media = v30.get(codigo, 0) / 30
        cob = it["estoque"] / media if media > 0 else None
        dias = (referencia - ultima[codigo]).days if codigo in ultima else 10 ** 6
        zerado, abaixo = it["estoque"] == 0, it["estoque"] < it["minimo"]
        if dias >= 60 and (zerado or abaixo):
            esp_revisar.add(codigo)
            continue
        if not zerado and not abaixo:
            continue
        if zerado:
            nivel = "CRÍTICA" if it["criticidade"] in ("alta", "media") else "MÉDIA"
        elif cob is None:
            nivel = "BAIXA"
        elif cob < 3:
            nivel = "ALTA"
        elif cob <= 7:
            nivel = "MÉDIA"
        else:
            nivel = "BAIXA"
        if transito.get(codigo, 0) > 0 and it["estoque"] + transito[codigo] >= it["minimo"]:
            nivel = NIVEIS[min(NIVEIS.index(nivel) + 1, 3)]
        esperado[nivel].add(codigo)

    texto = Path(args.relatorio).read_text(encoding="utf-8")
    for n in NIVEIS:
        obtido = skus_da_secao(texto, n)
        ok(obtido == esperado[n],
           f"nível {n}: relatório {sorted(obtido)} == recálculo {sorted(esperado[n])}")
    obt_rev = skus_da_secao(texto, "Revisar mínimo — itens parados (sem urgência)")
    ok(obt_rev == esp_revisar == set(gab["parados_revisar"]),
       f"revisar mínimo == gabarito ({sorted(esp_revisar)})")
    obt_sem = skus_da_secao(texto, "Sem mínimo definido — sem alerta de ruptura")
    ok(obt_sem == esp_sem_minimo == set(gab["sem_minimo"]),
       f"sem mínimo == gabarito ({sorted(esp_sem_minimo)})")
    alertas = set().union(*esperado.values())
    rupturas = {s for s in alertas if itens[s]["estoque"] == 0}
    ok(rupturas == set(gab["rupturas"]),
       f"rupturas alertadas == gabarito ({sorted(rupturas)})")
    ok(set(gab["abaixo_do_minimo"]) <= alertas,
       "todos os itens abaixo do mínimo do gabarito foram alertados")
    ok("MP-TINTA" in esperado["ALTA"],
       "MP-TINTA presente com trânsito que cobre (CRÍTICA rebaixada para ALTA no recálculo)")

    agente = base / "agentes" / "agente_01_reposicao.py"
    with tempfile.TemporaryDirectory() as tmp:
        s1, s2 = Path(tmp) / "r1.md", Path(tmp) / "r2.md"
        subprocess.run([sys.executable, str(agente), "--dados", str(dados),
                        "--saida", str(s1)], capture_output=True)
        subprocess.run([sys.executable, str(agente), "--dados", str(dados),
                        "--saida", str(s2)], capture_output=True)
        ok(s1.read_bytes() == s2.read_bytes(),
           "repetibilidade: duas rodadas, saída byte a byte idêntica")
        quebrada = Path(tmp) / "dados"
        shutil.copytree(dados, quebrada)
        (quebrada / "transito.csv").unlink()
        saida_q = Path(tmp) / "rq.md"
        proc = subprocess.run([sys.executable, str(agente), "--dados",
                               str(quebrada), "--saida", str(saida_q)],
                              capture_output=True, text=True)
        ok(proc.returncode == 2 and not saida_q.exists()
           and "transito" in proc.stderr,
           "falha limpa: sem transito.csv -> exit 2, nomeia o arquivo, sem relatório")

    if ERROS:
        print(f"\nDIVERGÊNCIAS: {len(ERROS)}")
        return 1
    print("\nVALIDAÇÃO OK: nenhuma divergência.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
