#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente 05 — Atendimento e Orçamentos B2B (Projeto Indústria, B2A).

Missão (desenho do segmento, agentes nº 13 e 14 do mapa): o cliente sabe
onde está o pedido dele antes de precisar perguntar — responde status
de pedido, estoque de produto acabado, preço de tabela e prazo de
produção cadastrados, a partir das bases oficiais, e encaminha para o
comercial o que é negociação, condição especial ou reclamação.

Entradas (CSV, pasta dados/ por padrão):
  - consultas_clientes.csv  consulta_id, canal, tipo, referencia,
    mensagem — tipos: status_pedido, estoque_produto, preco, prazo,
    negociacao, reclamacao, outro
  - pedidos_clientes.csv    pedido_id, cliente, produto_id, quantidade,
    status (aguardando_producao | em_producao | expedido | entregue),
    previsao_entrega
  - produtos.csv            produto_id, nome, preco_tabela,
    prazo_producao_dias, estoque_acabado
  - consumo.csv             só para a data de referência (maior data)

REGRAS:
  1) status_pedido: responde status e previsão de entrega da base —
     nunca inventa andamento ("está na metade") nem promete antecipar.
  2) estoque_produto: responde a quantidade em estoque da base; zero é
     informado como zero, com o prazo de produção cadastrado.
  3) preco: responde o preço de TABELA cadastrado. Desconto, condição
     especial e preço fora da tabela são do comercial (humano).
  4) prazo: responde o prazo de produção cadastrado do produto.
  5) negociacao, reclamacao e outro: ENCAMINHA para humano.
  6) Referência fora da base é erro de entrada (falha limpa).

O agente NÃO faz: não negocia, não dá desconto, não promete prazo
diferente do cadastrado, não altera pedido, não trata reclamação.

Exceções (falha limpa): arquivo faltando, coluna ausente/renomeada,
tipo de consulta desconhecido, referência desconhecida -> PARA, nomeia
arquivo/campo, sem relatório parcial, código 2.

Saída: agentes/saidas/relatorio_atendimento.md
Uso: python3 agentes/agente_05_atendimento.py [--dados PASTA] [--saida ARQUIVO]
Somente biblioteca padrão do Python 3.
"""

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

COLUNAS_CONSULTAS = ["consulta_id", "canal", "tipo", "referencia", "mensagem"]
COLUNAS_PEDIDOS = ["pedido_id", "cliente", "produto_id", "quantidade",
                   "status", "previsao_entrega"]
COLUNAS_PRODUTOS = ["produto_id", "nome", "preco_tabela",
                    "prazo_producao_dias", "estoque_acabado"]
COLUNAS_CONSUMO = ["data", "codigo", "quantidade"]
TIPOS_RESPONDE = ("status_pedido", "estoque_produto", "preco", "prazo")
TIPOS_ENCAMINHA = ("negociacao", "reclamacao", "outro")
STATUS_TEXTO = {"aguardando_producao": "aguardando produção",
                "em_producao": "em produção", "expedido": "expedido",
                "entregue": "entregue"}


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


def dinheiro(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_data(iso):
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def responder(consulta, pedidos, produtos):
    tipo, ref = consulta["tipo"], consulta["referencia"]
    if tipo in TIPOS_ENCAMINHA:
        motivo = {"negociacao": "desconto e condição especial são do comercial",
                  "reclamacao": "reclamação é tratada pelo pós-venda humano",
                  "outro": "assunto fora do cadastro de respostas do agente"}[tipo]
        return "ENCAMINHADA", f"Encaminhada para a equipe comercial — {motivo}."
    if tipo == "status_pedido":
        p = pedidos[ref]
        produto = produtos[p["produto_id"]]["nome"]
        return "RESPONDIDA", (f"Seu pedido {ref} ({p['quantidade']} un de "
                              f"{produto}) está {STATUS_TEXTO[p['status']]}. "
                              f"Previsão de entrega: "
                              f"{fmt_data(p['previsao_entrega'])}.")
    prod = produtos[ref]
    if tipo == "estoque_produto":
        if int(prod["estoque_acabado"]) > 0:
            return "RESPONDIDA", (f"Temos {prod['estoque_acabado']} un de "
                                  f"{prod['nome']} em estoque.")
        return "RESPONDIDA", (f"No momento não temos {prod['nome']} em "
                              f"estoque. O prazo de produção cadastrado é de "
                              f"{prod['prazo_producao_dias']} dias.")
    if tipo == "preco":
        preco = float(prod["preco_tabela"])
        return "RESPONDIDA", (f"O preço de tabela do {prod['nome']} é "
                              f"{dinheiro(preco)} por unidade. Condições "
                              f"especiais são tratadas pelo comercial.")
    # prazo
    return "RESPONDIDA", (f"O prazo de produção cadastrado do "
                          f"{prod['nome']} é de {prod['prazo_producao_dias']} "
                          f"dias, a partir da confirmação do pedido.")


def gerar_relatorio(referencia, resultados):
    respondidas = [r for r in resultados if r["desfecho"] == "RESPONDIDA"]
    encaminhadas = [r for r in resultados if r["desfecho"] == "ENCAMINHADA"]
    linhas = [
        "# Relatório de Atendimento B2B — Clientes",
        "",
        "**Ferraz Componentes Metálicos (empresa-modelo fictícia — dados sintéticos)**  ",
        f"Data de referência: {referencia.strftime('%d/%m/%Y')} · Consultas "
        f"simuladas: {len(resultados)} · Respondidas pelo agente: "
        f"{len(respondidas)} · Encaminhadas para humano: {len(encaminhadas)} "
        f"· Agente 05 — Atendimento e Orçamentos B2B",
        "",
        f"> {len(respondidas)} consultas respondidas a partir das bases "
        f"(pedidos, estoque de produto acabado e tabela); "
        f"{len(encaminhadas)} encaminhadas — negociação e reclamação são "
        f"do comercial/pós-venda humano.",
        "",
        "## Consultas do dia (simuladas)",
        "",
        "| Consulta | Canal | Tipo | Referência | Desfecho | Resposta / Encaminhamento |",
        "|---|---|---|---|---|---|",
    ]
    for r in resultados:
        linhas.append(f"| {r['consulta_id']} | {r['canal']} | {r['tipo']} | "
                      f"{r['referencia'] or '—'} | {r['desfecho']} | {r['resposta']} |")
    linhas += ["", "---",
               "Relatório gerado pelo Agente 05 a partir de "
               "consultas_clientes.csv (simuladas), pedidos_clientes.csv e "
               "produtos.csv. Preço é o de tabela cadastrada; nenhuma "
               "condição especial é prometida pelo agente."]
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Agente 05 — Atendimento B2B (Indústria)")
    base = Path(__file__).resolve().parent.parent
    parser.add_argument("--dados", default=str(base / "dados"))
    parser.add_argument("--saida", default=str(base / "agentes" / "saidas" / "relatorio_atendimento.md"))
    args = parser.parse_args()
    dados = Path(args.dados)
    try:
        consultas_raw = ler_csv(dados / "consultas_clientes.csv",
                                COLUNAS_CONSULTAS, "consultas")
        pedidos = {}
        for l in ler_csv(dados / "pedidos_clientes.csv", COLUNAS_PEDIDOS, "pedidos"):
            pid = (l["pedido_id"] or "").strip()
            if (l["status"] or "").strip() not in STATUS_TEXTO:
                raise FalhaDeEntrada(
                    f"arquivo pedidos_clientes.csv: status inválido em "
                    f"{pid}: {l['status']!r}")
            pedidos[pid] = l
        produtos = {l["produto_id"]: l for l in
                    ler_csv(dados / "produtos.csv", COLUNAS_PRODUTOS, "produtos")}
        for pid, p in pedidos.items():
            if p["produto_id"] not in produtos:
                raise FalhaDeEntrada(
                    f"arquivo pedidos_clientes.csv: produto fora do cadastro "
                    f"no pedido {pid}: {p['produto_id']}")
        consumo = ler_csv(dados / "consumo.csv", COLUNAS_CONSUMO, "consumo")
        if not consumo:
            raise FalhaDeEntrada("arquivo consumo.csv: nenhuma linha de consumo")
        try:
            referencia = max(date.fromisoformat((l["data"] or "").strip())
                             for l in consumo)
        except ValueError:
            raise FalhaDeEntrada("arquivo consumo.csv: campo 'data' com valor inválido")
    except FalhaDeEntrada as e:
        print(f"AGENTE 05 PAROU — {e}", file=sys.stderr)
        return 2

    bases = {"status_pedido": pedidos, "estoque_produto": produtos,
             "preco": produtos, "prazo": produtos}
    resultados = []
    for l in consultas_raw:
        cid = (l["consulta_id"] or "").strip()
        tipo = (l["tipo"] or "").strip().lower()
        ref = (l["referencia"] or "").strip()
        if not cid:
            print("AGENTE 05 PAROU — arquivo consultas_clientes.csv: linha sem consulta_id",
                  file=sys.stderr)
            return 2
        if tipo not in TIPOS_RESPONDE + TIPOS_ENCAMINHA:
            print(f"AGENTE 05 PAROU — arquivo consultas_clientes.csv: tipo "
                  f"desconhecido na consulta {cid}: {l['tipo']!r}", file=sys.stderr)
            return 2
        if tipo in TIPOS_RESPONDE and ref not in bases[tipo]:
            print(f"AGENTE 05 PAROU — arquivo consultas_clientes.csv: "
                  f"referência desconhecida na consulta {cid}: {ref}",
                  file=sys.stderr)
            return 2
        consulta = {"consulta_id": cid, "canal": (l["canal"] or "").strip(),
                    "tipo": tipo, "referencia": ref}
        desfecho, resposta = responder(consulta, pedidos, produtos)
        resultados.append({**consulta, "desfecho": desfecho, "resposta": resposta})
    resultados.sort(key=lambda r: r["consulta_id"])
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar_relatorio(referencia, resultados), encoding="utf-8")
    print(f"Relatório gerado: {saida}")
    print(f"Consultas: {len(resultados)} | respondidas: "
          f"{sum(1 for r in resultados if r['desfecho'] == 'RESPONDIDA')} | "
          f"encaminhadas: {sum(1 for r in resultados if r['desfecho'] == 'ENCAMINHADA')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
