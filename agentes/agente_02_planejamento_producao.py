#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 02 — Planejamento de Produção e Necessidade de MP (Projeto Indústria, B2A).

Missão (desenho do segmento, agente nº 2 do mapa): ordem de produção
nasce certa — cruza as ORDENS DE PRODUÇÃO programadas com a ficha
técnica (BOM) de cada produto e com o estoque de matéria-prima, e
transforma o que falta em SUGESTÕES de compra com antecedência:
quantidade, fornecedor usual e data limite para pedir. O agente sugere;
quem compra é humano.

Entradas (CSV, pasta dados/ por padrão):
  - ordens.csv     ordem_id, produto_id, quantidade, data_inicio,
                   data_entrega, cliente
  - bom.csv        produto_id, material_codigo, quantidade_por_unidade
                   (ficha técnica cadastrada pela engenharia)
  - estoque.csv, consumo.csv, transito.csv (mesma base do Agente 01)
  - materiais.csv  codigo, ..., fornecedor_id (fornecedor USUAL)
  - fornecedores.csv (prazo prometido = lead time da data limite)

QUEM ENTRA:
  1) Materiais com demanda de ordens que começam na JANELA (referência
     até +30 dias): demanda = soma de (quantidade da ordem x
     quantidade_por_unidade do BOM).
  2) Itens alertados pelo Agente 01 SEM ordem na janela: demanda =
     previsão de consumo (média diária de 30 dias x 30).
  3) Item com ordem na janela entra MESMO SEM estoque mínimo cadastrado
     (a ordem é demanda certa; o alvo é a demanda e o relatório sinaliza
     "sem mínimo"). Item sem ordem e sem mínimo fica fora.
  NÃO entram: parados ("revisar mínimo") e ordens fora da janela.

REGRAS DE CÁLCULO:
  1) Quantidade sugerida = teto(demanda + mínimo − estoque − trânsito);
     mínimo ausente conta 0. Se <= 0, "sem necessidade".
  2) Data limite: com ordem, início da ordem mais cedo do item MENOS o
     prazo do fornecedor usual; sem ordem, esgotamento do estoque MENOS
     o prazo. Vencida -> PEDIR JÁ.
  3) Urgência exibida = nível do Agente 01; item que só tem ordem entra
     como PLANEJADO.
  4) Atraso médio do fornecedor é só alerta; não entra na data limite.

O agente NÃO faz: não monta o plano de produção (vem de ordens.csv),
não altera a ficha técnica (é da engenharia), não cota (Agente 03),
não emite pedido (Agente 04).

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
valor inválido, ordem com produto sem BOM, BOM com material fora do
cadastro, estoque negativo -> PARA, nomeia arquivo/campo, sem relatório
parcial, código 2.

Saída: agentes/saidas/relatorio_planejamento_producao.md
Uso: python3 agentes/agente_02_planejamento_producao.py [--dados PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import math
import sys
from datetime import date, timedelta
from pathlib import Path

NIVEIS = ["CRÍTICA", "ALTA", "MÉDIA", "BAIXA"]
COLUNAS_ESTOQUE = ["codigo", "descricao", "tipo", "estoque_atual",
                   "estoque_minimo", "criticidade", "unidade"]
COLUNAS_CONSUMO = ["data", "codigo", "quantidade"]
COLUNAS_TRANSITO = ["pedido_ref", "codigo", "fornecedor_id", "quantidade",
                    "data_prevista"]
COLUNAS_INSUMOS = ["codigo", "descricao", "tipo", "unidade", "custo",
                   "estoque_minimo", "fornecedor_id"]
COLUNAS_FORNECEDORES = ["fornecedor_id", "nome", "prazo_prometido_dias",
                        "condicao_pagamento", "pedido_minimo_reais",
                        "atraso_medio_dias", "entregas_atrasadas_pct"]
COLUNAS_ORDENS = ["ordem_id", "produto_id", "quantidade", "data_inicio",
                  "data_entrega", "cliente"]
COLUNAS_BOM = ["produto_id", "material_codigo", "quantidade_por_unidade"]
COLUNAS_MATERIAIS = ["codigo", "descricao", "tipo", "unidade", "custo",
                     "estoque_minimo", "fornecedor_id"]
JANELA_DIAS = 30
DIAS_PARADO = 60
LIMITE_ATRASO_ALERTA = 3.0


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


def inteiro(valor, arquivo, campo, chave):
    try:
        return int(str(valor).strip())
    except (TypeError, ValueError):
        raise FalhaDeEntrada(
            f"arquivo {arquivo}: campo '{campo}' inválido para {chave}: {valor!r}")


def numero(valor, arquivo, campo, chave):
    try:
        return float(str(valor).strip().replace(",", "."))
    except (TypeError, ValueError):
        raise FalhaDeEntrada(
            f"arquivo {arquivo}: campo '{campo}' inválido para {chave}: {valor!r}")


def carregar_estoque(linhas):
    itens = {}
    for l in linhas:
        codigo = (l["codigo"] or "").strip()
        if not codigo:
            raise FalhaDeEntrada("arquivo estoque.csv: linha sem código")
        atual = inteiro(l["estoque_atual"], "estoque.csv", "estoque_atual", codigo)
        if atual < 0:
            raise FalhaDeEntrada(
                f"arquivo estoque.csv: estoque negativo no item {codigo} "
                f"(estoque_atual = {atual}). Nenhum número foi corrigido.")
        bruto = (l["estoque_minimo"] or "").strip()
        criticidade = (l["criticidade"] or "").strip().lower()
        if criticidade not in ("alta", "media", "baixa"):
            raise FalhaDeEntrada(
                f"arquivo estoque.csv: campo 'criticidade' inválido para "
                f"{codigo}: {l['criticidade']!r}")
        itens[codigo] = {"codigo": codigo, "descricao": l["descricao"],
                         "tipo": l["tipo"], "criticidade": criticidade,
                         "unidade": l["unidade"], "estoque": atual,
                         "minimo": None if bruto == "" else
                                   inteiro(bruto, "estoque.csv", "estoque_minimo", codigo)}
    return itens


def analisar_consumo(linhas, itens):
    if not linhas:
        raise FalhaDeEntrada("arquivo consumo.csv: nenhuma linha de consumo")
    try:
        datas = [date.fromisoformat((l["data"] or "").strip()) for l in linhas]
    except ValueError:
        raise FalhaDeEntrada("arquivo consumo.csv: campo 'data' com valor inválido")
    referencia = max(datas)
    corte = referencia - timedelta(days=JANELA_DIAS - 1)
    consumo_30d = {c: 0 for c in itens}
    ultimo = {}
    for l, d in zip(linhas, datas):
        codigo = (l["codigo"] or "").strip()
        if codigo not in itens:
            continue
        qtd = inteiro(l["quantidade"], "consumo.csv", "quantidade", codigo)
        if d >= corte:
            consumo_30d[codigo] += qtd
        if codigo not in ultimo or d > ultimo[codigo]:
            ultimo[codigo] = d
    return referencia, consumo_30d, ultimo


def carregar_transito(linhas, itens):
    transito = {}
    for l in linhas:
        codigo = (l["codigo"] or "").strip()
        if codigo not in itens:
            continue
        qtd = inteiro(l["quantidade"], "transito.csv", "quantidade", codigo)
        transito[codigo] = transito.get(codigo, 0) + qtd
    return transito


def carregar_demanda_ordens(ordens, bom_linhas, itens, referencia):
    """Demanda por material = soma, nas ordens que começam na janela, de
    quantidade da ordem x quantidade_por_unidade da ficha técnica (BOM)."""
    bom = {}
    for l in bom_linhas:
        codigo = (l["material_codigo"] or "").strip()
        if codigo not in itens:
            raise FalhaDeEntrada(
                f"arquivo bom.csv: material fora do cadastro: {codigo}")
        try:
            qpu = float(str(l["quantidade_por_unidade"]).replace(",", "."))
        except (TypeError, ValueError):
            raise FalhaDeEntrada(
                f"arquivo bom.csv: quantidade_por_unidade inválida para "
                f"{l['produto_id']}/{codigo}: {l['quantidade_por_unidade']!r}")
        bom.setdefault((l["produto_id"] or "").strip(), []).append((codigo, qpu))
    demanda, inicio_mais_cedo, ops_por_item = {}, {}, {}
    for l in ordens:
        oid = (l["ordem_id"] or "").strip()
        produto = (l["produto_id"] or "").strip()
        if produto not in bom:
            raise FalhaDeEntrada(
                f"arquivo ordens.csv: produto sem ficha técnica (BOM) na "
                f"ordem {oid}: {produto}")
        try:
            inicio = date.fromisoformat((l["data_inicio"] or "").strip())
        except ValueError:
            raise FalhaDeEntrada(
                f"arquivo ordens.csv: data_inicio inválida na ordem {oid}")
        if inicio < referencia or inicio > referencia + timedelta(days=JANELA_DIAS):
            continue  # fora da janela: não gera necessidade nesta rodada
        qtd_ordem = inteiro(l["quantidade"], "ordens.csv", "quantidade", oid)
        for codigo, qpu in bom[produto]:
            demanda[codigo] = demanda.get(codigo, 0.0) + qtd_ordem * qpu
            ops_por_item.setdefault(codigo, []).append(oid)
            if codigo not in inicio_mais_cedo or inicio < inicio_mais_cedo[codigo]:
                inicio_mais_cedo[codigo] = inicio
    return demanda, inicio_mais_cedo, ops_por_item


def nivel_alerta(item, media_diaria, dias_sem_consumo, qtd_transito):
    """Mesmas regras 1–5 do Agente 01 (para urgência e fronteira)."""
    estoque, minimo = item["estoque"], item["minimo"]
    cobertura = (estoque / media_diaria) if media_diaria > 0 else None
    zerado = estoque == 0
    abaixo = minimo is not None and estoque < minimo
    if dias_sem_consumo >= DIAS_PARADO and (zerado or abaixo):
        return "REVISAR", cobertura
    if not zerado and not abaixo:
        return None, cobertura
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
    if qtd_transito > 0 and (estoque + qtd_transito) >= minimo:
        nivel = NIVEIS[min(NIVEIS.index(nivel) + 1, len(NIVEIS) - 1)]
    return nivel, cobertura


def fmt_data(d):
    return d.strftime("%d/%m/%Y")


def gerar_relatorio(referencia, sugestoes, sem_necessidade):
    pedir_ja = [s for s in sugestoes if s["pedir_ja"]]
    if pedir_ja:
        frase = (f"{len(sugestoes)} sugestões de compra a partir das "
                 f"ordens da janela de {JANELA_DIAS} dias e dos alertas "
                 f"do Agente 01; {len(pedir_ja)} com data limite já vencida "
                 f"(pedir já): " + ", ".join(s["codigo"] for s in pedir_ja) + ".")
    else:
        frase = (f"{len(sugestoes)} sugestões de compra a partir das "
                 f"ordens da janela e dos alertas do Agente 01.")
    linhas = [
        "# Relatório de Planejamento — Sugestões de Compra",
        "",
        "**Ferraz Componentes Metálicos (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {fmt_data(referencia)} · Itens avaliados: "
        f"{len(sugestoes) + len(sem_necessidade)} · Agente 02 — Planejamento "
        f"de Safra e Necessidade",
        "",
        f"> {frase}",
        "",
        "## Sugestões de compra (para aprovação humana)",
        "",
        "| Código | Descrição | Urgência (Ag. 01) | Estoque | Mínimo | Demanda | Em trânsito | Qtd sugerida | Fornecedor usual | Prazo | Data limite |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s in sugestoes:
        limite = fmt_data(s["data_limite"]) + (" — PEDIR JÁ" if s["pedir_ja"] else "")
        linhas.append(
            f"| {s['codigo']} | {s['descricao']} | {s['nivel']} | {s['estoque']} "
            f"| {s['minimo_txt']} | {s['demanda']:.0f} | {s['transito']} "
            f"| **{s['qtd']} {s['unidade']}** | {s['fornecedor_nome']} "
            f"({s['fornecedor_id']}) | {s['prazo']} dias | {limite} |")
    linhas.append("")
    atrasados = [s for s in sugestoes if s["atraso_medio"] >= LIMITE_ATRASO_ALERTA]
    if atrasados:
        linhas += ["## Atenção — fornecedor com atraso médio alto", "",
                   "O atraso médio é fato da base, mostrado para o humano "
                   "decidir; não entra no cálculo da data limite.", "",
                   "| Fornecedor | Atraso médio | Itens |", "|---|---|---|"]
        vistos = {}
        for s in atrasados:
            vistos.setdefault((s["fornecedor_id"], s["fornecedor_nome"],
                               s["atraso_medio"]), []).append(s["codigo"])
        for (fid, nome, atraso), codigos in sorted(vistos.items()):
            linhas.append(f"| {nome} ({fid}) | {atraso:.1f} dias | {', '.join(codigos)} |")
        linhas.append("")
    if sem_necessidade:
        linhas += ["## Sem necessidade de compra nesta rodada", "",
                   "Itens com ordem na janela em que estoque + trânsito "
                   "já cobrem a demanda + o mínimo: nada a comprar agora.", "",
                   "| Código | Descrição | Motivo |", "|---|---|---|"]
        for s in sem_necessidade:
            linhas.append(f"| {s['codigo']} | {s['descricao']} | estoque + "
                          f"trânsito cobrem a demanda da janela |")
        linhas.append("")
    linhas += ["---",
               "Relatório gerado pelo Agente 02. Demanda = soma das "
               "quantidades das ordens que começam em até 30 dias "
               "(ordens.csv + bom.csv) ou, para alertas sem ordem na janela, "
               "previsão de consumo (média diária de 30 dias × 30). "
               "Quantidade sugerida = demanda + estoque mínimo − estoque "
               "− trânsito. O agente sugere; quem aprova e compra é humano. "
               "Nenhuma decisão agronômica é tomada aqui."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 02 — Planejamento de Produção (Agro)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_planejamento_producao.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        itens = carregar_estoque(ler_csv(dados / "estoque.csv", COLUNAS_ESTOQUE, "estoque"))
        referencia, consumo_30d, ultimo = analisar_consumo(
            ler_csv(dados / "consumo.csv", COLUNAS_CONSUMO, "consumo"), itens)
        transito = carregar_transito(ler_csv(dados / "transito.csv", COLUNAS_TRANSITO, "trânsito"), itens)
        insumos = {l["codigo"]: l for l in ler_csv(dados / "materiais.csv", COLUNAS_MATERIAIS, "materiais")}
        fornecedores = {}
        for l in ler_csv(dados / "fornecedores.csv", COLUNAS_FORNECEDORES, "fornecedores"):
            fid = (l["fornecedor_id"] or "").strip()
            fornecedores[fid] = {
                "nome": l["nome"],
                "prazo": inteiro(l["prazo_prometido_dias"], "fornecedores.csv",
                                 "prazo_prometido_dias", fid),
                "atraso_medio": numero(l["atraso_medio_dias"], "fornecedores.csv",
                                       "atraso_medio_dias", fid)}
        demanda, inicio_cedo, _ops = carregar_demanda_ordens(
            ler_csv(dados / "ordens.csv", COLUNAS_ORDENS, "ordens de produção"),
            ler_csv(dados / "bom.csv", COLUNAS_BOM, "ficha técnica (BOM)"),
            itens, referencia)
    except FalhaDeEntrada as e:
        print(f"AGENTE 02 PAROU — {e}", file=sys.stderr)
        return 2

    sugestoes, sem_necessidade = [], []
    for codigo in sorted(itens):
        item = itens[codigo]
        if item["minimo"] is None and codigo not in demanda:
            continue  # sem mínimo e sem ordem na janela: fora desta rodada
        media_diaria = consumo_30d.get(codigo, 0) / JANELA_DIAS
        ult = ultimo.get(codigo)
        dias_sem = (referencia - ult).days if ult else 10 ** 6
        nivel, cobertura = nivel_alerta(item, media_diaria, dias_sem,
                                        transito.get(codigo, 0))
        tem_ordem = codigo in demanda
        if nivel == "REVISAR":
            continue
        if not tem_ordem and nivel is None:
            continue  # sem ordem na janela e sem alerta: fora desta rodada
        if tem_ordem:
            dem = float(demanda[codigo])
            nivel_exibido = nivel if nivel else "PLANEJADO"
        else:
            dem = media_diaria * JANELA_DIAS
            nivel_exibido = nivel
        if codigo not in insumos:
            print(f"AGENTE 02 PAROU — item {codigo} do estoque não está em materiais.csv",
                  file=sys.stderr)
            return 2
        fid = (insumos[codigo]["fornecedor_id"] or "").strip()
        if fid not in fornecedores:
            print(f"AGENTE 02 PAROU — fornecedor {fid} do item {codigo} não está em fornecedores.csv",
                  file=sys.stderr)
            return 2
        forn = fornecedores[fid]
        minimo_efetivo = item["minimo"] if item["minimo"] is not None else 0
        qtd = math.ceil(dem + minimo_efetivo - item["estoque"] - transito.get(codigo, 0))
        registro = {**item, "minimo": minimo_efetivo,
                    "minimo_txt": (str(item["minimo"]) if item["minimo"] is not None
                                   else "— (sem mínimo)"),
                    "nivel": nivel_exibido, "demanda": dem,
                    "transito": transito.get(codigo, 0), "fornecedor_id": fid,
                    "fornecedor_nome": forn["nome"], "prazo": forn["prazo"],
                    "atraso_medio": forn["atraso_medio"]}
        if qtd <= 0:
            if tem_ordem:
                sem_necessidade.append(registro)
            continue
        if tem_ordem:
            data_limite = inicio_cedo[codigo] - timedelta(days=forn["prazo"])
        elif cobertura is None:
            data_limite = referencia - timedelta(days=forn["prazo"])
        else:
            data_limite = (referencia + timedelta(days=int(cobertura))
                           - timedelta(days=forn["prazo"]))
        pedir_ja = data_limite <= referencia
        if pedir_ja:
            data_limite = referencia
        registro.update({"qtd": qtd, "data_limite": data_limite,
                         "pedir_ja": pedir_ja})
        sugestoes.append(registro)

    ordem = {n: i for i, n in enumerate(NIVEIS + ["PLANEJADO"])}
    sugestoes.sort(key=lambda s: (ordem[s["nivel"]], s["data_limite"], s["codigo"]))
    sem_necessidade.sort(key=lambda s: s["codigo"])
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, sugestoes, sem_necessidade),
                     encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Sugestões: {len(sugestoes)} | sem necessidade: {len(sem_necessidade)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
