#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 01 — Reposição e Ruptura de Matéria-Prima (Projeto Indústria, B2A).

Missão (desenho do segmento, agente nº 5 do mapa): insumo crítico não
acaba no meio da operação — monitora o estoque mínimo de defensivos,
fertilizantes, sementes, ração, combustível e peças, classifica a
urgência e dispara a necessidade de compra com antecedência.

Entradas (CSV, pasta dados/ por padrão):
  - estoque.csv   codigo, descricao, tipo, estoque_atual, estoque_minimo,
                  criticidade, unidade (estoque_minimo vazio = sem mínimo)
  - consumo.csv   data, codigo, quantidade (saídas dos últimos 90 dias;
                  cobertura = dias de consumo restantes; data de
                  referência = maior data presente em consumo.csv)
  - transito.csv  pedido_ref, codigo, fornecedor_id, quantidade,
                  data_prevista

Regras de urgência, nesta ordem:
  1) Estoque = 0 e criticidade alta ou média -> CRÍTICA
  2) Estoque = 0 e criticidade baixa         -> MÉDIA
  3) Estoque abaixo do mínimo -> nível pela cobertura (média diária de
     consumo dos últimos 30 dias): < 3 dias -> ALTA | 3 a 7 -> MÉDIA |
     > 7 -> BAIXA
  4) Trânsito que cobre o mínimo (estoque + trânsito >= mínimo): rebaixa
     UM nível e anota "em trânsito" (no nível BAIXA, mantém e só anota).
  5) Sem consumo há 60 dias ou mais (e zerado ou abaixo do mínimo): NÃO
     alerta — vai para "revisar mínimo".

O agente NÃO faz: não calcula a necessidade da safra (Agente 02), não
contata fornecedor, não altera estoque. Item sem mínimo cadastrado não
gera alerta: vai para a lista "sem mínimo definido".

Exceções (falha limpa): arquivo faltando, coluna obrigatória ausente ou
renomeada, valor inválido ou estoque negativo -> PARA, nomeia
arquivo/campo, não gera relatório parcial e sai com código 2.

Saída: agentes/saidas/relatorio_reposicao_mp.md
Uso: python3 agentes/agente_01_reposicao.py [--dados PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import sys
from datetime import date, timedelta
from pathlib import Path

NIVEIS = ["CRÍTICA", "ALTA", "MÉDIA", "BAIXA"]
COLUNAS_ESTOQUE = ["codigo", "descricao", "tipo", "estoque_atual",
                   "estoque_minimo", "criticidade", "unidade"]
COLUNAS_CONSUMO = ["data", "codigo", "quantidade"]
COLUNAS_TRANSITO = ["pedido_ref", "codigo", "fornecedor_id", "quantidade",
                    "data_prevista"]
JANELA_COBERTURA_DIAS = 30
DIAS_PARADO = 60


class FalhaDeEntrada(Exception):
    """Erro de entrada: o agente para e reporta, sem relatório parcial."""


def ler_csv(caminho: Path, colunas_obrigatorias: list, rotulo: str) -> list:
    if not caminho.exists():
        raise FalhaDeEntrada(f"arquivo de {rotulo} não encontrado: {caminho}")
    with caminho.open(newline="", encoding="utf-8-sig") as f:
        leitor = csv.DictReader(f)
        if leitor.fieldnames is None:
            raise FalhaDeEntrada(f"arquivo de {rotulo} vazio ou ilegível: {caminho}")
        faltando = [c for c in colunas_obrigatorias if c not in leitor.fieldnames]
        if faltando:
            raise FalhaDeEntrada(
                f"arquivo de {rotulo} ({caminho.name}): coluna(s) obrigatória(s) "
                f"ausente(s) ou renomeada(s): {', '.join(faltando)}")
        return list(leitor)


def inteiro(valor, arquivo, campo, codigo):
    try:
        return int(str(valor).strip())
    except (TypeError, ValueError):
        raise FalhaDeEntrada(
            f"arquivo {arquivo}: campo '{campo}' inválido para o Código {codigo}: "
            f"{valor!r} (esperado número inteiro)")


def carregar_estoque(linhas):
    itens, sem_minimo = {}, []
    for l in linhas:
        codigo = (l["codigo"] or "").strip()
        if not codigo:
            raise FalhaDeEntrada("arquivo estoque.csv: linha sem Código")
        atual = inteiro(l["estoque_atual"], "estoque.csv", "estoque_atual", codigo)
        if atual < 0:
            raise FalhaDeEntrada(
                f"arquivo estoque.csv: estoque negativo no Código {codigo} "
                f"(estoque_atual = {atual}). Divergência a conferir — "
                f"nenhum número foi corrigido pelo agente.")
        bruto_min = (l["estoque_minimo"] or "").strip()
        item = {"codigo": codigo, "descricao": l["descricao"],
                "tipo": l["tipo"],
                "criticidade": (l["criticidade"] or "").strip().lower(),
                "unidade": l["unidade"], "estoque": atual,
                "minimo": None if bruto_min == "" else
                          inteiro(bruto_min, "estoque.csv", "estoque_minimo", codigo)}
        if item["criticidade"] not in ("alta", "media", "baixa"):
            raise FalhaDeEntrada(
                f"arquivo estoque.csv: campo 'criticidade' inválido para o Código {codigo}: "
                f"{l['criticidade']!r} (esperado alto, medio ou baixo)")
        itens[codigo] = item
        if item["minimo"] is None:
            sem_minimo.append(item)
    return itens, sem_minimo


def analisar_consumo(linhas, itens):
    if not linhas:
        raise FalhaDeEntrada("arquivo consumo.csv: nenhuma linha de consumo")
    try:
        datas = [date.fromisoformat((l["data"] or "").strip()) for l in linhas]
    except ValueError:
        raise FalhaDeEntrada("arquivo consumo.csv: campo 'data' com valor inválido "
                             "(esperado AAAA-MM-DD)")
    referencia = max(datas)
    corte = referencia - timedelta(days=JANELA_COBERTURA_DIAS - 1)
    consumo_30d = {codigo: 0 for codigo in itens}
    ultimo_consumo = {}
    for l, d in zip(linhas, datas):
        codigo = (l["codigo"] or "").strip()
        if codigo not in itens:
            continue
        qtd = inteiro(l["quantidade"], "consumo.csv", "quantidade", codigo)
        if d >= corte:
            consumo_30d[codigo] += qtd
        if codigo not in ultimo_consumo or d > ultimo_consumo[codigo]:
            ultimo_consumo[codigo] = d
    return referencia, consumo_30d, ultimo_consumo


def carregar_transito(linhas, itens):
    transito = {}
    for l in linhas:
        codigo = (l["codigo"] or "").strip()
        if codigo not in itens:
            continue
        qtd = inteiro(l["quantidade"], "transito.csv", "quantidade", codigo)
        transito[codigo] = transito.get(codigo, 0) + qtd
    return transito


def classificar(item, media_diaria, dias_sem_consumo, qtd_transito):
    estoque, minimo = item["estoque"], item["minimo"]
    cobertura = (estoque / media_diaria) if media_diaria > 0 else None
    zerado = estoque == 0
    abaixo = minimo is not None and estoque < minimo
    if dias_sem_consumo >= DIAS_PARADO and (zerado or abaixo):
        return "REVISAR", cobertura, False
    if not zerado and not abaixo:
        return None, cobertura, False
    if zerado:
        nivel = "CRÍTICA" if item["criticidade"] in ("alta", "media") else "MÉDIA"
    elif cobertura is None:
        nivel = "BAIXA"
    elif cobertura < 3:
        nivel = "ALTA"
    elif cobertura <= 7:
        nivel = "MÉDIA"
    else:
        nivel = "BAIXA"
    cobre = qtd_transito > 0 and (estoque + qtd_transito) >= minimo
    if cobre:
        i = NIVEIS.index(nivel)
        nivel = NIVEIS[min(i + 1, len(NIVEIS) - 1)]
    return nivel, cobertura, cobre


def gerar_relatorio(referencia, alertas, revisar, sem_minimo, total_itens):
    por_nivel = {n: [a for a in alertas if a["nivel"] == n] for n in NIVEIS}
    rupturas = [a for a in alertas if a["estoque"] == 0]
    criticos = por_nivel["CRÍTICA"]
    if criticos:
        frase = (f"Hoje {len(rupturas)} itens em ruptura, {len(criticos)} em "
                 f"nível crítico exigindo ação imediata: "
                 + ", ".join(a["codigo"] for a in criticos) + ".")
    elif rupturas:
        frase = f"Hoje {len(rupturas)} itens em ruptura, nenhum em nível crítico."
    else:
        frase = "Hoje nenhum item está em ruptura; seguem os itens abaixo do mínimo."
    linhas = [
        "# Relatório de Reposição e Ruptura de Matéria-Prima — Ferraz Componentes Metálicos",
        "",
        "**Ferraz Componentes Metálicos (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {referencia.strftime('%d/%m/%Y')} · "
        f"Itens monitorados: {total_itens} · Agente 01 — Reposição e Ruptura de Matéria-Prima",
        "",
        f"> {frase}",
        "",
        "## Resumo por urgência",
        "",
        "| Urgência | Itens |",
        "|---|---|",
    ]
    for n in NIVEIS:
        linhas.append(f"| {n} | {len(por_nivel[n])} |")
    linhas += [f"| Revisar mínimo (parados) | {len(revisar)} |",
               f"| Sem mínimo definido | {len(sem_minimo)} |", ""]
    for n in NIVEIS:
        grupo = por_nivel[n]
        if not grupo:
            continue
        linhas += [f"## {n}", "",
                   "| Código | Descrição | Estoque | Mínimo | Cobertura | Em trânsito |",
                   "|---|---|---|---|---|---|"]
        for a in grupo:
            cob = "—" if a["cobertura"] is None else f"{a['cobertura']:.1f} dias"
            linhas.append(
                f"| {a['codigo']} | {a['descricao']} | {a['estoque']} | {a['minimo']} "
                f"| {cob} | {'sim — cobre o mínimo' if a['transito_cobre'] else ('sim' if a['transito'] > 0 else 'não')} |")
        linhas.append("")
    if revisar:
        linhas += ["## Revisar mínimo — itens parados (sem urgência)", "",
                   "Sem consumo há 60 dias ou mais: não é alerta de ruptura; "
                   "o mínimo cadastrado precisa ser revisto.", "",
                   "| Código | Descrição | Estoque | Mínimo | Último consumo |",
                   "|---|---|---|---|---|"]
        for a in revisar:
            linhas.append(f"| {a['codigo']} | {a['descricao']} | {a['estoque']} | "
                          f"{a['minimo']} | {a['ultimo_consumo']} |")
        linhas.append("")
    if sem_minimo:
        linhas += ["## Sem mínimo definido — sem alerta de ruptura", "",
                   "Itens sem estoque mínimo cadastrado: cadastrar o mínimo "
                   "para entrarem no monitoramento.", "",
                   "| Código | Descrição | Estoque | Giro |",
                   "|---|---|---|---|"]
        for it in sem_minimo:
            linhas.append(f"| {it['codigo']} | {it['descricao']} | {it['estoque']} "
                          f"| {it['criticidade']} |")
        linhas.append("")
    linhas += ["---",
               "Relatório gerado pelo Agente 01 a partir de estoque.csv, "
               "consumo.csv e transito.csv. Cobertura = estoque ÷ média diária "
               "de consumo dos últimos 30 dias. O agente não sugere quantidade "
               "de compra (Agente 02) nem contata fornecedores."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 01 — Reposição e Ruptura de Matéria-Prima (Varejo)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"),
                        help="pasta com estoque.csv, consumo.csv e transito.csv")
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_reposicao_mp.md"),
                        help="arquivo do relatório gerado")
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        itens, sem_minimo = carregar_estoque(
            ler_csv(dados / "estoque.csv", COLUNAS_ESTOQUE, "estoque"))
        referencia, consumo_30d, ultimo_consumo = analisar_consumo(
            ler_csv(dados / "consumo.csv", COLUNAS_CONSUMO, "consumo"), itens)
        transito = carregar_transito(
            ler_csv(dados / "transito.csv", COLUNAS_TRANSITO, "trânsito"), itens)
    except FalhaDeEntrada as e:
        print(f"AGENTE 01 PAROU — {e}", file=sys.stderr)
        return 2
    alertas, revisar = [], []
    for codigo in sorted(itens):
        item = itens[codigo]
        if item["minimo"] is None:
            continue
        media_diaria = consumo_30d.get(codigo, 0) / JANELA_COBERTURA_DIAS
        ultima = ultimo_consumo.get(codigo)
        dias_sem_consumo = (referencia - ultima).days if ultima else 10 ** 6
        nivel, cobertura, cobre = classificar(
            item, media_diaria, dias_sem_consumo, transito.get(codigo, 0))
        registro = {**item, "cobertura": cobertura,
                    "transito": transito.get(codigo, 0), "transito_cobre": cobre,
                    "ultimo_consumo": ultima.strftime("%d/%m/%Y") if ultima else "sem consumo no histórico"}
        if nivel == "REVISAR":
            revisar.append(registro)
        elif nivel:
            registro["nivel"] = nivel
            alertas.append(registro)

    def chave(a):
        return (NIVEIS.index(a["nivel"]),
                a["cobertura"] if a["cobertura"] is not None else float("inf"),
                a["codigo"])
    alertas.sort(key=chave)
    revisar.sort(key=lambda a: a["codigo"])
    sem_minimo.sort(key=lambda i: i["codigo"])
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(
        gerar_relatorio(referencia, alertas, revisar, sem_minimo, len(itens)),
        encoding="utf-8")
    rupturas = [a for a in alertas if a["estoque"] == 0]
    print(f"Relatório gerado: {saida}")
    print(f"Itens monitorados: {len(itens)} | alertas: {len(alertas)} "
          f"(rupturas: {len(rupturas)}) | revisar mínimo: {len(revisar)} | "
          f"sem mínimo: {len(sem_minimo)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
