# Pendências do manuscrito v3 (atualizado em 01/01/2027)

Rascunho de 30/12 escrito sem ler resultado, store ou log. Resultados preenchidos em 01/01 a partir da análise
congelada (`data/analysis.json`) e do depósito da corrida (`data/run-facts.json`, gerado por `build_run_facts.py`).

## Depende de decisão do Toto

1. **Venue.** Nenhum foi presumido. A escolha muda: anonimização (o rascunho traz autor e ORCID), limite de páginas,
   Highlights (não escritos), declarações e se a carta de resposta vai junto. A carta de rejeição convida a
   ressubmeter ao IP&M como **nova submissão**, citando o número de referência (IPM-D-26-10125), com cover letter que
   explique o que mudou e o que não mudou.

   | Destino | Prazo | A favor | Contra |
   |---|---|---|---|
   | **TMLR** (recomendado) | sem prazo (submissão contínua) | os dois critérios são afirmações apoiadas em evidência e interesse para parte do público; um estudo estreito e honesto cabe | double-blind (anonimizar texto, repo, DOI e nome do pacote no que identificar o autor); LaTeX próprio; escopo é ML, avaliação de recuperação é vizinha |
   | IP&M, ressubmissão | sem prazo | convite explícito; `response-letter.md` serve de cover letter | o artigo novo é bem mais estreito que o rejeitado; responde removendo boa parte dos pontos |
   | SIGIR 2027, Reproducibility and Replicability | resumo 4/2/2027, texto 11/2/2027 (AoE) | 9 páginas mais referências; público de IR | double-anonymous; o track pede reproduzir ou replicar trabalho anterior identificado, e o v3 não foi desenhado assim |

   Conferido em 30/12/2026: `jmlr.org/tmlr/` (acceptance criteria, author guide) e
   `sigir2027.org/pages/submit-reproducibility.html`. O TMLR recusa sobreposição com trabalho já publicado: conferir na
   política dele se o depósito do protocolo no Zenodo conta.
2. **Carta de rejeição.** Lida inteira em 30/12, fora do repo; `response-letter.md` traz só paráfrases.
3. **Funding e conflito.** Confirmado pelo Toto em 30/12: sem financiamento externo e sem vínculo com os autores do
   MemBench. O rascunho também diz que não há relação financeira com os desenvolvedores do Mem0: **falta confirmar essa
   parte**. Se o `nox-supermem` já for produto à venda quando submeter, a declaração precisa dizer (E14).
4. **Declaração de IA.** Conferir a lista de ferramentas na data da submissão (inclui o que for usado na auditoria).
5. **Contexto do estudo anterior.** A introdução cita a rejeição pelo número e o resultado exploratório do protocolo v2
   (direção, sem número). Manter, encurtar ou tirar a menção à rejeição.
6. **Margem 0,05.** Está como julgamento do autor, sem ligação com efeito no usuário. Um revisor pode cobrar.
7. **Vozes / auditoria adversarial** antes de submeter (G2): a pedido seu.

## O que falta

- Depósito das saídas no Zenodo e o DOI: há um único marcador `[DOI-OUTPUTS]`, em Data and code availability. A carta
  (Major 4 e 8) ainda diz que as saídas não foram depositadas; atualizar junto.
- Conferir Schuirmann 1987 e Cameron 2008 no artigo (editor bloqueou com anti-bot em 01/01; Järvelin e Lakens conferidos).
- Stores: duas cópias (VPS de Pesquisa e `~/Backups/memory-compare-v3-lastro/full-run.tar.zst`, sha256 igual em 01/01).
- Highlights, keywords, figura (se o venue pedir), LaTeX, anonimização.
- `PROVENANCE.json` + `tools/provenance.py --check` (só cita commit que já está na `main`, então depois do merge) e
  extensão de `paper/claims_check.py` para este diretório.
- `check_numbers.py` não roda no CI: rodar à mão (`python3 check_numbers.py --selftest`).
- Gate G2: auditoria adversarial por quem não escreveu, antes de submeter.

## Lacunas conhecidas

- **Trabalhos relacionados curtos.** Não houve varredura sistemática (Lune/alphaXiv não estavam disponíveis nesta
  execução; a conferência foi por Crossref, arXiv, Zenodo e PyPI). Faltam: comparações de sistemas de memória sob um
  mesmo protocolo (2025–2026), armazenamento bruto contra extração, e testes de equivalência em avaliação de IR.
- BM25: o Crossref do DOI 10.1561/1500000019 dá 4(1–2):1–174; o PDF do artigo dá 3(4):333–389, que é o usado.
- Packer e Rasmussen: conferidos título e autores; a frase sobre o conteúdo vem do título e do que o manuscrito
  anterior dizia, não de releitura do texto.
- BEAM: corrigido em 01/01 conforme `eval/q4-comparison/confirm-beam/RESULTS.md` (um arquivo por mensagem contra um por bloco; ganho atribuído à unidade só de forma exploratória). A frase do protocolo depositado é imprecisa e está declarada na §3.8.
- A sobreposição de nomes próprios 0,33 contra 0,02 saiu do manuscrito: a medida não está definida em registro nenhum (continua no protocolo).
- A frase «o pacote foi mudado depois, num diagnóstico feito nas mesmas queries» vem das lições (E5) e da carta ao
  editor anterior; conferir a versão citada se o texto ganhar número de versão.
- `avoid-ai-writing`: em 01/01, catálogo `patterns.md` lido e detector rodado (manuscrito 0, carta 1); os negritos e
  travessões que ele aponta são rótulos que já existiam.

## G2 (estado)

| Item | Estado |
|---|---|
| Tabela afirmação → fonte → braço → versão | parcial, abaixo; refazer depois dos resultados |
| PRE/POST; «pre-specified» só com DOI anterior | tabela na seção 4; o título diz «deposited protocol» |
| Auditoria adversarial por quem não escreveu | Codex, Kimi e Gemini em 01/01 («submeter depois de corrigir»); correções aplicadas, sem segunda rodada |
| Referências em Crossref/Anthology | feito para DOIs; arXiv para os demais; faltam Schuirmann e Cameron no artigo (ver `references.md`) |
| Declarações de IA e conflito | funding e MemBench confirmados; falta Mem0 (item 3) e a lista de ferramentas (item 4) |
| Data availability com links | protocolo ok; depósito de resultados não existe |
| `provenance.py`, `claims_check.py` | não rodados para este diretório |
| Resultados conferidos | `check_numbers.py --selftest`, 01/01/2027 |
| `avoid-ai-writing` e vozes depois do texto fechado | passada no texto com resultados em 01/01; vozes rodadas em 01/01 sobre o texto anterior às correções |

| Afirmação (título e abstract) | Fonte | Braço | Versão |
|---|---|---|---|
| «deposited protocol», antes de qualquer histórico retido | DOI …25814838; `docs/HANDOFF.md` (30/12, conferência 01:43:04Z, lançamento 01:47:37Z) | todos | v1.0 |
| 649 históricos, 50 clusters, um documento por turno | `PROTOCOL.md` §2; `manifest.json` | N, M0, B | revisão `dac5304b` |
| Mesmo modelo e dimensão, task settings diferentes | `PROTOCOL.md` §3; `PILOT.md` | N, M0 | 3.11.6; 2.2.1 |
| Margem 0,05, TOST, bootstrap por cluster | `PROTOCOL.md` §5; `analyse.py` | N, M0 | v1.0 |
| MN uma vez, 200 | `PROTOCOL.md` §2, §3 | MN | 2.2.1 |
| Autor desenvolve; unidade de origem favorável | `PROTOCOL.md` §0, §2 | — | — |

## Owner decisions, 2026-12-31

- No funding, and no financial relationship with the MemBench authors or with the developers of Mem0 (confirmed).
- Route: a peer-reviewed journal first, arXiv afterwards. Proposed journal: TMLR. Its editorial policy (read
  2026-12-31, jmlr.org/tmlr/editorial-policies.html) accepts overlap with preprints and excludes reuse from archival,
  peer-reviewed venues; the Zenodo protocol deposit is not peer reviewed. Submission is anonymised.
