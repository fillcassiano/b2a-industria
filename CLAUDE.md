# CLAUDE.md — Projeto Indústria (B2A)

Contexto para continuar este projeto (leia antes de mexer).

## O que é

Cadeia principal de agentes de IA para o segmento Indústria da B2A,
sobre a empresa-modelo fictícia **Ferraz Componentes Metálicos**. Dados
100% sintéticos. Desenho completo do segmento (18 agentes):
`~/workspace/goals/b2a-service-sales-launch/files/projeto-empresa-agentes-industria.md`.
Padrão herdado do piloto: `~/workspace/b2a/distribuidora-horizonte/`.

## Estado atual (18/12/2026)

- **6/6 agentes da cadeia principal construídos e VALIDADOS sem
  divergências** (ver `validacao/resultado_agente_0X.md`).
- Números da rodada de referência (17/12/2026): 14 materiais, 6 alertas
  (3 rupturas), 8 sugestões, cotação R$ 37.307,50, 5 pedidos
  R$ 36.178,30, 8 atendimentos (5 respondidos, 3 encaminhados).

## Como rodar

```bash
python3 gerar_dados.py                 # recria dados/ (seed fixa)
python3 agentes/agente_01_reposicao.py
python3 agentes/agente_02_planejamento_producao.py
python3 agentes/agente_03_cotacao.py
python3 agentes/agente_04_pedidos.py   # exige dados/aprovacao_cotacao.csv
python3 agentes/agente_05_atendimento.py
python3 agentes/agente_06_orquestrador.py
python3 validacao/validar_agente_01.py # ... até o 06
```

## Convenções (não quebrar)

- Python somente biblioteca padrão; comentários e textos em pt-BR.
- Falha limpa: entrada ausente/inválida = parar, nomear arquivo/campo,
  exit 2, NENHUM relatório parcial.
- Fronteiras: agente sugere/recomenda/rascunha; ação externa só com
  aprovação humana registrada (Agente 04). Preço fora da tabela e
  negociação são do comercial. BOM é da engenharia: só leitura.
- O Agente 02 tem DUAS fontes de demanda: ordens de produção na janela
  de 30 dias via BOM (principal) e, para alertas do Agente 01 sem ordem
  na janela, a fórmula de consumo. Item com ordem entra MESMO sem
  mínimo cadastrado (alvo = demanda, sinalizado "— (sem mínimo)").
- Preço só existe na base (custo do fornecedor usual) ou em
  `dados/cotacoes.csv` opcional. Nunca inventar preço ou andamento de
  pedido ("está na metade" não existe: status é o da base).
- Gabarito em `dados/gabarito.json` (+ `.md`): gerado junto com os
  dados; os validadores leem dele. `dados/aprovacao_cotacao.csv` é
  cenário de simulação rotulado (não é gerado pelo gerador).
- Ao alterar um agente: rodar o validador dele E o do Agente 06.

## Próximos passos sugeridos

1. Backlog do desenho: Recebimento e Conferência, Qualidade/Não
   Conformidades, Manutenção Preventiva, Expedição, Custos.
2. Publicação (GitHub/LinkedIn) é fase posterior, após validação — não
   publicar sem instrução expressa.
