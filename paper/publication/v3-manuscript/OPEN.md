# Pendências do manuscrito v3 (rascunho de 30/12/2026)

Escrito sem ler nenhum resultado, store ou log da corrida.

## Depende de decisão do Toto

1. **Venue.** Nenhum foi presumido. A escolha muda: anonimização (o rascunho traz autor e ORCID), limite de palavras,
   Highlights (não escritos), declarações e se a carta de resposta vai junto.
2. **Carta de rejeição.** Salvar o texto inteiro (8 Major, 16 Minor) fora do repo público e apontar o caminho; o
   conector cortou a leitura em 27/12. Sem ele, `response-letter.md` fica com marcadores. Decidir também se o texto dos
   revisores pode ser citado num arquivo de repo público (sugestão: não commitar as citações).
3. **Funding e conflito.** O rascunho diz «no external funding» e «no financial relationship with the developers of Mem0
   or the authors of MemBench»: confirmar. Se o `nox-supermem` já for produto à venda quando submeter, a declaração
   precisa dizer (E14).
4. **Declaração de IA.** Conferir a lista de ferramentas na data da submissão (inclui o que for usado na auditoria).
5. **Contexto do estudo anterior.** A introdução cita a rejeição pelo número e o resultado exploratório do protocolo v2
   (direção, sem número). Manter, encurtar ou tirar a menção à rejeição.
6. **Margem 0,05.** Está como julgamento do autor, sem ligação com efeito no usuário. Um revisor pode cobrar.
7. **Vozes / auditoria adversarial** antes de submeter (G2): a pedido seu.

## O que falta

- Resultados: preencher todos os `[RESULT: ...]` a partir de `analysis.json` / `analysis.md`, depois de `JOB_FIM rc=0`,
  e manter só uma das cinco linhas da tabela 4.1. Se a corrida abortar, não há teste.
- Seção 3.8 (desvios): olhar `runs.json`, retomadas e versões do depósito.
- Depósito dos resultados (DOI) e duas cópias dos stores com manifesto sha256.
- Discussion (seção 6): vazia de propósito.
- Highlights, keywords, figura (se o venue pedir), LaTeX.
- `PROVENANCE.json` + `tools/provenance.py --check` e extensão de `paper/claims_check.py` para este diretório.
- `check_numbers.py` passa a falhar quando entrarem resultados: na hora do preenchimento, trocar a proibição por
  conferência contra `analysis.json`.

## Lacunas conhecidas

- **Trabalhos relacionados curtos.** Não houve varredura sistemática (Lune/alphaXiv não estavam disponíveis nesta
  execução; a conferência foi por Crossref, arXiv, Zenodo e PyPI). Faltam: comparações de sistemas de memória sob um
  mesmo protocolo (2025–2026), armazenamento bruto contra extração, e testes de equivalência em avaliação de IR.
- LongMemEval: venue ICLR copiado da lista do manuscrito anterior, não reconferido. LoCoMo citado pela versão arXiv.
- Packer e Rasmussen: conferidos título e autores; a frase sobre o conteúdo vem do título e do que o manuscrito
  anterior dizia, não de releitura do texto.
- O estudo BEAM («nox-mem foi melhor com um documento por turno») é citado como está no protocolo, sem DOI no texto.
  Há nota publicada sobre unidade de ingestão (doi …25206370): conferir se é a citação certa.
- A frase «o pacote foi mudado depois, num diagnóstico feito nas mesmas queries» vem das lições (E5) e da carta ao
  editor anterior; conferir a versão citada se o texto ganhar número de versão.
- `avoid-ai-writing`: aplicado o contrato do skill e o detector; o catálogo `patterns.md` não foi lido inteiro.

## G2 (estado)

| Item | Estado |
|---|---|
| Tabela afirmação → fonte → braço → versão | parcial, abaixo; refazer depois dos resultados |
| PRE/POST; «pre-specified» só com DOI anterior | tabela na seção 4; o título diz «deposited protocol» |
| Auditoria adversarial por quem não escreveu | **não feita** |
| Referências em Crossref/Anthology | feito para DOIs; arXiv para os demais (ver `references.md`) |
| Declarações de IA e conflito | rascunho; confirmar itens 3 e 4 |
| Data availability com links | protocolo ok; depósito de resultados não existe |
| `provenance.py`, `claims_check.py` | não rodados para este diretório |
| `avoid-ai-writing` e vozes depois do texto fechado | refazer no texto final |

| Afirmação (título e abstract) | Fonte | Braço | Versão |
|---|---|---|---|
| «deposited protocol», antes de qualquer histórico retido | DOI …25814838; `docs/HANDOFF.md` (30/12, conferência 01:43:04Z, lançamento 01:47:37Z) | todos | v1.0 |
| 649 históricos, 50 clusters, um documento por turno | `PROTOCOL.md` §2; `manifest.json` | N, M0, B | revisão `dac5304b` |
| Mesmo modelo e dimensão, task settings diferentes | `PROTOCOL.md` §3; `PILOT.md` | N, M0 | 3.11.6; 2.2.1 |
| Margem 0,05, TOST, bootstrap por cluster | `PROTOCOL.md` §5; `analyse.py` | N, M0 | v1.0 |
| MN uma vez, 200 | `PROTOCOL.md` §2, §3 | MN | 2.2.1 |
| Autor desenvolve; unidade de origem favorável | `PROTOCOL.md` §0, §2 | — | — |
