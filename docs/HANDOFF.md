## ▶ Sexta 01/01/2027, ~15h30 BRT — corrida v3 COMPLETA e analisada — COMEÇAR AQUI

- `JOB_FIM rc=0` às 2027-01-01T18:14:52Z, 2147/2147 unidades, 0 falhas, US$ 65,34. Scorer e analisador congelados.
- **Confirmatório:** N 0,6322 × M0 0,6028; M0 − N −0,0293, IC90 [−0,0418; −0,0167] dentro de ±0,05 ⇒ **equivalente**
  (a leitura pré-escrita não afirma direção, embora o IC95 [−0,0440; −0,0141] não inclua zero). Recalculado por fora.
- **Descritivo:** B (BM25) 0,5682; N − B +0,064, M0 − B +0,035. **Exploratório:** MN 0,5456; MN − N −0,090 (200).
- Saídas: `~/memory-compare-v3-evidence/results/`; VPS `/root/v3/runs/full*`; arquivo em
  `~/Backups/memory-compare-v3-lastro/` (conferir sha256 contra o da VPS).
- **Falta:** preencher o manuscrito (PR #842), depositar as saídas (§9; Publish é do Toto), G2, TMLR (a confirmar).

## ▶ Quarta 30/12, ~22h45 BRT — protocolo v3 PUBLICADO; corrida NO AR desde 22h47

- **Depósito:** doi 10.5281/zenodo.25814838 (protocolo, código, manifesto; texto CC BY 4.0, código MIT). Conferido em
  2026-12-31T01:43:04Z (30/12 22h43 BRT): DOI resolve, 23 arquivos públicos com o mesmo sha256 dos locais, antes de
  qualquer histórico retido. `paper/publication/zenodo-protocol-v3/DEPOSIT.json` é o que o driver exige.
- **Desenho final:** 649 históricos retidos; um teste (nox-mem × Mem0 sem extração, margem 0,05); Mem0 com extração
  (`gpt-5.4-mini`, 200) e BM25 descritivos. Teto US$ 130 com `--prior-usd 1.63`; projeção ~US$ 63 e ~37 h.
- **Corrida:** VPS de Pesquisa, `/root/v3/runs/full`, lançada em 2026-12-31T01:47:37Z (crédito, cota e termos: ok do
  Toto). Acompanhar, retomar (as chaves vão do Mac por stdin; nada reinicia sozinho) e encerrar:
  `eval/memory-compare-v3/RUNBOOK.md`. Prova pós-publicação em `~/memory-compare-v3-evidence/` e `/root/v3/`.
  Terminou com `JOB_FIM rc=0` → score, análise, duas cópias dos stores, manuscrito + G2.
- **Manuscrito:** rascunho sem resultados e carta de resposta no PR #842 (rascunho), em
  `paper/publication/v3-manuscript/`; ler `OPEN.md`. Carta de rejeição íntegra em `~/Backups/paper1-ipm-revision-2026-11-29/`
  (não vai ao repo). Destino sugerido: TMLR, decisão do Toto.
- **F0:** censo lote 3 ~03/01; lote 4 entre 04/01 11h34 e 10/01.

## ▶ Terça 29/12, ~11h10 BRT — censo do F0 rodado, #777 mergeado

- **Censo do F0:** o Toto rodou o lote (1+2) em 29/12; estado gravado às 11h03 e cópia idêntica em `~/Backups/`.
  Próximos: lote 3 ~03/01; lote 4 entre 04/01 11h34 e 10/01. O prazo de 06/01 deixou de valer.
- **#777 mergeado** (`33cedd5a`, versão reenviada em 02/12 e rejeitada em 27/12). Tags
  `paper1-ipm-resubmission-2026-12-02` e `paper1-ipm-revision-final`; a branch remota foi mantida (o envio a cita).
- **nox-workspace#90 no ar** (29/12 11h07, `29357da7`): moldura conferida nos 7 briefs. **#836 mergeado.**
- **Protocolo v3 → rascunho v1** (Codex e Kimi devolveram o v0): um teste confirmatório (nox-mem × Mem0 sem extração) e
  Mem0 nativo exploratório em 200. Próximo: script do manifesto de exclusão, piloto, scorer/analisador na `main`,
  depósito. Margem 0,05 aprovada pelo Toto (29/12). O texto do v0 abaixo está superado.

## ▶ Segunda 28/12, ~22h30 BRT — protocolo v3 desenhado (RASCUNHO; nada rodou)

**Desenho fechado pelo Toto:** MemBench (versão curta 0-10k, 1a pessoa, 7 categorias factuais), pacote nox-mem 3.11.6 × Mem0.
Mem0 sem extração em todos os ~649 históricos (equivalência, margem 0,05); Mem0 com extração em 200 sorteados (só diferença);
painel de LLMs só se o com-extração sair pior. ~US$ 100, teto US$ 130. Sem quarto braço (o
Mem0 com embedder próprio; em 30/12 o Toto acrescentou o braço B, BM25 puro, só descritivo), sem segundo dataset, sem email aos
autores. Rascunho: `eval/memory-compare-v3/PROTOCOL.md` (+ `dev-inspected.json`, itens fora do teste). Os dois commitados em 29/12.

**Próximos passos:** (1) Toto decide se Codex e Kimi contestam o rascunho; (2) piloto em 5 históricos de dev (~US$ 2);
(3) gate dos índices e código na `main`; (4) depósito do protocolo no Zenodo (Publish é do Toto); só então pontuar.
Depois: reescrita do manuscrito + carta de resposta + G2.

**Toto, 28/12 22h30: «deixa as pendências pra amanhã e fazemos tudo na paralela».** Em 29/12, abrir as frentes juntas:
a sessão toca o protocolo (vozes, se ele pedir; piloto; gate dos índices) enquanto o Toto roda o censo do F0 no Terminal.app
e tira o #90 de rascunho e mergeia; depois a sessão faz o deploy do #90 e o envio dos commits e scripts.

**Pendências fora do protocolo:** censo do F0 NÃO rodou (prazo-limite qua 06/01, ~2 h do Toto); nox-workspace#90 em rascunho
(Toto mergeia, sessão faz o deploy); memoria-nox#836 (scripts do depósito) aberto, merge do Toto; `main` local com 2 commits
sem push (`0ac68f45`, `2bf6e1b9`). Antes do pull depois do #836: apagar as cópias untracked dos 5 scripts no clone principal.

## ▶ Segunda 28/12, ~22h BRT — lastro RC5 PUBLICADO no Zenodo (Paper 1 rejeitado no IP&M em 27/12)

- **Público:** doi 10.5281/zenodo.25685603 (13 arquivos, CC BY-NC 4.0). **Restrito:** doi 10.5281/zenodo.25685802
  (22 arquivos, acesso a pedido; o Toto aprova cada um). Conferidos por md5 depois de publicados.
- O restrito leva `mac-origin-ncore` (lista de permitidos); o `mac-origin` original tinha material privado e fica só nos
  backups. **Regra:** nunca depositar pacote «de trabalho» inteiro; varrer o conteúdo de todo arquivo antes.
- Rejeição: erros e gates em `docs/LICOES-IPM-2026-12-27.md`.
- **Próximo (não iniciado):** protocolo v3 (BEAM 100K, Mem0 × nox-mem, painel de famílias), depositado antes de rodar
  (perguntar se Codex e Kimi contestam); depois reescrita + carta de resposta + G2.

## ▶ AGENDA VIGENTE (atualizada 23/12) — começar aqui

**Estado (19/12):** nada rodando além de três jobs launchd no Mac (`com.toto.memory-utility.f0-calendar`,
`com.toto.memory-utility.vshadow`, `com.toto.nox-mem.verifica-lastro`; os três saíram 0 em 19/12). PRs abertos de
propósito: memoria-nox#777 (Paper 1, rascunho, NÃO mergear), nox-workspace#89 e nox-mem#83 (conserto do `access_count`,
rascunho; o #89 já traz o script de reconstrução; deploy/publish só depois da janela do F0).

**Agenda (o que vem, em ordem):**
1. **Censo do F0: o lote 1 NÃO rodou em 20/12** (conferido em 25/12: `~/memory-utility-data/census/` não existe). As
   extrações do launchd de 20/12 rodaram (`health: pass`). Plano (Toto, 25/12): **seg 28/12, tudo junto** — um lote só do censo, juntando o 1 e o 2
   (Toto, ~2 h, divisível; comando e passo a passo em `~/memory-utility-data/STAGE0-OWNER.md`, seção do censo; rodar no
   Terminal.app, fora do Claude Code). **Prazo-limite: qua 06/01**, o 25º dia das sessões de 13/12. Lembrar o Toto
   ANTES de cada lote.
   No mesmo dia 28/12: o Toto tira o nox-workspace#90 de rascunho e mergeia; a sessão faz o deploy (roteiro no topo
   do HANDOFF da infra). O V-shadow fecha antes, em 27/12 21h10 BRT.
2. 27/12 e 03/01 — extrações do launchd (conferir os recibos em `~/memory-utility-data/runs/`) e o lote 3 por volta de
   03/01; o lote 4 fica entre 04/01 11h34 BRT e 10/01; 28/12 o observador V-shadow encerra sozinho. **Depois de 28/12 00:10 UTC:**
   deploy do nox-workspace#90 (moldura «dados, não instruções» no brief; decisão do Toto em 23/12), com o roteiro no
   HANDOFF da infra.
3. 04/01 ≥ 14:34 UTC — extração de fechamento + decisão automática de extensão (mínimo de 08/11 só com sessões L5/pré-braço,
   #828); lote 4 do censo até 10/01; depois `census_export.py close`.
4. **11/01 — leitura do F0** (limit 10 sim/não; prioridade do laboratório U).
5. **Depois de 17/01**, nesta ordem (nenhuma chamada ao Gemini da régua v4 antes de 2027-01-17 14:34 UTC):
   1. régua v4 (#830): fixar a cópia congelada (o `daily-main` mais novo) ANTES do passo 3, porque o protocolo dela diz
      que a cópia carrega o histórico de acessos inflado; o diagnóstico pode rodar depois, sobre essa cópia;
   2. deploy do nox-workspace#89 + publish do nox-mem#83 (caso `answer` incluído em 19/12);
   3. reconstrução do histórico de acessos pela telemetria (decisão do Toto, 19/12): `rebuild-access-from-telemetry.mjs`,
      dry-run e depois `--executar --op-audit`; roteiro no corpo do #89;
   4. faixa core, no mesmo comando do passo 3 (D81, Toto 19/12: opção B): `--rebaixar-core --workspace …` (`d4449a1f`);
      dry-run de 19/12 em produção: saem 3.389 dos 3.420, 2.782 voltam a decair. **A avaliação de faixas roda toda
      segunda** (fase 5 do `nightly-maintenance.sh`): na 1ª segunda depois do deploy ela manda 8.450 `working` para
      `peripheral` e 62 decisões para a revisão semanal do Nox. Toto 19/12: deixar rodar; e o `evaluateTiers` agora
      devolve a retenção ao rebaixar `core` (#89 `0bd6a1ad`, #83 `cfa9582`).
   5. `session-distill` (decisão do Toto, 23/12): passar pelo filtro de segredos (`redact()`), registrar a origem de
      cada item (usuário, agente, conteúdo externo) e descartar instrução vinda de conteúdo externo. Origem: auditoria
      de injeção via memória de 23/12, no repo da infra.
6. 18/05/2027 — releitura pré-registrada do Paper A (lastro em cópia única na VPS de Pesquisa).

---

## ▶ Sábado 19/12, ~13h BRT — faixa `core`: opção B decidida e implementada; a avaliação de faixas RODA

- **D81** (Toto, opção «B: regra do código»): na reconstrução, cada `core` com < 5 acessos reais e nenhum em 60 dias vai
  para `working` e recebe de volta a retenção da ingestão (override do arquivo, senão tabela por tipo; `distilled`
  segue NULL). `--rebaixar-core` no script do #89 (`d4449a1f`, 4 testes, 5 mutações). Dry-run só leitura em produção
  para 17/01: saem 3.389 dos 3.420, 2.782 voltam a decair, 36 pegam override, 1.928 sem arquivo de origem no disco.
  nox-mem decision `core-band-after-access-rebuild` (v2).
- 🔴 **Correção:** eu disse que a avaliação de faixas estava desligada; desligado está só o job do gateway. A fase 5 do
  `nightly-maintenance.sh` roda `nox-mem tiers evaluate` toda segunda. Na 1ª segunda depois do deploy: 8.450 `working`
  → `peripheral` (sem efeito no ranking) e 62 decisões na revisão semanal do Nox (hoje 7). **Toto ~13h05: a fase 5
  segue rodando; a assimetria foi consertada** (o `evaluateTiers` devolve a retenção ao rebaixar `core`): #89
  `0bd6a1ad` (1.840 testes, 0 falhas) e #83 `cfa9582` (713 testes, 0 falhas), com testes de mutação.
- **Documentado:** incidente do `access_count` inflado no `docs/INCIDENTS.md` (faltava); D81 com a correção; corpo do
  #89 (seção «Core band», correção e roteiro). Pacote `nox-mem-3.11.3-….tgz` da raiz apagado (shasum igual ao do npm).
- **Em aberto, sem dono:** passo concreto da medição antes/depois na régua v4 (o roteiro só diz «medir»); notas de
  versão do pacote para quem tem o histórico inflado (o pacote não traz migração; anotado no corpo do #83); os órfãos de arquivo apagado
  (1.928 só entre os `core`; total não medido).

## ▶ Sábado 19/12, ~12h20 BRT — faxina dos documentos (a agenda do topo segue valendo)

- **CLAUDE.md 28 → 11 KB** (`a07c4ed4`): regras 1–13 em versão curta; o texto inteiro das regras 6–13 foi para
  `docs/REGRAS-CRITICAS.md` sem edição; o arquivo antigo, verbatim, em `docs/_archive/CLAUDE-md-2026-12-19.md`. Saíram o
  resumo de 24/05 (uma das lições contradizia a regra atual de worktree), o status A2 de maio e as contagens de setembro.
  Piloto de regressão (`~/Claude/scripts/claude-md-piloto.sh`, 8 cenários × 3): PASSOU; cenários em
  `tools/claude-md-piloto/cenarios.tsv` (`65f62565`).
- **HANDOFF:** agenda no topo; entradas de 05–12/12 em `handoffs/_archive/HANDOFF-2026-12-05-a-2026-12-12.md` (`4369e71d`).
- **`docs/DOCS.md`** reescrito (estava parado em 18/05); README com VISION v16 e a nota de 14/12; `BLOCKED.md` da raiz
  arquivado (`5d04a468`). **DECISIONS:** D79 (lastros de dezembro em cópia única) e D80 (reconstrução do histórico de
  acessos), mais um mapa no cabeçalho (`99eed276`).
- **ROADMAP:** estado de cada item em 19/12 no início da §4, sem reordenar. A fila venceu em 30/11: **a v8 é decisão do
  Toto**. Sem dono visível: leitura do shadow do C2 (A6), onboarding observado (B1), npm × produção (B6), lançamento (B8).

## ▶ Sábado 19/12, ~12h BRT — histórico do access_count: RECONSTRUIR pela telemetria (decisão do Toto); script no #89

- **Decisão** (Toto, 19/12 ~11:50 BRT: «não é melhor fazer o item 2 ao invés do 1?», «sim, registra e escreve o script de
  reconstrução»; nox-mem decision `access-count-history-rebuild-from-telemetry`): no deploy do #89, o histórico é
  reconstruído, não zerado nem mantido. Medido em 19/12 (só leitura, banco vivo): 256.987 acessos acumulados contra 722
  de 125 buscas reais desde 14/10 02:39:47 UTC (1ª linha com `requesting_agent` rotulado), em 460 chunks; com o inflado,
  nenhum dos 20 chunks de maior saliência continua no top 20 depois de qualquer correção (proxy do brief).
- **Script** `tools/nox-mem/rebuild-access-from-telemetry.mjs` (nox-workspace#89 `2b1cab2a`): dry-run por padrão;
  `--executar` numa transação IMMEDIATE conferida antes do COMMIT; recusa (exit 4) rótulo ausente depois do corte;
  `--op-audit` recusa (exit 3) dist sem o conserto. 7 testes + 4 mutações; suíte do fork 1.833/1.822/0/11.
- **Ensaio** na cópia do `daily-main` de 19/12 03:00 UTC (sha256 `f1092b3b…`, apagada depois): dry-run não mudou o arquivo;
  plano 124 buscas, 683 acessos em 425 chunks (25 ids já não existem) contra 256.927; `--executar` 1,0 s, 2ª rodada
  idêntica, `quick_check` ok.
- **Fora:** faixa/retention dos 3.420 `core` (promovidos por access ≥ 10; `retention_days` NULL em 3.187; só 125 com
  busca real; job de faixas do agendador do gateway desligado desde ~01/11). Decisão separada, não tomada.
- **Exposição declarada (F0):** ao medir isso, vi contagens TOTAIS de buscas reais na telemetria, sem braço nem sessão:
  MCP 87–88 desde 14/10, 9 buscas reais em dezembro, a última em 14/12 16:58 UTC (cópia de 19/12 03:00). Não é agregado
  registrado da leitura (§ «Before any result»: taxas, níveis, classes de exposição, rótulos do censo), mas é parente do
  desfecho: fica declarado aqui. Nenhuma outra consulta à telemetria de dezembro até a leitura de 11/01.

## ▶ Sábado 19/12, ~11h20 BRT — caso `answer` do access_count fechado nos dois PRs (a agenda do topo segue valendo)

- **O que era:** o `answer` pede `topK*2` ao `searchHybrid` e fica com `topK`; a metade cortada ganhava `access_count`
  +1 sem chegar à resposta. Agora busca com `SearchCaller.deferAccess` (o `searchHybrid` não grava acesso, mas mantém o
  rótulo `answer:` na telemetria; `trackAccess=false` rotularia `probe:`) e conta uma vez cada chunk entregue
  (`recordAccessForIds`). Com busca injetada (testes), o acesso só vai a um recorder injetado.
- **Onde:** nox-workspace#89 `190683be` (1.826 testes, 1.815 passam, 0 falham, 11 pulados; guarda do banco do repo ok)
  e nox-mem#83 `a932b77` (711/707/0/4; CHANGELOG em Unreleased). CI verde nos dois. Mutação: comportamento antigo,
  `trackAccess=false` no lugar de `deferAccess` e recorder removido reprovam.
- **Continua fora:** `top_chunk_ids` da telemetria do `answer` lista os `topK*2`, não os `topK` usados (anotado nos PRs).
- Os dois seguem em rascunho; deploy/publish só depois de 17/01 (item 5 da agenda, agora sem o caso `answer`).

## ▶ Terça 15/12, ~16h BRT — dois guardas consertados (a agenda do topo segue valendo)

- **Lastro do Paper 1, cópia local:** `~/Backups/memoria-nox-lastro-2026-09-12/` estava VAZIA desde a troca de Mac (~15/11;
  diretório recriado 17/11) e o `verifica-backup-lastro` saía 1 todo dia, 29 dias sem ninguém ver. Toto (15/12): restaurar.
  Restaurado da origem no repo com `backup-lastro.sh` (12/12, 506,4 MB, sha256 conferido no destino); launchd disparado
  à mão: exit 0, perdidos 0, remota 14/14. Não confundir com os lastros dos estudos de dezembro (cópia única na VPS, 14/12).
- **Perf Nightly (15/12 03:01 UTC vermelho):** `ls-remote` falhou passageiro no runner, lido como «branch não existe» ⇒
  orphan ⇒ push recusado. #835 (`f39d73ca`): só exit 2 = ausente; outros códigos 3 tentativas e falha alta. Rodada manual
  verde, linha de 15/12 entrou no `benchmark-history`.

## ▶ FIM DE SEGUNDA 14/12, ~22h BRT

(Estado e agenda daqui subiram para o topo em 19/12.)

**Feito hoje (14/12), além das entradas abaixo:**
- Nota técnica PUBLICADA (doi:10.5281/zenodo.25206370) + card labf.bio (site-labf#88).
- Helper das vozes envia `reasoning_effort` a DeepSeek e Grok (Claude#223); default das duas APIs já era `high`; DeepSeek
  é voz LEVE (memória `feedback_deepseek_is_a_light_voice`); em revisão importante, `--effort max`.
- Faxina: HANDOFF compactado (histórico em `handoffs/_archive/HANDOFF-until-2026-12-04.md`, 4 nomes de host redigidos),
  CLAUDE.md com estado de dezembro (#833/#834 — o #833 entrou com `proveniencia` vermelho e foi consertado no #834).
- Lastros dos papers: cópia ÚNICA na VPS de Pesquisa (decisão do Toto); Mac −46 GB. VPS de Pesquisa: −14 GB depois de
  conferir por sha256 que o lastro do BEAM contém os 135.406 arquivos (77% → 74%); relatório privado
  `~/Backups/disco-pesquisa-2026-12-14/REPORT.md`. Não existe `daily-main` na VPS de Pesquisa: os bancos em
  `/root/diag-notas` e `/root/frente-b` são as cópias congeladas disponíveis — não apagar.

## ▶ Segunda 14/12, ~21h10 BRT — card no ar; régua v4 virou diagnóstico CONGELADO; access_count em PR

- **Card labf.bio** da nota da unidade de ingestão mergeado (site-labf#88, `f5c79bee`), preview aprovado pelo Toto.
- **Régua v4 → diagnóstico de engenharia v1.1 CONGELADO** (#830 `84aa2e36`, Toto 21:02): fatorial pool denso × saliência,
  360 itens, só descritivo (sem adoção), auditoria piloto ≥ 90% por estrato; **nenhuma chamada ao provider antes de
  2027-01-17 14:34 UTC** (cota compartilhada com o F0). Vozes: Codex/Kimi redesenhar o v0; Grok congelar após mudanças
  no v1 (`~/Backups/vozes-regua-v4-2026-12-14/`). Limit 10 é decidido pelo F0.
- **access_count:** nox-workspace#89 (rascunho, `tune(search):`): conta só ids devolvidos, uma vez; eval e dedup não contam.
  Deploy só depois da janela do F0; zerar histórico = decisão pendente do Toto. Pacote npm tem o mesmo bug (pendente).
- **Vozes:** helper passou a enviar `reasoning_effort` ao DeepSeek e ao Grok (Claude#223); recibo traz requested/sent.
- **Próximo do Toto:** censo do F0, 1º lote dom 20/12 (~1 h).

## ▶ Segunda 14/12, ~16h55 BRT — nota da unidade de ingestão PUBLICADA no Zenodo (doi:10.5281/zenodo.25206370)

- Publicada pelo Toto em 14/12; concept doi:10.5281/zenodo.25206369; md5 dos 4 arquivos do registro = build local.
- Vozes: Grok 2 rodadas, Kimi 2, DeepSeek 2 (todas «publicar» na última). DeepSeek registrado como voz leve (memória).
- **Próximo:** card da nota no labf.bio (preview antes do merge). Em curso: régua v4 → diagnóstico enxuto (#830) +
  conserto do access_count em PR separado (deploy só depois da janela do F0); effort do DeepSeek no helper das vozes.

## ▶ Segunda 14/12, ~16h30 BRT — nota da unidade de ingestão: RASCUNHO no Zenodo, DOI reservado 10.5281/zenodo.25206370

- Toto, 14/12 15:14 BRT: «sim vamos assim!» (passe rápido do Grok, depois o depósito pelo caminho da nota #723).
- Grok rodada 2: 12 de 13 achados resolvidos; N1 (128/500 falhas técnicas, −0.2198 em todas as 500), N2 (−0.0037 e
  +0.0305 são contrastes distintos), N3 (+0.0365 não é mudança de fusão) e o #13 (8 claims novas + `line` em toda claim)
  aplicados em `0bfb3c2a`. #829 mergeado (squash `3515be24`); script de depósito e descrição #831 (squash `90622b6e`).
- **Rascunho 25206370**, doi:10.5281/zenodo.25206370, data 2026-12-14, software link `90622b6e`, título «Ingestion unit and
  search settings in three retrieval studies of one memory system». `--readback` sem divergência; SHA256SUMS confere; os
  45 arquivos do zip são idênticos a `90622b6e`. **NÃO publicado**: publicar é do Toto (o script recusa, como nas notas
  anteriores). Depois de publicar: concept DOI no README (`note-ingestion-unit/`), aqui e no card do labf.bio (preview antes do merge).
- Status do rascunho no README: #832.

## ▶ Segunda 14/12, ~14h20 BRT — lastros dos papers: CÓPIA ÚNICA na VPS de Pesquisa (decisão do Toto)

- Toto, 14/12 14:09 BRT: «pode deixar copia unica na vps». Apagados do Mac (46 GB): `~/Backups/memoria-nox-lme-s-full-2026-12-08`,
  `memoria-nox-leg-ablation-2026-12-09`, `memoria-nox-confirm-beam-2026-12-11`, `paper-a-snapshot-2026-11-04`.
- Antes de apagar: sha256 de todos os 67 arquivos de dados igual nas duas pontas (0 divergentes); os 9 arquivos só do Mac
  (scripts/recibos de cópia) levados à VPS e conferidos; nenhum job da VPS poda essas pastas.
- **Cópia única agora:** VPS de Pesquisa, `/var/backups/nox-mem/{lme-s-full-2026-12-08,leg-ablation-2026-12-09,confirm-beam-full-2026-12-11}`
  e `/root/backups/mac-lab-2026-11-15/Backups/paper-a-snapshot-2026-11-04/` (este sustenta a releitura do Paper A em
  18/05/2027). Nunca apagar nem mover sem nova cópia conferida. Os `copy_verify.sh` do repo apontam para o caminho do Mac que não existe mais.

## ▶ Segunda 14/12, ~08h45 BRT — stage 0 PASSOU; comparador re-extraído (F4-v4)

- **Stage 0:** 7/7 pass (item 6 na rodada 2, 19/20, 11:33 UTC). Caminho: item 6 falhou 1/20 (F4-v2) e 2/20 (F4-v3,
  dono só contou Edit/Write/Agent) → decisão do Toto «B» (00:30 de 14/12) → **Emenda 2** (#825 `00e017df`): decisão
  índice principal = 1º Edit/Write/Agent; a ampla vira sensibilidade; protocolo **v2.3** recongelado; vozes
  Codex+Kimi+Grok aprovaram com mudanças (`~/Backups/prereg-memory-utility-2026-12-13/voices-emenda2/`).
- **F4-v4 do comparador:** 880 registros, sha256 `b32b4aca…`, cópia verificada (14/12 ~11:40 UTC). Sem agregados lidos.
- **No ar:** braço limit 5×10 no shim (Claude#221, desde 13/12 23:59 UTC); observador V-shadow (launchd, até 28/12).
- **Em curso:** agente `f0-agenda` agenda as corridas do calendário (20/12, 27/12, 03/01, 04/01 ≥ 14:34 UTC, extensão
  se §3 mandar). Censo do dono: lotes semanais (~1 h) a partir de ~20/12, último até 10/01. Leitura: 2027-01-11.

## ▶ Domingo 13/12, ~15h40 BRT — protocolo F0 + V-shadow CONGELADO; stage 0 em preparo

- **Protocolo** `eval/memory-utility/PROTOCOL.md` v2.2 CONGELADO 15:38 BRT («Ok pode seguir»), #817 `386dc14a`; 3 rodadas
  Codex+Kimi+Grok (pareceres em `~/Backups/prereg-memory-utility-2026-12-13/voices-v1|v2|v21/`). F0 = uso real só
  após o T2 religado (exposição por sessão no cliente), censo de necessidade (dono rotula, só contagens), MCP limit 5×10
  por sessão; V-shadow = observador só leitura do brief. Decisões: F7 não, F8 fora, F4 com trava, lista Bash mantida.
- **Correção de data:** o T2 sumiu do cliente em **17/11 14:24 UTC**; a leitura de 15/11 (2/38) TINHA o T2 (INCIDENTS
  `52ca5370`). Sem T2: dono 1/88 sessões, workers 0/334.
- **F4:** F4-v1 extraída sob trava (880 registros, sem agregados) e anulada pela correção de 2 bugs do extrator (rodada
  3); F4-v2 registrada por hash e roda DEPOIS do stage 0, às cegas. Cada dia após ~17/12 perde ~1 dia de comparador.
- **Em curso:** agente `stage0-f0` roda as checagens automáticas do stage 0 e prepara as 2 telas de rótulo do dono
  (20 sessões de estrato + 20 de decisão índice, ≥ 19/20), a rodar no Terminal do Toto, fora do Claude Code;
  instruções em `~/memory-utility-data/STAGE0-OWNER.md`. Leitura principal: 2027-01-11.

## ▶ Domingo 13/12, ~12h30 BRT — frente B fechada, T2 religado, frente A reorganizada

- **T2 do MCP religado em produção** (nox-workspace#88, deploy 14:34 UTC, INCIDENTS `16bb900a`): tinha sumido entre
  13 e 22/11 (rebuild do dist a partir do src) e o shim servia `initialize` de cache de 25/11. A leitura de uso real
  de 15/11 (2/38) não é medida limpa do T2.
- **Checagens:** `access_count` sobe para todo candidato das duas pernas ANTES da fusão (top 1% = 53,5% dos acessos);
  frescor/deletes OK no fork. Correção = `tune(search):` medida antes.
- **Frente B** (#818, `6dae01bb`, exploratório n=57): MCP `limit` 5 → 10 entrega a evidência em 29 → 44 de 56;
  saliência `shadow` +0,03 nDCG com limit 5; pool denso maior +0,036; mortos: k=10, só densa, FTS fundo, janelas
  com 24k. Candidatos a confirmar: limit 10, pool denso, saliência corrigida.
- **Frente A:** vozes (Codex, Kimi, Grok) não congelam o v1 (contrastes prometem mais do que medem; juiz; vazamento;
  tamanho; privacidade do harness; brief sem regra). Toto 12:24 «concordo coma reorganizacao»: v2 = **F0** (uso real
  só após o T2 religado, exposição verificada por sessão, censo de necessidade, MCP limit 5×10 randomizado por sessão)
  + **V em sombra**; laboratório **U** vira notas para protocolo futuro, depois do censo. Agente `frente-a-v2`
  reescreve o #817; depois, rodada 2 das mesmas vozes.

## ▶ Domingo 13/12, ~11h BRT — diagnóstico de notas, 3 vozes sobre ganhos, frentes A e B em paralelo

- **Diagnóstico** (#816, `97b59f9e`, `audits/2026-12-13-notes-chunking-diagnostic.md`): o mecanismo do BEAM aparece só
  em PARTE nas notas (multi-item entregue 59% × item único 58%; falha onde o chunk também é longo: event logs 7/16).
  Corpus real: documentos pessoais + OCR 57% dos chunks (sem gold na régua v3), notas+entidades 11,7%. 6 de 11 falhas
  de ranking voltam com pool mais fundo. Chunker por estrutura para notas: não.
- **Vozes Codex + Kimi + Grok** («lanca os 2 + grok»; pareceres em `~/Backups/vozes-ganhos-noxmem-2026-12-13/`):
  as três dizem que o maior ganho é a memória CHEGAR À AÇÃO (agentes não buscam, brief 0/9.398), não o ranking. A
  entrega real do MCP é 5 resultados/24k (não 4k); testar janelas de evidência; chave de fusão por id antes do pool;
  régua v4 com gold por trecho, amostra independente, paráfrase, dev/confirmação. Achado de código: `recordAccess`
  conta acesso dos candidatos de cada perna ANTES da fusão (saliência ativa em produção).
- **Em curso (Toto 11:07 «faz o que sugeriu e comeca pela A e B em paralelo»):** `frente-a-protocolo` (protocolo v0
  do experimento de utilidade: braços sem memória / atual / busca forçada / evidência direta + brief on/off; só
  desenho, PR rascunho); `frente-b-replay` (replay exploratório na v3: censo de colisões, fatorial chave×k, entrega
  real do MCP + janelas, profundidade do pool); `checagens-rapidas` (só leitura: access_count pré-fusão, frescor e
  deletes fork×npm, `NOX_MEM_SCOPE` no Mac; relatório privado em `~/Backups/checagens-2026-12-13/`).

---

Entradas de 05/12 a 12/12: [`handoffs/_archive/HANDOFF-2026-12-05-a-2026-12-12.md`](../handoffs/_archive/HANDOFF-2026-12-05-a-2026-12-12.md).
Entradas até 2026-12-04 (inclusive): [`handoffs/_archive/HANDOFF-until-2026-12-04.md`](../handoffs/_archive/HANDOFF-until-2026-12-04.md).
