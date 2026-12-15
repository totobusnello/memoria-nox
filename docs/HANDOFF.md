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

## ▶ Sábado 12/12, ~13h BRT — confirmação BEAM FECHADA: C-k10 − B = +0,26 EC@4k; o ganho é da unidade de ingestão

- **Corrida completa** 11/12 10:54 → 23:07 BRT (`0fe5ac4e`, #813), todos os gates passaram, 1.443/1.443 pares,
  **US$ 22,14** de 35. Resultados (#814, `70bbb47a`): `eval/q4-comparison/confirm-beam/RESULTS.md`.
- **Primário (EC@4k, 83 conversas):** B 0,1431 × C-k10 0,4032; **C-k10 − B = +0,2601 [0,2407; 0,2797]** ⇒ C-k10 melhor e
  praticamente importante (limiar 0,03); sensibilidades e secundárias concordam.
- **Exploratório (sem regra de decisão):** C-default − C-k10 −0,0037 [−0,0087; 0,0014]; B-k10id − B +0,0305 [0,0230;
  0,0382]; C-dense − C-k10 −0,0297. ⇒ o ganho vem da **unidade** (arquivo por mensagem × por bloco), não dos switches
  de busca. Ganho concentrado em gold ≤ 2k chars (+0,2731); 2k–4k +0,0126; > 4k +0,0077.
- **Preservação §8:** Pesquisa `/var/backups/nox-mem/confirm-beam-full-2026-12-11/` (6 tar.zst + manifesto) e Mac
  `~/Backups/memoria-nox-confirm-beam-2026-12-11/` (8,3 GB, verificado por sha256, 0 divergentes).
- **Próximo (decisão do Toto):** os defaults de BUSCA do nox-mem não mudam por este resultado (k10/id dão ~+0,03 só em
  unidade grande). A alavanca é a granularidade da ingestão de conversas (chunk menor / arquivo por turno) — pede
  desenho e protocolo próprios antes de qualquer default novo (regra 5). Texto para a próxima revisão do Paper 1 pode
  citar o resultado como pré-registrado. README: #815.

## ▶ Sexta 11/12, ~10h30 BRT — confirmação BEAM: protocolo congelado, smoke passou, corrida completa sendo disparada

- **Protocolo** `eval/q4-comparison/confirm-beam/PROTOCOL.md` v2.1 CONGELADO 10/12 12:06 (#809), 3 rodadas Codex+Kimi
  (pareceres em `~/Backups/prereg-confirm-beam-2026-12-09/`). C-k10 (arquivo por mensagem + `NOX_RRF_K=10` +
  `NOX_FUSION_KEY=id`) × B (padrão 3.11.6, arquivo por bloco) em BEAM 100K/500K/1M; primária EC@4k (cobertura
  proporcional, mapa de origem); bootstrap por conversa estratificado por split; 3 braços exploratórios só-busca
  (C-dense, C-default, B-k10id); teto US$ 35.
- **Emenda 1** (10/12 14:28, #811): `missing_gold_field` exclui; conteúdo elegível = texto já redigido pelo
  `redact()` do pacote (o nox-mem redige 165 mensagens do BEAM), com gate de igualdade B×C.
- **Código + smoke** (#810, `89a9c584`): todos os gates passaram, US$ 1,51, nenhuma nota. Primário 83 conversas /
  1.443 perguntas (1M:22 removida pela auditoria; 41 `ambiguous_gold_id`). Projeção: **US$ 20,64, ~13 h, ~38 GB**.
  Grade de poder em `SMOKE.md` §9.
- **Em curso:** agente `beam-smoke-2` escreve `run_full` + análise (PR a mergear), depois dispara a corrida completa no
  tmux `beam` da Pesquisa a partir da `main`. Ao terminar: rodar a análise e levar o resultado ao Toto; se C-k10
  ganhar, mudar o default num 3.12 (regra 5: `tune(search):`).
  - 11/12 10:54 BRT: corrida completa disparada do merge `0fe5ac4e` (#813) em `/root/confirm-beam/full-0fe5ac4e/`
    (tmux `beam`, janela `full`; log `full.log`, estado em `out/progress.json`); gates pré-corrida todos verdes, ledger
    US$ 1,64 às 11:10, ~12 chamadas/s; ETA ~00h BRT de 12/12 (±1,5 h). Depois: `score_full.py` (recusa se faltar par).
- README atualizado com o resultado do LME_S e o 3.11.6 (#812).

## ▶ Quarta 09/12, ~23h BRT — estudo leg-ablation FECHADO (etapas 0, D e U1; emenda 1)

- **Resultado** (exploratório, só as 500 do LME_S, `eval/q4-comparison/leg-ablation/STAGE-D.md`): o nox-mem perde no
  LME_S por **unidade + fusão**, não pelas pernas. Perna densa sozinha +0,037 sobre o 3.11.3 (A0); RRF k=10 +0,032; FTS
  sem teto −0,037; dedupe e boosts 0. **U1-raw (densa exata sobre turnos) − M0-off = +0,002 n.d.**; U1-raw − M0 +0,037;
  U1-raw − L-raw +0,015 (turno ajuda a perna densa). Chave de fusão `source_file::50 chars` soma 2 termos de RRF quando
  junta chunks distintos (leitura de código, 118/130).
- **Achados de produto:** (1) vec0 recusa k > 4096 ⇒ busca com `limit` > 512 perde a perna densa EM SILÊNCIO (128 de 500
  stores U1; emenda 1, #806); (2) chave de fusão que funde chunks distintos; (3) híbrido < densa no LME_S.
- Gates: H0/T/paridade offline 500/500; U1 ingest 500/500 (US$ 11,80 no livro-caixa, teto 50); deriva 0 (cosseno 1,0);
  paridade U1-raw 372/372.
- **Próximo (decisão do Toto):** protocolo de CONFIRMAÇÃO (§10) em conversa inglesa independente — candidato: densa ou
  k=10 + conserto da chave de fusão + unidade por turno; e/ou consertar os achados (1) e (2) no nox-mem.
- Host de pesquisa: `/root/leg-ablation/` (restore ~81 GB + stores U1 ~14 GB; disco ~91%). Preservação §8 (2ª cópia de
  traces e stores) ainda não feita.

## ▶ Terça 08/12, ~16h BRT — estudo leg-ablation: protocolo v2.1 CONGELADO, etapa 0 feita, nox-mem 3.11.5 publicado, etapa D rodando

- **Protocolo** `eval/q4-comparison/leg-ablation/PROTOCOL.md` v2.1 congelado (#800, `ae3d7853`), 3 rodadas Codex+Kimi
  (pareceres em `~/Backups/prereg-leg-ablation-2026-12-08/`). Diagnóstico só nas 500 do LME_S; confirmação = outro protocolo.
- **Etapa 0** (#802, `STAGE0.md`): gates Restore, reprodução (2 alvos) e B-sess 500/500 passaram. Controle de 1ª ocorrência:
  M0 0,927 → 0,666 (1 turno sorteado) / 0,803 (mediana); nox 3.11.3 − M0 mediana +0,109. B-chunk − B-sess −0,022;
  3.11.3 − B-chunk +0,034. Leitura: a vantagem do Mem0 vem de ~10 turnos por sessão (achar o turno certo) ⇒ U1 é o teste.
- **nox-mem 3.11.5 = latest** (switches `NOX_FTS_CANDIDATES`, `NOX_DEDUP_SKIP`, `NOX_RRF_*`, `NOX_SEARCH_TRACE`; defaults =
  3.11.4), tarball `f46b012c`, tag `v3.11.5`.
- **Etapa D**: agente `etapaD-leg-ablation`, worktree `leg-ablation-stage-d`, host de pesquisa em `/root/leg-ablation/`
  (tmux `legD`; restore verificado em `/root/leg-ablation/restore/`). Para no smoke do U1 com projeção; a ingestão completa
  do U1 espera o Toto. Se a sessão cair: relançar a partir do PR/branch e do §3-§7 do protocolo.
- **Cópia do lastro LME_S para o Mac**: `nohup` (`~/Backups/memoria-nox-lme-s-full-2026-12-08/copy-verify.sh`, log ao lado,
  recibo em `recibos/`); com recibo 0 divergente ⇒ mergear #801.

## ▶ Terça 08/12, ~14h BRT — LME_S COMPLETO: Q1 = nox-mem 3.11.3 um pouco ABAIXO do Mem0 raw turns, abaixo da importância prática

- **Corrida completa** `FULL DONE 2026-12-08T08:07:24Z`, 500/500 válidas nos 6 braços, falha técnica 0, livro-caixa
  **US$ 25,36** (teto 30). Resultado em `eval/q4-comparison/lme-s/RESULTS.md` + `results/report.json`.
- **Q1** N-3.11.3 − Mem0 2.0.10 raw turns (`infer=False`, hybrid) = **−0,0150 [−0,0288; −0,0013]**: mais baixo, abaixo
  de 0,03. Hit@10/Recall@10 sem diferença (0,992 × 0,990): a diferença é a ORDEM dentro do top 10. Visão nativa inverte
  (+0,0115, n.d.). Todo braço devolve o haystack inteiro (mediana 48 sessões).
- Exploratórios: Q2 3.11.3 − 3.11.2 +0,032 (o conserto vale com distratores); Q3 M0 − M0-off **−0,034** (o BM25 do Mem0
  ATRAPALHA em turnos crus; no rc5 oracle ajudava +0,094); Q4 3.11.3 − N-core −0,002 n.d.; Q5 3.11.3 − B-sess +0,012
  n.d. (nox-mem não ganha da busca lexical simples por sessão); M0 − B-sess +0,027. Maior média: M0-off 0,961.
- **Preservação §6**: `/root/lme-s/preserve.py` (tmux `lme-s:preserve`) → `/var/backups/nox-mem/lme-s-full-2026-12-08/`
  (tar.zst por peça + `FILES-SHA256.tsv` + `MANIFESTO-LASTRO.json`); 2ª cópia em `~/Backups/` do Mac, hash no destino.
- **Paper 1**: texto candidato para a PRÓXIMA revisão em `paper/publication/ipm/next-revision-lme-s.md` (#777,
  `24d14862`); manuscrito intocado enquanto em revisão na IP&M.
- **3.11.4 em produção: nada a portar.** A linhagem do nox-workspace já trata `retention_days NULL` como nunca-decai
  (`salience.ts`), e os três chamadores (busca, brief, tier-manager) leem a coluna; 9.211 `distilled`, todos NULL.
- `docs-site/` alinhado à errata por agente (PR próprio).

## ▶ Segunda 07/12, ~13h50 BRT — corrida LME_S com laço de retomada; README, demo e nox-mem 3.11.4 alinhados à errata

- **Corrida completa** pausou duas vezes por 503 do Gemini no ingest do M0 (`f0866f91` dom 20:02Z, ~16 h parada;
  `37af7606` seg). Retomada às 16:49Z por `/root/lme-s/full-loop.sh` (tmux `lme-s:full`): refaz `full.sh` a cada
  `exit 5`, 15 min de espera, no máximo 6 vezes; qualquer outra saída para o laço. 334/500 e US$ 17,18 no livro-caixa
  às 16:49Z (projeção ~US$ 25,4, teto 30).
- **memoria-nox#798** (mergeado): README, diagrama, Mermaid, docs ligados e `CITATION.cff` seguem a errata v1.0.7 e o
  rc5; demo regravada no 3.11.3 (`assets/readme/demo/record.sh`). Revisão Codex + Grok aplicada. Imagem social nova
  (`357cfc09`), subida pelo Toto nos dois repos.
- **nox-mem 3.11.4 = latest** (nox-mem#76 saliência lê a tabela canônica de retenção: `distilled` nunca decai, `digest`
  180 d; #77 README do GitHub pela errata, `answer` é só Gemini; #79 hero "self-hosted"). VPS de produção NÃO
  atualizada: confirmar se o `nox-workspace` tem a mesma tabela duplicada antes de portar (pedir ok ao Toto).
- Fora: `docs-site/` (não publicado) ainda tem afirmações pré-errata.
- **Próximo:** acompanhar a corrida até `FULL DONE`; depois preservação da §6 e leitura.

## ▶ Sábado 05/12, ~18h20 BRT — SMOKE REAL PASSOU; CORRIDA COMPLETA RODANDO na Pesquisa (teto US$ 30, Toto)

- Smoke real (`/root/lme-s/w-smoke`, repo `dbc0f35d`): 78/78 válidos, 0 reconstrução, 0 retentativa. **G2 passa**
  (pacotes diferem só nos arquivos de busca; store igual; fixture 175 = 175). **G7 passa**: nox-mem e mem0 CORTAM em
  silêncio no limite (classe `truncate`); M0 = 181 de 246.595 turnos acima do limite (`countTokens`, 0 erro), sem
  decisão do dono. **G8 passa** 6/6 (OR do 3.11.3 achou 8 linhas, AND do 3.11.2 0; expansão 0 × 1 chamada).
  **G9**: US$ 26,56 (tabela × 1,3) cabe. Gasto: US$ 0,69 no livro-caixa (~US$ 0,58 real).
- ⚠️ Correção do registro de 14h45: «US$ 31,9 sobre as reservas estoura» somava as DUAS margens (×1,3 da projeção e
  ×1,2 da reserva). O livro-caixa da corrida completa deve chegar a ~US$ 25,2 (0,643 × 38,1 + 0,69), folga ~19%. O
  Toto decidiu manter **US$ 30** (18h12, «30 mesmo»); nenhuma emenda.
- RUNBOOK consertado (`4cf456b8`): `smoke_gates.py` não aceita `--ncore-python`; G2/G7/G8 refeitos sem ele.
- **Corrida completa** desde 21:14Z (`/root/lme-s/full.sh`, log `full.log`, tmux `lme-s` janela `full`, trabalho
  `/root/lme-s/w-full`, repo `4cf456b8`, mesmo livro-caixa do smoke). ~290 s/pergunta (M0 ingest ~175 s) ⇒ **~40 h**;
  disco ~185 MB/pergunta ⇒ ~92 GB de 158 livres. 1ª pergunta: 6/6 válidas. O script segue com `g7-units`, `export` e
  `scorer.py` → `w-full/report.json`.
- **Próximo:** acompanhar (pausa = `run` exit 5: rodar `full.sh` de novo retoma); ao fim, preservação da §6 e leitura.

## ▶ Sábado 05/12, ~15h20 BRT — §7 COMPLETO (#797): gates do smoke G2, G7, G8; pronto para o smoke na Pesquisa

- `eval/q4-comparison/lme-s/smoke_gates.py` (`g2`, `g7`, `g7-units`, `g8`), sondas `g7_probe.mjs`/`g7_probe_m0.py`,
  `--query` no driver nox (canário, nunca pontuado); `run_study.py --phase full` exige `--gates` do smoke e para em
  gate reprovado salvo `gates/owner-decisions.json`. **`RUNBOOK.md` = a sequência exata na Pesquisa.**
- Smoke com fakes (13 perguntas): G2 passa (exceções declaradas: `.package-lock.json` com nome da pasta; linha de
  `search_telemetry` no `sqlite_sequence`), G8 6/6, sondas G7 válidas. `countTokens` RESPONDE no
  `gemini-embedding-001` (grátis) ⇒ G7 por unidade conta tokens de verdade.
- 49.300 turnos do M0 (de 246.595) passam de 2.048 bytes: `g7-units --arms M0 --questions all` (~49 mil chamadas
  grátis) antes do `g7`. 110 testes passam com todos os ambientes.
- **Próximo:** smoke real na Pesquisa seguindo o RUNBOOK (instalar pacotes e venvs lá; chave do ambiente do Toto);
  depois o Toto lê os gates (G9: US$ 26,6 na base de tabela, 31,9 sobre as reservas).

## ▶ Sábado 05/12, ~14h45 BRT — §7 item 6a PRONTO (#796): orquestrador + teto com reserva

- `eval/q4-comparison/lme-s/run_study.py` (`init` = G0 + livro-caixa; `run` = ingest com 1 reconstrução no G3, G4 do
  store, até 3 tentativas 10 s/60 s/120 s em processo novo, G5 contra a origem do store, retomada; `export` = JSONL que
  o scorer aceita; `project` = G9). `ledger.py`/`ledger.mjs`: UM livro-caixa do 1º call do smoke ao fim (`init
  --ledger <o do smoke>` na corrida completa); reserva no `embed_content` dos dois SDKs e no `fetch` do nox-mem.
- Smoke REAL das 13 perguntas × 6 braços com fakes: 78/78 válidos, ~11 s/pergunta, G4 sem falso positivo. Achado:
  `mode=ro` em snapshot WAL deixa `-wal`/`-shm` ao lado (o driver nox recusa) ⇒ tudo lido com `immutable=1`.
- ⚠️ **Decisão do Toto no smoke (G9):** projeção a preço de tabela = **US$ 26,6** (cabe; bate com a §4); sobre as
  reservas (×1,2 nunca reconciliado, embedding não informa uso) = **US$ 31,9** (estoura). O código decide pela 1ª e
  grava as duas em `gates/G9-projection.json`.
- **Próximo:** 6b (G2 diff de pacote + reuso do store, G7 sondas de limite + medida por unidade, canários G8 no smoke).
  Depois smoke na Pesquisa.

## ▶ Sábado 05/12, ~14h05 BRT — §7 itens 4 e 5 PRONTOS (#795): drivers N-core e B-sess

- `eval/q4-comparison/lme-s/ncore_arm.py`: adaptador `adapters/nox_mem.py` (`hybrid`), um banco por pergunta. Ingest
  pelo `setup()` do próprio adaptador com o loader do LongMemEval TROCADO pela entrada cega (LoCoMo recusado, `oracle`
  nunca lido); G1/G3/G4; snapshot por checkpoint + backup. Search abre a cópia SEM `setup()` (que retomaria o ingest),
  `NOX_TOP_K_EXPAND = n_sessions`, pernas FTS e densa instrumentadas (o adaptador engole os dois erros), chave lida da
  linha (G5), G6. Testes: `LME_NCORE_PYTHON=<venv com google-generativeai 0.8.6 + sqlite-vec 0.1.9>` (16 passam).
- `bsess_arm.py`: stdlib, FTS5 em memória, snapshot por backup antes da busca; 9 testes rodam em qualquer lugar.
- Medido (só integridade, NENHUMA nota calculada): B-sess nas 500 perguntas = 500 válidas, perna `ok`, nenhuma sem
  token. N-core na 18bc8abd com fake: 43 sessões, `k_fetch` 43, 43 devolvidas; 86 mil chars embedados, 390 mil
  cortados pelo limite de 2.000 do adaptador (declarado na §3). O adaptador força `k_fetch` ≥ 10 (declarado no docstring).
- `testing/run_fake.py` agora instala o fake de cada SDK do Gemini presente e recusa rodar sem nenhum.
- **Próximo:** item 6 (orquestrador: tentativas, estados, G0–G9 como código, teto com reserva, fixture de troca no mapa
  do G5). Depois smoke na Pesquisa.

## ▶ Sábado 05/12, ~13h40 BRT — §7 item 3 PRONTO (#794): driver M0 / M0-off (Mem0 2.0.10, turnos crus)

- `eval/q4-comparison/lme-s/m0_arm.py` (ingest: collection por pergunta, `user_id` = store key, mapa externo
  UUID→turno, G1/G3/G4; search: uma busca por tentativa numa cópia, G6, pernas densa/léxica, sessão do payload; M0-off
  com patch OBSERVADO; `--query --explain` = canário BM25). Testes com google-genai falso: `LME_M0_PYTHON=<venv do
  rc5/requirements-rc5.txt>` (6 passam).
- Achados: mem0 abre Qdrant próprio em `~/.mem0` (paralelo colide) ⇒ `MEM0_DIR` por store/tentativa; cliente Qdrant vivo
  devolve vetor normalizado float32, store reaberto devolve o gravado ⇒ identidade SEMPRE de cópia reaberta; LLM
  OpenAI do mem0 exige chave mesmo com `infer=False` ⇒ chave placeholder + qualquer chamada aborta; fastembed baixa
  `Qdrant/bm25` do HF no 1º uso (a VPS precisa de rede).
- **Próximo:** item 4 (N-core, `NOX_HYBRID_DB_PATH`), item 5 (B-sess), item 6 (orquestrador: tentativas, estados,
  G0–G9, teto com reserva). Depois smoke na Pesquisa.

## ▶ Sábado 05/12, ~12h45 BRT — §7 item 2 PRONTO (#793): driver nox-mem (3.11.3 e 3.11.2)

- `eval/q4-comparison/lme-s/prepare_store.py` + `noxmem_arm.mjs` (ingest: G1/G3, snapshot por backup, identidade;
  search: uma `searchHybrid` por tentativa numa cópia, G6 na abertura e depois, pernas FTS/densa instrumentadas,
  G5 pelo `source_file`). Exit 0/3/4/2 = ok/reconstruir/falha técnica/abortar.
- Testes com Gemini FALSO (`testing/fake_gemini.mjs`, só por `node --import`), sem gasto: 40 passam com
  `LME_NOX_PKG_3113` / `LME_NOX_PKG_3112` apontando para pacotes instalados de verdade (o `--ignore-scripts` deixa o
  better-sqlite3 sem binário). Achado no teste: snapshot com `-wal` ao lado seria copiado sem o estado ⇒ driver recusa.
- **Próximo:** item 3 (driver M0: collection por pergunta, `user_id`, turnos, mapa externo, canário `explain`, M0-off),
  item 4 (N-core com `NOX_HYBRID_DB_PATH`), item 5 (B-sess), item 6 (orquestrador: tentativas, estados, G0–G9, teto com
  reserva). Depois smoke na Pesquisa.

## ▶ Sábado 05/12, 12h BRT — §7 itens 1 e 7 PRONTOS (#792): construtor da entrada cega + scorer; scorer `ecfae3fa` no protocolo

- `eval/q4-comparison/lme-s/build_input.py` (+ `input-manifest.json`: arm input `81efc2ca…`, scorer table `2772176f…`;
  rebuild bate) e `scorer.py` (§5 literal). 30 testes (`python3 -m pytest eval/q4-comparison/lme-s`); 8 mutações, todas
  pegas. Ponta a ponta na tabela real: oráculo 1,000, aleatório 0,104.
- Entrada construída fica fora do git (256 MB); reconstruir com `build_input.py --data cache/raw/longmemeval_s_cleaned.json
  --out DIR --check-manifest eval/q4-comparison/lme-s/input-manifest.json`.
- **Próximo:** itens 2–6 da §7: driver nox-mem (3.11.3 e 3.11.2, um processo por pergunta, snapshot antes da busca,
  instrumentação das pernas FTS e densa), driver M0 (collection por pergunta, `user_id`, mapa externo, canário `explain`),
  driver N-core (`NOX_HYBRID_DB_PATH`), B-sess, gates G0–G9 com estados e teto por reserva. Depois smoke na Pesquisa.

## ▶ Sábado 05/12, 11h30 BRT — pré-registro 3.11.3 × M0 no LongMemEval_S CONGELADO (#791, `c5e4edda`)

- Protocolo v2.2 em `eval/q4-comparison/lme-s/PROTOCOL.md`, aprovado pelo Toto às 11:28 («ok aprovo») depois de três
  rodadas Codex + Kimi (v0 challenge: «approve after changes» / «redesign»; v1 e v2.1 review: os dois «freeze after
  changes»). Pareceres e recibos: `~/Backups/prereg-lme-s-2026-12-05/voices-{v0,v1,v2-1}/`. Nada rodou.
- Decisões do Toto: M0 = Mem0 2.0.10 por turno (`infer=False`); nDCG@10 em visão de sessão; braços N-3.11.3 (primário
  × M0), N-3.11.2, M0-off, N-core, B-sess (BM25 de sessão, custo zero); uma busca de profundidade máxima por braço;
  Q1 pré-especificado mas PÓS-SELEÇÃO (mesmas 500 perguntas do oracle do rc5); importância prática 0,03; teto US$ 30.
- Achados que mudaram o desenho: o rc5 nunca rodou LME_S (era oracle); no LME_S as 948 sessões gold são `answer_*`
  E têm `has_answer` nos turnos (0 distratores) ⇒ entrada cega por construção; BM25 do Qdrant usa IDF da collection
  ⇒ uma collection por pergunta; FTS do nox tem `LIMIT 20` fixo e diversidade 2 chunks/arquivo.
- Dataset baixado em `eval/q4-comparison/cache/raw/longmemeval_s_cleaned.json` (sha256 `d6f21ea9…`, gitignored).
- **Próximo: código da §7** (cada item na `main` com testes antes do smoke): 1 construtor da entrada cega + tabela do
  scorer; 2 driver nox-mem; 3 driver M0; 4 driver N-core; 5 B-sess; 6 gates G0–G9 + estados + teto com reserva;
  7 scorer. Começar por 1 e 7 (locais, custo zero). Smoke = 13 perguntas listadas na §4; roda na VPS Pesquisa.

## ▶ FIM DE QUARTA 02/12 (23h40 BRT) — retomar aqui na quinta 03/12

**Fechado hoje:** errata Zenodo v1.0.7 publicada (#789) e no labf.bio (site-labf#83); Paper 1 REENVIADO à IP&M
(IPM-D-26-10125, aprovado pelo Toto às 22h54; #777 em `cbb8fc32`, rascunho, NÃO mergear); 3.11.3 passa a checagem
fora da amostra no sintético PT-BR (+0,106 [0,027; 0,181], #790). Nada rodando; nenhuma voz aberta.

**Amanhã: pré-registro do estudo 3.11.3 × M0 em LongMemEval_S (opção 1-a do Toto, 23h36).** Ordem sugerida:
1. Ler o harness de maio (`paper/publication/baselines/longmemeval_hybrid_eval.py`, nota do conserto UNIQUE em
   `paper/publication/results/longmemeval-scleaned-fix-notes.md`, `eval/longmemeval/`) e decidir se serve ou se o
   estudo usa o harness do rc5 (`eval/q4-comparison/rc5/`) com um haystack por pergunta.
2. Fixar no protocolo, antes da 1ª chamada pontuada: braços (3.11.3 do npm, M0 = Mem0 2.0.10 raw passages no Qdrant
   com BM25, N-core, 3.11.2 de referência); um store por pergunta (cenário padrão do LME_S) ou corpus único;
   métrica primária (nDCG@10, gold de sessão); contraste primário 3.11.3 − M0 e regra de decisão (intervalo com zero =
   sem diferença); bootstrap por pergunta, 10.000, seed 42; teto de gasto e vigia de erro POR ITEM (lição do 429).
3. Declarar a contaminação parcial: as 500 perguntas são as mesmas do oracle usado na escolha do conserto; o
   haystack com distratores é o que muda.
4. Custo estimado ~US$ 10 de embeddings Gemini (~115k tokens × 500). A 3.12 entra depois, por emenda datada.
5. Vozes no protocolo antes de aprovar (a pedido do Toto), como no protocolo v2.

Pendências que não são de amanhã: na aceitação da IP&M, trocar a declaração de dados («linked on acceptance»), DOI
da Elsevier no card do labf.bio e decidir o merge do #777.

## ▶ Quarta 02/12, 23h30 BRT — 3.11.3 passa a checagem fora da amostra (#790); próximo: pré-registro 3.11.3 × M0

- Corpus sintético PT-BR (45 queries, regra de #786 fixada em 29/11): 3.11.2 0,5968 → 3.11.3 0,7025,
  +0,106 [0,027; 0,181] (21↑ 7↓ 17=). PASSA. Identidade (3.11.3 com os dois interruptores de volta): +0,027, 41/45
  rankings idênticos; diff de código só toca os interruptores ⇒ ruído do LLM da expansão. `eval/q4-comparison/rc5/validation/RESULT-2026-12-02.md`.
- Pré-registro do estudo 3.11.3 × M0: decisões do Toto pendentes (conjunto de teste não contaminado; 3.12 agora ou por emenda).

## ▶ Quarta 02/12, 22h55 BRT — Paper 1 REENVIADO à IP&M (IPM-D-26-10125), aprovado pelo Toto no Editorial Manager

- Toto clicou Approve Submission às ~22h54; EM confirmou «Thank you for approving the changes». Agora é esperar a revista.
- Última conferência antes do Approve: o PDF montado pelo EM (46 p.) tem manuscrito e Response idênticos palavra por
  palavra aos arquivos enviados; DeepSeek (22h28, pedido do Toto) deu «enviar» sem achados, depois de Codex, Kimi e
  dois passes do Fable.
- O que foi: manuscrito/Response/highlights/carta/title page de `cbb8fc32` (#777, rascunho, NÃO mergear), S1/S3/S4 de
  28/11, S2 com errata, S5 novo (errata anonimizada do S1). Cópia do que subiu + o PDF do EM:
  `~/Backups/paper1-ipm-revision-2026-11-29/em-resubmission-2026-12-02/`.
- Próximo (trilha do produto): validar 3.11.3 fora da amostra (#786) e pré-registrar 3.11.3/3.12 × M0. Na aceitação:
  trocar a declaração de dados («linked on acceptance»), DOI da Elsevier no card do labf.bio, decidir o merge do #777.

## ▶ Quarta 02/12, 22h30 BRT — Reenvio IP&M montado no Editorial Manager; falta só o Build PDF + Approve do Toto

- Zenodo v1.0.7 publicada (#789) e card labf.bio na v1.0.7 (site-labf#83).
- Fable em dois passes (pedido do Toto 21:39 e 22:08): 2 BLOCKER (proveniência na `main` = 1º envio → texto diz
  «revision branch»; tabelas 3–13 → 1–11) + 20 FIX + NITs, depois 7 FIX no diff; tudo aplicado. Pareceres em
  `~/Backups/paper1-ipm-revision-2026-11-29/voices-2026-12-02b/`. Novos: S5 (errata anonimizada do S1,
  `build_s5_erratum.py`), title page e carta refeitas (declaravam «no new measurement»), nota no `rc5-results` da main.
- #777 em `cbb8fc32` (rascunho, NÃO mergear), CI 19/19 verde; gates 415 claims, 452 números md = pdf, 0 falhas;
  abstract 249 palavras, highlights 24–28.
- EM: 10 arquivos (carta, response, highlights, manuscrito, S1–S5, title page), declaração de dados e abstract
  novos. Upload via input-ponte na página de fora do iframe (`file_upload` + `fileupload('add')`).
- Falta: Toto clica Build PDF for Approval, confere o PDF e clica Approve Submission. Depois apagar
  `revisao-ipm-envio-final/` do clone principal e `~/Desktop/IPM-resubmissao/` (reconstrói do repo).

## ▶ Quarta 02/12, 17h45 BRT — Resposta ao editor e tese B: avoid-ai-writing + Codex/Kimi aplicados; pronto para o Toto ler e reenviar

- avoid-ai-writing (17h20, pedido do Toto «segue c td que sugeriu»): vocabulário limpo; §6.2 ainda lia intervalo com
  zero como equivalência («reaches», «matched») → corrigido, também na Resposta (`91da25dc`).
- Codex + Kimi em review (recibos válidos, ambos «send after fixes», nenhuma divergência numérica; pareceres em
  `~/Backups/paper1-ipm-revision-2026-11-29/voices-2026-12-02b/`). Aplicado (`37ace415`): LoCoMo M1 − N-prod sem
  diferença (só M-default abaixo); M0 × N-core «no overall difference»; diagnóstico = OR + expansão off (não a query
  léxica sozinha); datação não isolada; Mem0 de junho e v2 = mesma 2.0.10; latência vs N-prod; referências de seção da
  Resposta; escopo do PROVENANCE; seis configurações cronometradas; «The author». Gates: 403 claims 0 falhas, 440 = 440;
  abstract 249 palavras, highlights 23–28.
- Site: site-labf#83 (card na v1.0.7 + link da errata), preview com o Toto; merge espera o ok dele.
- Falta: Toto lê `response-to-editor.pdf` + `latex/manuscript.pdf` (#777) e reenvia no Editorial Manager.

## ▶ Quarta 02/12, 17h20 BRT — Paper 1: errata v1.0.7 PUBLICADA no Zenodo

- Publish do Toto às ~17h09. Registro **24753587**, DOI `10.5281/zenodo.24753587`; o conceito …268 resolve para ela.
  Conferido pela API pública: versão 1.0.7, `versions/latest` = 24753587, os três arquivos baixados com o md5
  certo, `doi.org` → 302 Zenodo. Registrado em `paper/publication/zenodo-paper1/PUBLISHED.md` + `deposit-v107.py` (#789).
- Cópia `revisao-errata-v107/` das vozes apagada do clone principal.
- Falta: Toto lê `response-to-editor.pdf` e `latex/manuscript.pdf` e reenvia no Editorial Manager (#777 segue
  rascunho, não mergear). Depois: validar 3.11.3 fora da amostra (#786) e pré-registrar 3.11.3/3.12 × M0.

## ▶ Quarta 02/12, 16h40 BRT — errata v1.0.7 revisada pelas vozes (Codex + Kimi: «publish after fixes»), rascunho atualizado

- Vozes pedidas pelo Toto 15h46 («segue»). Números do rc5 conferidos pelas duas; achados de interpretação aplicados:
  resumo sem ler intervalo com zero como equivalência, resultado por dataset no aviso, M1 (Gemini pareado) ×
  M-default (OpenAI), BM25 sem atribuição causal ao lead antigo, E12/E24/E27/E30 reescritos, seções e citações.
- **E14 (repo privado em maio) RETIRADO: era falso.** Público desde 05/05 (log da sessão), PUBLIC em 05/06 e 08/06
  (handoffs), privado em 22/06 (`7faa12d4`), público de novo 30/06. E23 (filtro temporal) também saiu. 29 itens.
- **Manuscrito IP&M corrigido na mesma linha** (§4, l.141, `1a7e670d` no #777): dizia «private again by May 2026».
  Gate de proveniência 0 falhas, LaTeX 440 = 440.
- Rascunho Zenodo **24753587** atualizado (aviso 350 palavras, readback OK). Aguarda Publish do Toto.

## ▶ Quarta 02/12, 12h10 BRT — Paper 1: errata v1.0.7 em RASCUNHO no Zenodo (aguarda Publish do Toto); highlights ficam no formato do editor

- Decisões do Toto (12h04): (1) OK para a errata v1.0.7; (2) highlights seguem a regra do editor (15–30 palavras).
- Rascunho de nova versão **24753587**, DOI reservado **`10.5281/zenodo.24753587`** (conceito …268): aviso de 240
  palavras no topo da descrição; arquivos = PDF da v1.0.6 importado sem mudança (md5 `6bf378c0…`) +
  `erratum-v1.0.7.pdf` (8 p., 31 itens) + `.md`. Readback OK. Publicar em <https://zenodo.org/uploads/24753587>.
- Script, id do rascunho e arquivos da errata: `~/Backups/paper1-ipm-revision-2026-11-29/errata/v1.0.7/`. Depois do
  Publish: conferir pela API pública e registrar em `paper/publication/zenodo-paper1/PUBLISHED.md` (+ `deposit-v107.py`) num PR.
- Falta: Toto lê `response-to-editor.pdf` e `latex/manuscript.pdf` e reenvia no Editorial Manager.

## ▶ Quarta 02/12, 10h35 BRT — Paper 1 IP&M: manuscrito reescrito na tese B, gate verde; falta errata v1.0.7 e o reenvio

**Feito hoje (branch `paper1-ipm-manuscript`, PR #777 rascunho, não mergear):**
- Testes de ontem: 2º leitor cego da auditoria (gpt-6-luna, kappa 1,00) e latência no mesmo host (Tabela 13:
  M1 1,78×, M-default 4,23×, M0 1,10× o tempo do N-prod 3.11.2).
- Vozes Codex e Kimi (pedidas pelo Toto 09h52) rejeitaram a tese «empatamos e somos mais eficientes». Pareceres
  em `~/Backups/paper1-ipm-revision-2026-11-29/voices-2026-12-02/`.
- **Tese B (decisão do Toto 10h17, «segue!»):** contra o Mem0 COM extração, nenhuma diferença geral mostrada
  (M1 − N-prod +0,021 [−0,009; 0,052]); a extração é o custo (~60× na indexação, 1,78–4,23× na busca); SEM
  extração o Mem0 supera o pacote 3.11.2 (M0 − N-prod +0,0516 [0,0326; 0,0685], exploratório) e empata com o
  núcleo. Custo do nox-mem medido pela regra do ledger: US$ 0,53 (= M0). Pós-hoc no protocolo §12.3
  (`paper/measurement/rc5-posthoc.py`).
- Reescritos abstract (249 palavras), highlights (23–28 palavras), §1, §4.5.2 (Tabelas 7–8 com document view,
  escopados e exploratórios), §6 («Discussion and implications»: 6.1 práticas, 6.2 teóricas), §7; RO2 e
  declaração de IA atualizados. LaTeX refeito (440 números md = pdf). `response-to-editor.md` + `.pdf` escritos.
- Artefatos na main pelos PRs #787 e #788; `PROVENANCE.json` regenerado: gate `proveniencia` verde no #777.

**Falta (ordem):**
1. Errata Zenodo v1.0.7 (formato b do Toto: aviso na descrição + errata itemizada anexa; relatório não muda):
   agente `errata-pass2` escrevendo `~/Backups/paper1-ipm-revision-2026-11-29/errata/erratum-v1.0.7-draft.md`
   (aviso anonimizado, sem «tie», T1–T11 resolvidos). **Publicar só com OK do Toto.**
2. Toto lê `response-to-editor.pdf` e o `latex/manuscript.pdf`; decide se os highlights seguem a regra do editor
   (15–30 palavras, seguida) ou a do Guide for Authors (85 caracteres).
3. Reenvio no Editorial Manager pelo Toto (pasta «Submissions Sent Back to Author»). Nunca submeter por ele.
4. Produto, depois do reenvio: validar a 3.11.3 fora da amostra (#786) e pré-registrar o estudo 3.11.3/3.12 × M0.

## ▶ Terça 01/12, 22h35 BRT — Paper 1 IP&M (devolvido 29/11): protocolo v2 COMPLETO; amanhã reescrever o manuscrito

**Estado:** todos os braços do protocolo v2 rodaram com 0 falhas. Leitura completa em
`paper/publication/ipm/rc5-results-2026-12-01.md` na branch `paper1-ipm-manuscript` (commit `81cd3879`),
dados em `paper/publication/ipm/data/rc5/`. Entradas grandes (buscas, amostra da auditoria) em
`~/Backups/paper1-ipm-revision-2026-11-29/runs/rc5-search/`. Sessões tmux da VPS de pesquisa encerradas (sem chave na memória).

**Resultado em uma linha:** com o Mem0 no Qdrant padrão com BM25, nox-mem e Mem0 empatam no geral
(M1 − N-prod e M-default − N-prod sem diferença); nox-mem à frente no LoCoMo, Mem0 com extração no LME. A
liderança antiga (0,5013 vs 0,4331) vinha do Mem0 sem BM25 (M0 − M0-off = +0,056). N-prod < N-core (−0,047).
Auditoria do M1: 44/60 (LoCoMo 24/40, LME 20/20): ADD carimbado com o documento atual, fato vindo da janela das
últimas 10 mensagens (Mem0 2.0.10); leitor único, não cego.

**Próximo (ordem):** reescrever abstract, highlights, §1, §4.5, §6, §7 com esses números → colocar as 8 citações
restantes → errata do relatório técnico Zenodo v1.0.6 (publicar só com OK do Toto) → copy edit → avoid-ai-writing →
LaTeX (`latex/build_latex.py`, `highlights.txt`) → Response to the Editor → reenvio no Editorial Manager pelo Toto.
Vozes só se o Toto pedir. PR #777 continua rascunho, não mergear.

**Decisões do Toto (01/12 22h37):** (1) nova tese = empate no geral + achados de método (BM25 decide a comparação;
granularidade do gabarito inverte a ordem; extração quebra a proveniência), **com o adendo: local, provider aberto,
muito mais barato e rápido**; (2) segundo leitor CEGO da auditoria com o juiz delimitado (gpt-6-luna) + kappa.
Para o adendo: custo já medido (Mem0 com extração US$ 31,48–32,43 por 6.830 docs vs US$ 0,53 sem extração);
latência mediana por query desta rodada: N-core 421 ms, N-prod 1.172, M0 1.443, M1 2.201, M-default 5.689; o
Mem0 rodou em Qdrant local (lento por aviso do próprio Mem0) e o host do N-prod precisa ser confirmado antes de
escrever «mais rápido». «Provider aberto» sozinho não diferencia (Mem0 também é multi-provider): o diferencial é
não chamar LLM na ingestão.

## ▶ Sábado 28/11, 00h25 BRT — Paper 1 SUBMETIDO ao IP&M (IPM-D-26-10125); nox-mem 3.11.2 no npm; fim da sessão

**Feito de 27/11 21h a 28/11 00h25:**
- **Paper 1 submetido ao IP&M** pelo Toto às 00h07 de 28/11, manuscript number **IPM-D-26-10125** (dois e-mails
  automáticos da revista às 00h08 na conta da Generantis: número e confirmação). Portal novo
  (submit.editorialmanager.com/IPM), Full Length Article. Preenchido junto com ele, um ok por passo; as cinco
  declarações finais e o clique de envio foram dele.
  - Registro do Toto no periódico, feito antes (afiliação Independent Researcher, São Paulo; marketing recusado).
  - Arquivos: manuscrito anônimo, title page, highlights, cover letter; S1, S2, S3 e S4 como supplementary
    material. Metadados conferidos caractere a caractere contra o `manuscript.md` (título 111, resumo 1.610,
    6 keywords). Autor único e correspondente, 8 papéis CRediT da title page. Sem financiadores.
  - **Dados: "No" + texto Other** que aponta para o S4 (163 caracteres, sai publicado verbatim): o link do Zenodo
    identificaria o autor na revisão duplo-cega. O DOI do dataset entra no aceite.
  - Title page passou a trazer o e-mail do correspondente, que o formulário exige (#773). Registro: #774 e
    commit `7ee870f` (número do manuscrito).
- **S4** (código anonimizado para os revisores): `build_s4_code.py` → zip de 406 arquivos, 4,85 MB, determinístico
  (#771); passe avoid-ai-writing no texto do S4 e varredura ampliada de identificadores, que achou strings de
  negócio reais numa fixture e num comentário do engine (#772).
- **nox-mem 3.11.2 = `latest` no npm** (27/11 23h05): nox-mem#72 tirou essas strings do repo público
  (`brief.test.ts` com nomes neutros, comentário do `kg-llm.ts` genérico); release #73 (`e9ce40d`), tag
  `v3.11.2`, tarball `553d571c` (114 arquivos, a mesma lista da 3.11.1). O 1º stage deu E401 (6ª queda do
  token); depois do `npm login` do Toto, stage `c647aadb` aprovado por ele. Smoke do registro num HOME limpo:
  `--version` 3.11.2, `doctor` exit 0, zero strings no pacote.

**Decisões do Toto:**
- Link de dados no formulário: «vai na A» (No + texto apontando para o S4).
- **labf.bio e LinkedIn só depois da decisão da revista** (28/11 00h23). No aceite: DOI da Elsevier no card
  `nox-mem` de `site-labf/src/data/papers.json`, link do Zenodo de volta, preview da Vercel antes do merge.

**Lições (também na memória do Paper 1):** o portal da Elsevier exige registro no periódico antes da primeira
submissão; a title page precisa do e-mail do correspondente; texto longo digitado pela automação do navegador
perdeu caracteres («10.84%» virou «0.84%»), então campo longo vai pelo setter nativo e é conferido contra a fonte.

**Pendente do Toto:** entrar no Editorial Manager pelo e-mail de confirmação (criar a senha, se pedir) para
acompanhar o IPM-D-26-10125. `~/Desktop/IPM-submissao/` pode ser apagada: tudo nela se reconstrói do repo.

**Fila (a de 26/11, com o item 2 fechado):**
1. **Com data:** contagem do shadow do C2 no domingo 29/11; leitura só a partir de 01/12, com as duas metas;
   H-A2 de 18 a 23/05/2027.
2. ~~Paper 1 num venue~~ **submetido**; aguardar a revista. Nada a fazer até a resposta.
3. **Estudos a evoluir** (ROADMAP B2, B3, B4 e pesquisa 3), escopo no PLANO.
4. **GTM Phase 2** (PLANO pendência 5 = ROADMAP B8): pricing e lançamento, no `nox-supermem`.

## ▶ Sexta 27/11, 21h BRT — S4 montado; o Paper 1 está pronto para o Toto submeter ao IP&M

- O S4 é o código anonimizado em zip (`paper/publication/ipm/supplement/S4-code-and-evidence.zip`, construído por
  `build_s4_code.py`), dentro do escopo decidido no checklist. Os testes do engine passam iguais ao original, o
  verificador da evidência dá 135/135, e os gates de proveniência e do PDF continuam verdes.
- A pasta `~/Desktop/IPM-submissao/` tem o zip e o roteiro atualizado. **Próximo:** o Toto submete em
  https://submit.elsevier.com/IPM. Nunca submeter por ele.

## ▶ Sexta 27/11, 20h30 BRT — Paper 1 pronto para o IP&M; próximo passo é o S4 (código anônimo)

**Feito:**
- Manuscrito anônimo do Paper 1 para Information Processing & Management (Elsevier), condensado do relatório
  v1.0.6. Saiu nos PRs #767 a #770. Todo número passa pelo gate de proveniência (`PROVENANCE.json`, 213
  afirmações).
- O Codex e o Grok fizeram challenge do manuscrito contra o S1, e os achados foram aplicados no #770 sem
  número novo. Os pareceres estão em `paper/publication/ipm/voices/`.
- Pacote de upload em `~/Desktop/IPM-submissao/`, fora do repo. O `00-LEIA-ME.txt` traz o roteiro do
  formulário. O Toto submete em https://submit.elsevier.com/IPM; nunca submeter por ele.

**Próximo:** o S4, código anonimizado para os revisores. O Toto pediu em 27/11, a sessão encheu antes de
montar. O escopo já decidido, com caminhos e tamanhos medidos, está em
`paper/publication/ipm/SUBMISSION-CHECKLIST.md` → Left, item 1. Depois do S4, o Toto submete.

## ▶ Quinta 26/11, 20h30 BRT — corpus sintético encerrado (v1.0 e v1.1); fila nova com as decisões do Toto

**Feito de 21 a 26/11:**
- **Corpus sintético PT-BR** (`synthetic-ptbr/`, objetivo de 25/11 no PLANO), item 1 da fila de 20/11:
  - etapa 1, mecanismos da régua em nox-mem 3.5.2 e 3.11.1: v1.0 publicada pelo Toto em 25/11,
    doi:10.5281/zenodo.24535848; card site-labf#77;
  - etapa 2, juízes LLM do Paper A contra o gabarito plantado, pré-registrada (tag
    `synthetic-ptbr-stage2-prereg`): v1.1 publicada em 26/11, doi:10.5281/zenodo.24570881
    (concept 24535847, software `7ba30a12`); card site-labf#79; PLANO e README em #760;
  - resultado central: os juízes acharam 88–89 de 89 positivos plantados, todos aceitaram parte de 15 iscas
    (valor rejeitado ou substituído), e o juiz que conferiu o gold do Paper A aceitou 12 delas, as
    mesmas 12 que o juiz de pooling aceitou.
- **Pendência 6 do PLANO (backup dos privados):** os 13 arquivos ignorados em duas cópias com
  sha256 conferido no destino (Mac `~/Backups/memoria-nox-privado-2026-11-26/` e VPS Pesquisa).
- **Gate de proveniência (#761):** commit citado tem de estar na `origin/main`, não só no HEAD
  (lição do #744 → #745); ref ausente reprova; os testes dos gates passaram a rodar na CI.
- **Pendência 4 (distiller):** cópia fixa do `session-distill.ts` de produção e do shadow do C2,
  com sha256 (#762).
- **README do repo:** seção com as 13 publicações posteriores ao Paper 1 e as pastas de cada uma.

**Decisões do Toto em 26/11:** pendência 1 (reescrever histórico): fica como está. Paper 1 num
venue: alphaXiv ou Elsevier (pesquisa de encaixe em andamento). GTM Phase 2: explicar o que falta.
Evoluir os quatro estudos de uso e construção abaixo.

**Fila:**
1. **Com data:** contagem do shadow do C2 no domingo 29/11 (em 22/11: 66 de 100 sessões, 313 de
   300 blocos); leitura só a partir de 01/12 e com as duas metas; H-A2 de 18 a 23/05/2027.
2. **Paper 1 num venue** (ROADMAP A7): alphaXiv publica direto (trilha de papers feitos com IA,
   com declaração por etapa), ou uma revista da Elsevier; decisão do Toto com a pesquisa de encaixe.
3. **Estudos a evoluir** (ROADMAP B2, B3, B4 e pesquisa 3), escopo no PLANO:
   - T2 nos agentes do OpenClaw, pré-registrado;
   - escopo derivado do banco contra frase escrita à mão, em mais de um modelo e cliente;
   - escrita: achar uma condição em que o agente grava (0 de 30 em todas até aqui);
   - construção como protocolo, depois de delimitar a novidade.
4. **GTM Phase 2** (PLANO pendência 5 = ROADMAP B8): pricing e lançamento, no `nox-supermem`.

## ▶ Sexta 20/11, 21h40 BRT — fim do dia; retomar no sábado 21/11

**Feito em 20/11:** Paper A publicado (doi:10.5281/zenodo.24400444) com card no labf.bio (site-labf#69); nota #723
publicada (doi:10.5281/zenodo.24408079) com card no labf.bio (site-labf#71), depois de Codex + Kimi (#736), DeepSeek
(#737) e passe avoid-ai-writing (#738); links de código de 5 registros do Zenodo consertados (#739, 18/18 respondendo);
README do Paper B com o estado real. Nada pronto para depositar ficou pendente.

**Fila para amanhã, na ordem recomendada** (levantada no ROADMAP §4–§6, no PLANO e nos papers; o Toto escolhe):

1. **Corpus sintético PT-BR público** (recomendado para começar). Compromisso do PLANO (Compromissos, item 3) para o
   Paper A: «pequeno, PT-BR, público, só para os testes de método». Não foi feito nem declarado fora, e o Paper A saiu
   sem ele: hoje os testes de método só rodam sobre o corpus privado, ninguém de fora os reproduz. Vira dataset no
   Zenodo + os testes de método do A rodando sobre ele. Custo S–M, sem espera. Primeiro passo: desenhar o escopo com o
   Toto (tamanho, como gerar, quais testes do A rodam nele, licença).
2. **Shadow do C2 (continuação do D):** a leitura só é permitida a partir de **01/12**; depois vira nota de dados.
   Alimenta a decisão B7 do ROADMAP (janela + C2, evidência crua ou investir no uso).
3. **Papers que pedem experimento novo** (ROADMAP §4 «PRÓXIMO» e §5):
   - **T2 nos agentes do OpenClaw** (B3), pré-registrado; hoje `NOX_MEM_INSTRUCTIONS=off`. Transformaria C + #723 num
     estudo de campo. Custo M; decisão do Toto (o campo do Claude Code deu «sem mudança visível»).
   - **Escopo derivado do banco** (B2), mais de um modelo e cliente (Cursor, Codex): caminho de venue, US$ 100–300.
   - **Escrita** (B4): achar um braço que faça o agente gravar; 0/30 em todos os braços até aqui.
   - **Construção como protocolo** (pesquisa 3): o maior; antes, delimitar a novidade frente a *What Deserves
     Memory* e EverMemOS e fixar orçamento (o E custou US$ 150,55).
   - **Reparo contra a evidência** (pesquisa 4): congelado até haver consumidor.
4. **Paper 1 num venue:** TMLR bloqueado (sem conta OpenReview); alphaXiv é a candidata (ROADMAP A7). Decisão do Toto.
5. **Fora de papers:** onboarding observado (B1) e lançamento/pricing (B8) no ROADMAP de dezembro; npm sem nada
   pendente (3.11.1 = `main`). Posts sobre A e #723 são do `linkedin-lab`; circuitos (7_problems) têm sessão própria.
6. **Com data:** 01/12 (shadow do C2); 18/05–23/05/2027 nova leitura do H-A2 pela emenda.

## ▶ Sexta 20/11, 21h30 BRT — links de código de 5 registros do Zenodo consertados

- Desde a reescrita de 08/11, 5 registros publicados linkavam o código a commits que o GitHub devolvia 404: C 24017459 e
  D 24017487 (`a7903e6`→`d2b71ed`), B+B2 24046282 (`5185bf4`→`47fdb4b`, 2 links), E 24057928 (`ca7c85b`→`5d9342a`),
  Paper 3 v1.1 23966758 (`d987dd4`→`e96ad23`; `d987dd4` era commit da branch do #635, fora do mapa).
- `tools/zenodo-fix-software-links.py` (#739): edição só de metadados, mesmo DOI e arquivos; readback sem outro campo
  alterado. O Toto publicou as 5 edições; conferido pela API: links novos 200, nenhum antigo. Auditoria completa sobre
  os registros do labf.bio: 18 links de GitHub, 0 quebrados.

## ▶ Sexta 20/11, 21h00 BRT — Nota #723 PUBLICADA no Zenodo (doi:10.5281/zenodo.24408079) e no labf.bio

- Card no ar (site-labf#71, `c3e5a29`): linha 06 em Research, na linha `fleet`, logo depois do Paper C; página
  `/papers/the-memory-the-agent-does-not-consult` com PDF de md5 igual ao registro; preview aprovado pelo Toto; produção
  conferida por screenshot.

- Publicada pelo Toto; conferido pela API: `published`, concept doi:10.5281/zenodo.24408078, v1.0, 4/4 md5 iguais ao
  build, doi.org resolve.

- **Rascunho 24408079**, doi:10.5281/zenodo.24408079 reservado, data 2026-11-20, software link `1a793c7` (depois do passe avoid-ai-writing, #738). `--fill` e
  `--readback` sem divergência; PDF 6 p. com a linha do DOI; zip com nota, proveniência, protocolo, banco, harness,
  recontagem e as 2 auditorias. **Não publicado.**
- PRs: #734 (protocolo literal + recontagem), #735 (proveniência 52 claims, PDF, script de depósito; conserta o gate
  do Paper A, vermelho desde `bd66625`), #736 (Codex + Kimi), #737 (DeepSeek). Gate 55 claims / 56 números, verde
  num clone novo. Passe avoid-ai-writing (modo edit) no #738, depois das vozes: 631 números idênticos,
  validador de preservação PASS; rascunho refeito (PDF 7 p.), readback sem divergência.
- Achados que mudaram o texto: T2 é uma revisão de escopo (não «uma frase»); a regra de campo entrou no protocolo às
  18:31 UTC de 08/11, depois do deploy (17:45), e a baseline com 0 AFTER é das 17:56: dito como registro interno; 4
  auditorias do corpus saíram na reescrita, o banco de avaliação não se refaz do histórico público; 109 (não 108)
  buscas MCP; as 13 buscas do lex são todas pós-deploy (6 em 09/11, 8 em 16/11).
- Fora do repo: bundle novo da branch privada em `~/Claude-archive/bundles/nox-mem-docs-memory-skill-draft-20261120.bundle`
  (inclui `438e3a6`).

**Próximo:** 01/12 abre a janela do shadow do C2; decidir se o T2
ainda vale nos agentes do OpenClaw (campo deu «sem mudança visível»); alphaXiv do Paper 1 segue com o Toto.

## ▶ Sexta 20/11, 18h45 BRT — Paper A PUBLICADO no Zenodo (doi:10.5281/zenodo.24400444) e no labf.bio

**18/11:**
- Morning report e sync do Notion conferidos: ok.
- #723 mergeado (nota «the memory the agent does not consult»).
- **H-A2 rodado: «not tested»** (exposição 1/120; id 119, âncora 117). A causa ficou no #724: desde 14/10 (nox-supermem#42,
  chunk-sync) o re-ingest mantém o id de todo chunk que não mudou, então o re-chunk que o H-A2 queria medir não acontece
  mais. A âncora perdeu 3 itens do estrato F pela renomeação de 11/11 (`../agents/` → `agents/`, nox-mem#64).

**19/11:**
- **Emenda** `AMENDMENT-H-A2.md` (#725, tag `paper-a-h-a2-amendment-v1.0` em `a421da5`): nova leitura do H-A2 no primeiro
  `.gz` de **18/05/2027**, uma única vez. A cópia tem de ser feita até 23/05/2027, com o runner `h-a2-amendment-run.py`.
  Renomeação continua contando contra a âncora.
- **Segunda cópia** do banco congelado de 04/11 + holdout (47 arquivos, sha256 idêntico) em `~/Backups/paper-a-snapshot-2026-11-04/`
  no Mac. A outra fica na VPS de Pesquisa.

**20/11:**
- **H-A2R** (pré-registro #726, tag `paper-a-h-a2r-prereg-v1.0` em `1d10b3a`; resultado #727): retrospectivo de 04/05 a
  18/11 em 6 cópias do banco de produção fixadas por hash, com 510 referências mecânicas. O estrato C não existia em 04/05.
  - **Primária sustentada:** entre as 406 referências cujo trecho ainda existe no fim, âncora 404 e id 265.
  - **Forma do H-A2 (todas as 510): não sustentada**, porque 104 trechos saíram do corpus, 82 deles no estrato A.
  - Estrato D: id 0/85, âncora 85/85.
- Saída e referências privadas em `/root/backups/paper-a-h-a2r-2026-11-20/` na VPS de Pesquisa. As cópias de trabalho
  (~10 GB) foram apagadas; os originais estão intactos.
- **Passe de avoid-ai-writing** no manuscrito: #728, com 3 frases editadas e a sequência de números idêntica.

**20/11, tarde (Toto: «codex e kimi», «resolve os hashs», «segura alphaix», «aplica», «siga as suas recomendacoes»):**
- **Hashes e proveniência (#729).** O gate de proveniência só passava no clone de trabalho, onde os commits de antes da
  reescrita de 08/11 sobreviviam como objetos soltos. Num clone novo ele reprovava 332 números nos cinco papers (A 175,
  B 42, C 15, D 36, E 64). Os `PROVENANCE.json` de A a E foram remapeados pelo mapa da reescrita; `bca5369` (commit de
  branch perdido no squash do #639) virou `c473958`. O gate agora exige que o commit seja ancestral do `HEAD` (mutação
  testada), e o job `proveniencia` do `guarda-lastro.yml` roda num clone limpo. A entrada da manhã dizia que o PROVENANCE
  citava hashes antigos «de propósito»: era falso, não houve decisão nenhuma.
- **Vozes no manuscrito do Paper A.** Duas rodadas de Codex e Kimi, registradas no `PLANO.md` §Vozes.
  - 1ª rodada (#730): Codex pediu revisão maior, Kimi rejeitou na forma atual. Todos os achados foram aplicados; a H-A2R
    passou para um §5 retrospectivo.
  - 2ª rodada (#731): as duas pediram revisão menor e dispensaram uma 3ª.
  - Achado herdado da 2ª rodada: o audit de 27/10 mistura entradas e perguntas no reparo do gold (38 entradas em 28
    perguntas), corrigido com errata.
- **Pacote de depósito (#731, #732).** O zip passou a levar RESULTS, H-A2, H-A2R e a emenda. O build do PDF agora mantém o
  título junto da tabela que vem logo depois dele.
- **Zenodo:** rascunho **24400444**, doi:10.5281/zenodo.24400444 reservado, com data de 20/11 e software link em
  `baf4b80` (refeito às 14h20 depois da 3ª rodada de Codex e Kimi, #733: descrição + diff do #731). `--fill` e `--readback` sem divergência. **Publicado pelo Toto às 14h17**; o registro público tem os mesmos md5
  do build (concept doi:10.5281/zenodo.24400443).
- **Paper 3:** os depósitos v1.0 a v1.2 citam `bca912c` e `977ec5f`, hashes de antes da reescrita. Mudar isso só cabe numa
  versão futura; o documento da reescrita dá os hashes novos.

**Próximo:**
1. **Depende do Toto:**
   - o alphaXiv do Paper 1 está em espera, por decisão dele.
2. **Agora que o Paper A saiu:**
   - ~~card do Paper A no labf.bio~~ **no ar em 20/11** (site-labf#69, `8924f8b`): linha 13 em Research, linha nova
     «How retrieval is measured», página `/papers/five-ways-the-ruler-misleads` com o PDF (md5 `f6597356…`, igual ao
     registro); preview aprovado pelo Toto antes do merge, produção conferida por screenshot;
   - nota «the memory the agent does not consult» (#723) pelo mesmo caminho. Ela cita o protocolo num commit que só existe
     numa branch local (`438e3a6`) e ainda não tem proveniência, avoid-ai-writing, vozes nem script de depósito.
3. **Com data:**
   - 01/12: abre a janela de leitura do shadow do C2;
   - 18/05 a 23/05/2027: nova leitura do H-A2, pela emenda.

## ▶ Terça 17/11, 19h15 BRT — fim do dia; retomar na quarta 18/11

Nada mudou desde a entrada das 13h30 (logo abaixo), que continua valendo. PR #723 segue aberto, sem merge, à espera da
leitura do Toto. Ordem para amanhã:

1. **Morning report de 18/11:** confirmar o primeiro sync do Notion sem acompanhamento (hoje, 23:00 UTC). O critério é
   ausência de `[WARN] Notion:` em `/var/log/nox-maintenance.log` e páginas novas no data source. Confirmar também que o
   report veio verde, já sem o bloco de prazos (#88).
2. **H-A2:** os três passos da entrada abaixo. Prazo duro 23/11.
3. **Depende do Toto:** leitura do #723 (depois `wt done`) e decisão sobre o alphaXiv para o Paper 1.

## ▶ Terça 17/11, 13h30 BRT — 16/11 no nox-workspace; prazos fora do report; H-A2 amanhã

**16/11 (trabalho no nox-workspace, registrado aqui porque mexe no corpus):**
- **Notion:** o sync `consolidate → Notion` não entregava nada desde 23/08. O Toto renovou o token, e o destino passou a ser o
  data source «Memória & Decisões — Registro». A fila agora acumula entre noites (nox-workspace #78 e #79). Foram enviados
  59 itens. O primeiro sync sem acompanhamento é hoje, 17/11, às 23:00 UTC (a consolidação só roda em dia ímpar).
  `AUDIT-REGISTRY` atualizado em `817c262b`: o cron `notion-health-crons-sync` continua apagado (decisão de 08/11).
- **Datas `unknown` recuperadas** em `memory/decisions.md` e `memory/lessons.md` (commit `8e739c53`):
  - 1.811 linhas ganharam a data exata e 609 a aproximada (`~AAAA-MM-DD`);
  - 41 continuam `unknown`;
  - script e backups em `/var/tmp/unknown-dates/`, na VPS de produção.
- **Duplicatas:** 1.137 cópias exatas removidas de 5 arquivos `memory/*.md` (commit `5868072b`). A causa foi consertada no
  nox-workspace #80: a dedup agora lê o arquivo de destino.
- **Efeito no Paper A (H-A2), medido em 17/11:** só 1 dos 120 itens do holdout tem gold num arquivo editado (`memory/lessons.md`,
  estrato B). O trecho de evidência dele continua no arquivo, inteiro e uma só vez. Pela âncora, nada muda. Pelo id, esse
  item pode ter perdido o chunk no re-ingest de 16/11. A consolidação noturna re-chunka esse arquivo de qualquer forma, mas
  quem fez a edição fui eu, e não o processo natural. Declarar como desvio datado ao reportar o H-A2: 1/120, operador,
  16/11.

**Prazos (A4) encerrado:** o bloco saiu do morning report (openclaw-vps#88, escolha do Toto). O relatório de 16/11 do Lex mudou
de formato, e o leitor deu amarelo. O lembrete de 24/11 sai. O cron `lex-prazos-semanal.sh` foi desligado em 17/11
às 13h24 BRT (openclaw-vps#89; religar = descomentar a linha). É a única tarefa de agente que busca no nox-mem: 13 buscas depois do deploy, contadas pela nota
#723.

**Nota «the memory the agent does not consult»:** rascunho no PR #723 (aberto, sem merge, à espera da leitura do Toto). Os
números da avaliação vêm do `PROTOCOL.md`, que está num branch local não publicado, e a nota declara isso.

**Paper 1 (A7):** o Toto perguntou se o alphaXiv serve. A resposta está na conversa de 17/11 e no ROADMAP A7.

**▶ Quarta 18/11 — H-A2 (Paper A), nesta ordem:**
1. Depois das 03:00 UTC, na VPS de produção: fazer a listagem de `/var/backups/nox-mem/daily-main/` e copiar o **primeiro**
   `daily-main-main-20261118*.db.gz`, na mesma sessão da listagem (regra do PREREGISTRATION §4). Ele some em 6 dias, então o
   último dia é 23/11.
2. O holdout e o banco congelado **não estão mais no Mac**. A única cópia achada fica na VPS de Pesquisa:
   `/root/backups/mac-lab-2026-11-15/Backups/paper-a-snapshot-2026-11-04/`, com `snapshot.db`, o `.gz` de 04/11 e
   `holdout/holdout-v1.jsonl` (sha256 `54fbf14b…`, igual ao `HOLDOUT-COMMITMENT.json`). Rodar `holdout-persistence.py` lá
   (194 GB livres), com `--workdir` fora do repo, levando para lá o `.gz` de 18/11 e a listagem.
3. Reportar exposição, as duas taxas, o sha256 do `.gz` e o desvio de 16/11 acima.

**Ainda com data:** 01/12 abre a janela de leitura do shadow do C2.

## ▶ Domingo 15/11, 13h20 BRT — fim do dia; retomar na segunda 16/11

**Estado.** nox-mem **3.11.1** é `latest` no npm (sessões curtas fora da cota do distill, #69 + release #70). A
produção roda o mesmo conserto desde 15/11 15:15 UTC (`af7aee27`). Desvio do shadow registrado no §11 do
`paper-d-c2-production/SHADOW-PREREGISTRATION.md`. Ticket do GitHub respondido (opção 2), aguardando o suporte.

**Segunda 16/11, nesta ordem:**
1. **Conferir a rodada das 02:30 UTC** (a primeira com o conserto): última linha de
   `/var/lib/nox-mem/distill-outcomes.jsonl` (`processed` tem de subir bem acima de 2–7), linhas do dia no
   `session_distill_log` (curtas × processadas) e, no shadow, **só contagens** (`s-count.py` / `counts.jsonl`; o
   arquivo novo é `c2-shadow-2026-11-16.jsonl`). Conferir também `provider_telemetry` (chamadas `session-distill.gemini`
   e `shadow-c2` sem falha) e se a rodada coube no tempo do `end-of-day`.
2. **Sessões só de ruído** (conserto pequeno, decidir com o número da rodada): quando todas as mensagens são
   filtradas como ruído, a sessão sai com `skippedSessions++` **sem** linha no `session_distill_log`, volta toda noite e
   gasta cota enquanto estiver na janela. Contar quantas existem antes de mexer; o conserto é registrar a linha como nas
   curtas (pacote + produção, `src` e `dist` iguais).
3. **Nota «a memória que o agente nunca consulta»** (recomendada pelo Claude, aguarda o ok do Toto): avaliação T2 +0,46
   [D-2026-11-08] contra uso real P = 0,053 (2/38, regra pré-registrada ⇒ «sem mudança visível»); 0 buscas dos agentes
   da VPS; saída cortada em 200 caracteres até a 3.8.0. Rascunho em inglês, cada número com a fonte, passe de
   avoid-ai-writing antes de mostrar; vozes só se o Toto pedir.
4. Repensar o **T2 nos agentes do OpenClaw**: o plano era rodar depois do uso real; com «sem mudança visível», decidir
   se ainda vale.

**Com data:** 18/11 snapshot do H-A2 (a cópia some em 23/11); 24/11 perguntar ao Toto sobre os prazos do A4; 01/12
abre a janela de leitura do shadow (meta 100 sessões / 300 blocos; em 15/11: 38 / 165).

**Fora daqui, só reportar:** worktrees largadas de outras sessões — `nox-supermem/docs-memory-skill-draft` (15 commits
fora de remoto), `openclaw-vps/relay-pesquisa-tailnet` (1 commit), `7_problems/item12c-lrat-nivel9` (4 arquivos sujos).

## ▶ Domingo 15/11, 13h15 BRT — suporte do GitHub (ticket 4974234): pedida a opção 2 para os PRs #584–#719

O suporte listou 136 PRs (#584–#719) que ainda referenciam os commits reescritos em 08/11 e ofereceu apagar o PR
inteiro ou só as referências (some o diff, fica a conversa). As conversas foram conferidas antes: corpos, 104 comentários
e 144 comentários de linha (todos do bot do Codex, nenhum num arquivo removido) sem trecho do corpus, telefone ou
email; só o #636 cita os arquivos removidos, pelo nome. O Toto respondeu pedindo a **opção 2** para todos e a limpeza do
cache depois. Aguardando o GitHub. (A linha «A2: falta a decisão» das entradas de 14/11 e 08/11 está superada: a decisão
foi «reescrever», executada em 08/11.)

## ▶ Domingo 15/11, 11h50 BRT — conferências de 15/11: T2 sem mudança visível; distiller gasta a cota em sessões vazias

- **nox-mem 3.11.0 é `latest`** (aprovada pelo Toto em 14/11 ~16h30). Smoke a partir do registry em HOME limpo:
  `--version` 3.11.0; dry run não grava; sem chave `{"no_key":1}`; chave real `{"ok":1}` e 3 memórias; 2ª rodada sem
  pendentes; nenhum arquivo do `dist` instalado menciona Groq.
- **T2, uso real (relatório do launchd, 09h47):** depois do deploy, 38 sessões (n ≥ 20); **2 buscaram (P = 0,053)**,
  contra 0 de 269 antes. A regra pré-registrada pede P ≥ 0,20 e +15 pp ⇒ **«sem mudança visível»**. As 4 buscas: 3 com a
  mesma consulta numa sessão do `easy-work` (8.332 caracteres devolvidos) e 1 em `~` (6.282). Nenhuma das 8 sessões de
  `memoria-nox`/`openclaw-vps` buscou. Só 4 chamadas existem, então a leitura de 10 à mão não se aplica. Na avaliação o
  T2 deu +0,46; no uso real, 5% das sessões: é o dado de campo da nota «a memória que o agente nunca consulta».
  O job não se apagou: o `launchctl bootout` do próprio job mata o script antes do `rm`, e o plist ficou em
  `~/Library/LaunchAgents/` (casa só 15/11; dispararia de novo em 2027).
- **Shadow do C2, 2ª contagem (12:31 UTC, só contagens):** 38 sessões / 165 blocos elegíveis, 0 falhas do C2, 13 blocos
  curtos excluídos, mesmo `script_sha256` da 1ª. Meta 100 sessões e 300 blocos entre 01/12 e 10/01. Desde 11/11 entram
  ~2 sessões e 2–3 blocos por dia: nesse ritmo, as sessões batem em meados de dezembro, mas os blocos só perto de
  10/01. **Risco de `shortfall`.**
- **Distiller, 1ª linha real** (`/var/lib/nox-mem/distill-outcomes.jsonl`, 02:30 UTC): `pending 85, processed 2,
  skipped 48, ingested 8, {"ok":3}`. 🔴 **A cota de 50 sessões por rodada é gasta em sessões com menos de 3 mensagens:**
  no `session_distill_log`, toda noite desde 10/11 entram exatamente 50 linhas, 43 a 48 delas vazias. As 35 que sobram
  saem da janela de 1 dia do `end-of-day` antes da rodada seguinte. Já acontecia antes da ordenação da 3.11.0. Conserto
  feito com o ok do Toto («sim faz os 2», 12h09): **nox-mem#69** (`e4035e5`, CI verde, 663 testes / 0 falhas, mutação
  reprova) e produção `af7aee27` (`src` e `dist` iguais, backup `/root/_archive/distill-pre-budgetfix-20261115T151420Z.tgz`,
  smoke isolado: cota 1, 4 curtas registradas + 1 longa processada). Primeira rodada real: 16/11 02:30 UTC. Muda a
  entrada do shadow ⇒ desvio datado no §11 do `SHADOW-PREREGISTRATION.md` (nenhuma regra muda; a leitura reporta os dois
  períodos em separado). O plist do T2 foi apagado. Release **3.11.1**: PR #70 (`f7c0554`), tag `v3.11.1`, testes 659/663 (4 skip),
  tarball `45dc0bd6` testado pela CLI. Depois do `npm login` do Toto, stage `7ab617bb` aprovado: **3.11.1 é `latest`**
  (12h49). Smoke do registry: cota 1 ⇒ 4 curtas registradas + 1 longa processada; chave real `{"ok":1}` e 3 memórias;
  2ª rodada sem pendentes.

## ▶ Sábado 14/11, 12h20 BRT — A6 etapa 1: o distiller de produção está no pacote; 3.11.0 em stage

Toto: «faz td».

- **nox-mem#66 (`335b107`):** o `session-distill` do pacote passa a ser o de produção, sem o C2 e sem o `tracked()` de custo
  (o `provider-cost` não existe no pacote). Só Gemini; motivo por bloco (`ok | empty | no_key | http_error |
  network_error | no_text | bad_json`) em `DistillStats.blockOutcomes`, na linha `Blocks by outcome` e no resumo da CLI;
  pendentes da mais antiga para a mais nova, com linha `Backlog:` quando sobra fila. `NOX_DISTILL_OUTCOMES_PATH` grava
  uma linha de contagens por rodada real, **desligado por padrão no pacote** (na VPS o padrão é
  `/var/lib/nox-mem/distill-outcomes.jsonl`; se um dia a VPS rodar o código do pacote, pôr a variável no `.env`).
  6 testes novos; mutação: sem a ordenação, dry run gravando, 2ª chamada a outro provider no bloco vazio e `http_error`
  lido como `empty` reprovam um teste cada.
- **nox-mem#67 (`de10cb4`):** Groq fora do resto do pacote (`compact`, `digest`, `consolidate`, ajuda da CLI, `doctor`,
  templates, guia). No `consolidate` a ordem efetiva não muda: o Gemini simples já rodava dentro do passo do Groq.
  Teste novo: nenhum módulo chama `api.groq.com` nem lê `GROQ_API_KEY`.
- **3.11.0:** release #68 (`a1ac292`), tag `v3.11.0`, 662 testes (658 + 4 skip), 114 arquivos, shasum `ed5ec3b4`,
  **stage id `cf04c289-ed91-4b74-b171-426eb88648cc`** — falta o Toto rodar `npm stage approve` num terminal comum.
  Smoke do tarball em HOME limpo, pela CLI: sem chave → `{"no_key":1}` no arquivo; dry run não grava; com chave real →
  `{"ok":1}`, 3 memórias com `retention_days` nulo; 2ª rodada → `pending: 0`.
- 🔴 **O 1º tarball saiu com o `dist` da 3.10.1:** `npm pack` não roda o `prepublishOnly` (que faz `rm -rf dist` e build),
  então o pacote dizia 3.11.0 e rodava o código velho. O smoke pegou (sem linha `Blocks`, sem arquivo). O `stage publish`
  roda o build; para testar o tarball, `npm run build` antes do `pack`.
- ⚠️ A `main` do `nox-mem` não tem checagem obrigatória: o auto-merge do `ship.sh` entra na hora, antes do CI. Os três CIs
  passaram depois (conferido no commit da `main`).
- **3.10.1 publicada** (pendência da entrada das 9h): o Toto rodou `npm login` e `npm stage approve`; o tarball só respondeu
  200 no registry ~5 min depois do approve (12:40:48 UTC). Smoke do registry em HOME limpo: symlink + caminho real = 1 chave.
- **Próximo no A6:** etapa 2 (janela + C2 como opção experimental) só depois da leitura do shadow, a partir de 01/12.

## ▶ Sábado 14/11, 9h BRT — contagens do distill em arquivo; 3.10.1 em stage (E401); Groq fora do gateway

Toto: «segue 1 a 4».

- **Conferência de 14/11:** o `end-of-day` de 13/11 (23h30) rodou `ok`; `provider_telemetry` mostra 2 chamadas
  `session-distill.gemini` e 2 `shadow-c2`, todas com sucesso, e nenhuma ao Groq. A linha `Blocks by outcome` **não ficou
  em lugar nenhum**: vai só para o stdout do agente do cron (procurado no syslog, `agent-activity.log` e notas do Nox).
- **1. Contagens em arquivo (nox-workspace `9ce06d7c`, só o `src`; `dist` idêntico):** cada rodada real acrescenta uma
  linha a `/var/lib/nox-mem/distill-outcomes.jsonl` (`NOX_DISTILL_OUTCOMES_PATH`), só contagens e ids de agente, fora da
  pasta cega do shadow; dry run não grava; rodada sem sessão grava com `pending: 0`. Smoke isolado: `{"no_key":4}`
  gravado; dry run nada. 🔴 O 1º smoke **travou** com o caminho em `/proc/nope/`: `mkdirSync({recursive:true})` gira sem
  fim ali. Saiu o `mkdir`; pasta ausente agora falha o append na hora, com aviso e exit 0. Backup
  `/root/_archive/a7-outcomes-pre-20261114.tgz`. **Conferir em 15/11:** a primeira linha real no arquivo.
- **2. nox-mem 3.10.1** (#62 + #63 + #64): release PR #65 mergeado (`fe112adc`), tag `v3.10.1`, testes 650/654 (4 skip),
  tarball com 114 arquivos, shasum `3cc9a84d`. Smoke em HOME limpo: a mesma nota por symlink e pelo caminho real dá uma
  chave só. Os pins de `install.sh`/`GUIA-INSTALACAO.md` estavam em 3.9.1 (a 3.10.0 os deixou para trás); agora 3.10.1.
  **`npm stage publish` deu E401** (token caiu, 4ª vez): falta o Toto rodar `npm login` num terminal comum; depois eu
  refaço o stage e ele roda `npm stage approve <id>`. ⚠️ Não existe tag `v3.10.0`.
- **3. Tag do pré-registro do shadow:** já existia desde 08/11 (`paper-d-shadow-prereg-v1.0` e `-v1.1`, a que vale).
  A linha «Próximo no A6: tag (#673)» da entrada de 13/11 estava errada — escrevi de memória sem olhar o remoto.
- **4. Groq fora do gateway:** `openclaw plugins disable groq`, `groq` fora de `plugins.allow` (23 restantes) e o bloco
  `providers.groq` removido dos 7 `models.json` (round-trip byte a byte conferido antes). `openclaw config validate` rc 0
  (os 4 avisos já existiam). Gateway reiniciado 12:00 UTC: ativo, `NRestarts=0`, 0 erro, 0 `claim changed`, plugins
  ligados = os de antes menos `groq` (20), `[gateway] ready` em ~2 min, `channels status`: Discord `running, connected`
  (os avisos `DEP_PLUGIN_SDK` e `MaxListeners` já saíam no boot das 07:00). Backup `/root/_archive/a8-groq-gateway-pre-20261114.tgz`. O código do
  `relay-proxy` (RelayPlane, de terceiro, serviço inexistente na VPS) **não** foi mexido: lista Groq entre 8 provedores.

## ▶ Sexta 13/11, 11h30 BRT — A6, primeira parte: Groq fora; o distill diz por que um bloco veio vazio

- **Conferência de 12/11 ok:** 0 chunks com `../agents/%`; os end-of-day de 12 e 13/11 gravaram 34 chunks, todos em
  `agents/…`. **nox-mem#64 mergeado** (`2be7e71d`), falta publicar no npm.
- **Groq removido (Toto: «pode fazer as 5»):** `session-distill`, `compact` e `digest`, em `src` e `dist` (o `dist` bate
  linha a linha com o que o `tsc` emite, salvo um comentário de tipo). `session-distill.groq` tinha 21/21 falhas
  (13/09 → 11/11); `consolidate` já tinha saído em 24/10. `GROQ_API_KEY` saiu do `.env`; o gateway não citou Groq no
  journal desde 14/10 nem no log de hoje. Backups: `/root/_archive/a6-groq-pre-20261113.tgz`, `a6-index-pre-20261113.tgz`,
  `env-pre-a6-groq-20261113`.
- **Seletor:** `distillWithGemini` devolve `ok | empty | no_key | http_error | network_error | no_text | bad_json`, e a rodada
  imprime `[DISTILL] Blocks by outcome: {…}`. O que entra no banco não muda (o Groq nunca acertou). Smoke isolado:
  sem chave → `no_key`, chave inválida → `http_error`, chave real → `ok` com 2 memórias.
- **Não feito de propósito, até a leitura do shadow (01/12):** mudar o comportamento na falha. Hoje um bloco com erro
  conta como sessão processada e não volta; tentar de novo mudaria o braço de produção que o shadow do C2 compara.
- **Resíduo fora do nox-mem (openclaw-vps):** o plugin `groq` segue `enabled` no `openclaw.json`, há entrada Groq no
  `relay-proxy` e modelos Groq nos `models.json` dos agentes. Sem a chave, ficam inertes; tirar é decisão do Toto.
- **Commit `5824bee7` no nox-workspace levou 16 arquivos a mais** (briefs, `session-context.json`, sqlite e `.seal` dos
  agentes): erro meu de pathspec vazio. É o estado que o auto-commit das 02:00 gravaria; nada se perdeu; já está no remoto.
- **Conferir em 14/11:** no log do `end-of-day`, a linha `Blocks by outcome` — qualquer coisa além de `ok`/`empty` é a
  primeira medida das causas.
- ~~**Próximo no A6:** tag do pré-registro do shadow (#673)~~ (já existia desde 08/11; ver 14/11); depois, janela + C2
  como opção experimental no npm.

## ▶ Quarta 11/11, 11h BRT — chave `../agents/…` era symlink; produtor consertado no código e 83 fontes migradas

- **Causa (corrige a leitura de 08/11):** `/root/.openclaw/agents/{nox,atlas,boris,cipher,forge,lex}` são symlinks para
  `workspace/agents/<a>`. A chave do nox-mem era `relative(WORKSPACE, caminho dado)`, sem resolver symlink, então o mesmo
  arquivo ganhava `../agents/…` quando ingerido pelo link. Produtores: cron `end-of-day` do gateway (passo 5b, desde 06/11)
  e `cipher-weekly-full`. Não era resíduo: crescia toda noite.
- **Conserto no código (decisão do Toto: «codigo»):** `sourceKeyFor()` resolve symlink dos dois lados (arquivo apagado: o
  ancestral mais fundo que existe) e virou a definição única em ingest, router, entity, watch, reindex e tombstone.
  Upstream nox-mem#64 (654 testes; os 2 novos morrem quando a chave volta ao `relative` cru). Produção: patch idêntico em
  `src` e `dist` (`lib/source-key.{ts,js}` + 12 arquivos), `tsc --noEmit` limpo, smoke em workspace isolado, `nox-mem-api` e
  `nox-mem-watch` reiniciados. Backup: `/root/_archive/source-key-pre-20261111.tgz`. Medido antes: no banco principal e nos
  6 bancos de agente, só as 83 chaves-alvo mudam.
- **Migração (Toto: «pode»):** `/root/nox-migrate-symlink-keys-2026-11-11.mjs`, dentro do `withOpAudit` (snapshot
  `pre-op/migrate-symlink-agent-keys-1111-main-20261111134615-…db`). Troca de chave por `UPDATE`, que preserva ids,
  embeddings e referências: 687 chunks renomeados, 66 apagados (lado velho das 7 fontes que tinham as duas chaves; 0
  referenciados), `consolidated_files` 73 renomeados e 3 duplicados removidos. 12/12 invariantes ok, FTS `integrity-check`
  antes e depois. Total 63.946 → 63.880, cobertura de vetores 63.880/63.880.
- **Conferir em 12/11:** o `end-of-day` desta noite (02:30 UTC) não pode criar chunk com `source_file LIKE '../agents/%'`.
- **A6 mudou:** o Groq sai do `session-distill.ts` em vez de ser consertado (Toto: «groq nao usamos - nem deveria ter»).
- **Próximo:** A6.

## ▶ Terça 10/11, 19h50 BRT — A4 no ar: prazos no morning report; disco da VPS de Pesquisa limpo

- **A4 feito (openclaw-vps#84, em produção):** o morning report das 06:30 UTC ganhou o bloco «Prazos (14d)», com uma
  linha por obrigação do relatório semanal mais novo do `lex-prazos-semanal.sh` que vence em até 14 dias, inclusive as
  vencidas que o relatório ainda lista. Leitor em `infra/scripts/prazos-linhas.py`. Relatório ausente, com mais de 8 dias
  ou com item numerado sem data legível vira linha 🟡, nunca «nenhum prazo». Teste com 8 casos sintéticos
  (`infra/tests/test-morning-report-prazos.sh`); as 3 mutações do leitor morrem. Rodado a seco na VPS sobre o relatório
  de 09/11: 2 linhas, ambas vencidas (30/10 e 02/11). Backup do script anterior:
  `/root/.openclaw/scripts/morning-report.sh.bak-pre-prazos-20261110`.
- **Teste de duas semanas (D-2026-11-08 #6):** primeiro post com o bloco em 11/11; relatórios novos em 16/11 e 23/11.
  **Em 24/11, perguntar ao Toto** se as linhas mudaram alguma ação. Sim ⇒ o lado pull tem consumidor; não ⇒ fecha.
- **VPS de Pesquisa:** a sessão do 7_problems liberou ~15 GB de backups do nox-mem em 09/11. Em 10/11 o tar
  `paper-experiments-2026-05-24.tar.gz` (4,2 GB, quase todo venv) virou `…/paper-experiments-2026-05-24-sem-venv/`:
  24 arquivos, sha256 iguais aos do tar, com `SHA256SUMS`, a lista do tar original e os 136 pacotes do venv. O snapshot
  do §4.7 do Paper 1 está lá. 🔴 **Perda por erro meu:** os manifests `e2026*.db.manifest.json` de 26/07 a 23/08 em
  `/var/lib/nox-mem/epochs` foram apagados por indicação minha; eram a única cópia. Os 8 `t6-b0*` ficaram.
- **Ainda esperando:** suporte do GitHub (o hash antigo ainda serve o arquivo em 10/11: HTTP 200) e o XERJ.
- **Próximo:** migração das 89 notas com chave `../agents/…`; depois o A6.

## ▶ Domingo 08/11, 21h45 BRT — purga pedida ao GitHub; XERJ avisado; site corrigido

- **GitHub:** ticket de purga enviado às 21h35 (conta totobusnello, resposta para lab@generantis.com.br): GC no servidor,
  cache e refs de PR. O assistente do GitHub confirmou que essa limpeza exige o suporte. **Até lá o hash antigo ainda abre os
  arquivos** (conferido: `c39bfe33…/eval/golden-queries-v2.jsonl`).
- **XERJ Corpus Hub:** fixou o repositório inteiro em `c39bfe33`, commit que tem 9 dos 14 arquivos, e o destaque deles é
  uma das mudanças removidas. Resposta ao fundador no fio de 27/10 (lab@nuvini.ai) **enviada pelo Toto em 08/11, 21h35**: pede
  para refixarem no `main`, apagarem a cópia e trocarem o destaque. Falta conferir a página deles quando responderem.
- **Próximo (segunda 09/11):** A4, a linha de prazos no relatório da manhã; depois a migração das 89 notas com chave
  `../agents/…` e o A6. Esperando a resposta do suporte do GitHub (lab@generantis.com.br) e a do XERJ.
- **labf.bio:** 6 links para hashes antigos (Papers B, C, D, E, 3 e o XERJ) trocados no site-labf#67, com os links novos
  conferidos no GitHub. **Mergeado em 08/11, 21h40** com o ok do Toto; no ar, as 5 páginas de paper apontam para os
  commits novos e nenhuma das 56 páginas do sitemap tem hash antigo.

## ▶ Domingo 08/11, 21h45 BRT — histórico público reescrito (A2); shadow passa a ser a v1.1

**Feito:** os 14 arquivos com dado privado saíram de todo o histórico público (D-2026-11-08c,
`docs/HISTORY-REWRITE-2026-11-08.md`). Mudaram os hashes de 13 tags de pré-registro; as tags de antes de
22/10 (Paper 1, datanote, Paper 2) ficaram iguais. Os originais estão no espelho privado
`totobusnello/memoria-nox-pre-rewrite-2026-11-08` e no bundle em `~/Backups/memoria-nox-pre-rewrite-2026-11-08/`.
O shadow do C2 segue com a semente registrada (1791502125), agora pela tag `paper-d-shadow-prereg-v1.1`.

**Outros clones:** quem tem um clone antigo do memoria-nox (outra máquina, outra sessão) precisa de
`git fetch --force --tags && git reset --hard origin/main` e **não** pode dar push de branch antiga
(devolveria os arquivos). O ponteiro do submódulo no `~/Claude` precisa de bump.

**Pendente do Toto: pedir ao GitHub a purga das páginas de PR em cache.** Em
https://support.github.com/contact → «Remove sensitive data», texto sugerido:
> I rewrote the history of the public repository totobusnello/memoria-nox on 2026-11-08 with git
> filter-repo to remove files containing third-party data. Please remove cached views and dereference
> the old commits from pull requests. The paths removed are listed in docs/HISTORY-REWRITE-2026-11-08.md
> in the repository. The first affected commit is cae2e103b58b6e5eeda83a67185b72ddfca0b1d2.

## ▶ Domingo 08/11, 20h45 BRT — A3 fechado; OpenReview bloqueado; reescrita do histórico em análise

**Decisões do Toto (20h29):** «reescrever» (A2, histórico privado); «fazer os itens do a3»;
«openreview nao consegui a conta infelizmente».

**A3 feito:**
- **(a) retenção:** a memória destilada nunca decai, e agora isso está escrito: `retention_days =
  NULL` explícito no INSERT do distilador e `distilled` fora do backfill de 90 dias. No npm, nox-mem#62
  (teste novo, mutação confirmada; entra na próxima versão publicada). Em produção, o `src` e o `dist`
  receberam patch idêntico, sem rebuild (`5c1a0b1a` no workspace). Backfill conferido num banco em
  memória. Comportamento inalterado. O discurso de «retenção/esquecimento» passou a dizer que a
  retenção é só a meia-vida da recência e que nada é apagado por idade.
- **(b) abstenção:** o `COMPARISON.md` e o `COMPETITIVE-POSITIONING.md` vendiam o 83% de abstenção do
  LongMemEval (harness) como recurso; agora separam isso de `model_abstained` (produto, desde 27/10) e
  do piso de suficiência da evidência (não construído).
- **(e) L4:** os números (95,8% P/R, 80% menos Gemini) saíram do README e do rascunho do blog; a
  variável `NOX_L4_REGEX_ENABLED` saiu da tabela de configuração.
- (c) e (d): ver a entrada das 20h30.

🔴 **Não rodar `npm run build` no `tools/nox-mem` de produção.** O `src/mcp-server.ts` de lá não importa
`mcp-instructions` (o T2 só existe no `dist/`). Um rebuild sobrescreve `dist/mcp-server.js` e tira o T2
sem erro nenhum. Mudança em produção: patch idêntico em `src` e `dist`, até a 3.10.0 ser portada.

**A7:** bloqueado, sem conta no OpenReview não há TMLR. Rota alternativa a decidir.

**A2, reescrita:** antes de executar, achei um custo que não estava na recomendação. O primeiro
commit com dado privado é de 22/10, então 158 commits mudam de hash, e com eles **13 tags de
pré-registro** (Papers A, B, B2, D, shadow do D, E e as sete do Paper 3). Esses hashes estão citados
nos papers depositados e nos compromissos de congelamento; a semente do shadow do C2 é o hash da tag; os
scripts da cadeia conferem commit por hash. Opções levadas ao Toto em 08/11.

## ▶ Domingo 08/11, 20h30 BRT — 3.10.0 publicada; tag do shadow do C2; R1 desligado e A3 (c, d) aplicados em produção

**Feito hoje à noite:**
- **npm:** `nox-mem@3.10.0` é `latest` (aprovada pelo Toto); smoke do registry ok (`compact` sem
  `--destructive` sai rc=2; sem `@xenova`, sem L4/reranker no pacote).
- **A6, tag do pré-registro:** `paper-d-shadow-prereg-v1.0` em `6ac8272d` (#717), semente
  `0x6ac8272d`. **Contagem semanal na produção:** cron `c2-shadow-count`, domingo 12:31 UTC
  (openclaw-vps#81), rodando o `s-count.py` da tag extraído com `git archive` (sha256 conferido).
  Primeira contagem, 08/11 23:12 UTC: 53 registros, **49 blocos elegíveis de 14 sessões**; regra de
  parada longe (300 de 100). Só contagens. Falha alerta no Discord (negativo testado).
- **A3, R1:** shadow do R1 desligado. O drop-in `r1-recency-shadow.conf` do `nox-mem-api` foi para
  `/root/.openclaw/disabled-dropins/`; a API foi reiniciada e o brief das 23:22 UTC saiu normal; o
  log do shadow está parado desde 23:07.
- **A3 (c), `npm test` de produção:** as 14 falhas eram 6 `.js` de testes que o `tsconfig` exclui
  mas que tinham ficado no `dist/`. Saíram com mais 6 órfãos sem fonte (`focus`, `reason-boost` e
  os dois diretórios `bak` de abril), movidos para `/root/.openclaw/disabled-dist/nox-mem-2026-11-08/`.
  Numa cópia isolada: 22 → 8 falhas. As 8 restantes vêm do isolamento: o guarda de caminho do
  op-audit recusa fora de `/root/.openclaw`, e sem a variável de workspace passam 7/7. **Ficam no
  `dist/`, de propósito:** `mcp-instructions.js`, que é o T2 (importado pelo `mcp-server.js`; o `src/`
  de produção não tem o `.ts`), `ocr-batch.js` (usado por scripts) e `reranker.js` (pré-aquecimento
  do `api-server.js`; sai quando a 3.10.0 for portada para a produção).
- **A3 (d), notas com o bloco falso:** eram 22 notas diárias. As 4 que eram só o modelo saíram do
  disco; nas outras 18, saíram só as três linhas falsas (versão, contagem de plugins, «nenhuma
  tarefa»). Originais em `/root/_archive/template-block-daily-notes-20261108.tgz`. No banco, os 9
  chunks com o bloco eram de 9 notas do nox de outubro sob a chave antiga `../agents/nox/memory/…`.
  Reingeridas, entram na chave canônica `agents/…`, e as 48 linhas antigas saíram por
  `/root/nox-purge-legacy-nox-notes-2026-11-08.mjs` (`ops_audit` 418, snapshot em `pre-op/`, 7/7
  invariantes). O banco está com 0 chunks com o bloco.

**Achado novo, fora do escopo de hoje:** a chave antiga `../agents/<agente>/memory/…` ainda tem **89
fontes e 715 chunks**. O ingest atual normaliza para `agents/…`, então reingerir uma dessas notas
duplica em vez de substituir, e já havia **7 fontes duplicadas** antes de hoje. Precisa de uma
migração de chave, com dry-run e snapshot. Ainda sem item no ROADMAP.

**Próximo:**
1. A2, histórico privado: falta a decisão do Toto (aceitar e registrar, ou reescrever).
2. A3: (a) retenção (`NULL` explícito, `distilled` fora do `ELSE 90`), que é mudança de código no
   npm e em produção; (b) separar a abstenção no discurso; (e) tirar do README os números do L4.
3. A4, prazos no morning report; A7, conta do OpenReview e passe do manuscrito do Paper 1 contra a
   auditoria de 08/11.
4. 15/11 09h47: relatório de uso real do T2. Domingo 15/11 12:31 UTC: segunda contagem do shadow
   (conferir a linha nova em `counts.jsonl`). 18/11: snapshot do H-A2.

## ▶ Domingo 08/11, 17h40 BRT — ROADMAP v7 aprovado; nox-mem 3.10.0 aguarda aprovação no npm

**Estado.** O `docs/ROADMAP.md` é a **v7** (aprovada pelo Toto; decisões em `DECISIONS.md`
**D-2026-11-08b**, cortes em NÃO FAZEMOS #35–#40). No npm, a **3.10.0** está em *stage* (id
`71590568-3604-4d26-a030-509467a092cd`): `compact` recusa sem `--destructive`, saem L4, reranker e
`@xenova/transformers`. Publica quando o Toto rodar `npm stage approve <id>` num terminal comum.

**Próximo, na ordem da fila AGORA do ROADMAP v7:**
1. Histórico privado (A2): decisão pendente do Toto (aceitar e registrar, ou reescrever).
2. A3 em produção: desligar o shadow do R1; os 14 `.js` órfãos do `dist/`; as 22 notas com bloco
   falso; retenção (`NULL` explícito, `distilled` fora do `ELSE 90`).
3. Relatório de prazos no morning report (A4); tag do pré-registro do shadow do C2 (A6); conta do
   OpenReview (A7).
4. 15/11 e 18/11 seguem como abaixo.
5. Gerar a rastreabilidade do inventário de 08/11 (cada ID → destino → razão → gatilho).

## ▶ Domingo 08/11, 15h40 BRT — nox-mem 3.9.1: «quando buscar» nas `instructions` do MCP; próximos passos

**Estado.** nox-mem **3.9.1** é `latest` no npm. Com `NOX_MEM_SCOPE` definido, o servidor MCP manda
nas `instructions` o texto que passou na avaliação (T2); sem escopo, não manda nada. Em produção: o
Claude Code do Toto recebe o T2 com escopo (frase num `.env` não versionado do host); os agentes do
OpenClaw estão com `NOX_MEM_INSTRUCTIONS=off`. A skill `nox-mem-memory` está **arquivada**. Decisão
e números: `DECISIONS.md` **D-2026-11-08**.

**Quando voltarmos, nesta ordem:**
1. **15/11 (sáb), 09h47** — sai sozinho o relatório de uso real (launchd no Mac). Aplicar a regra
   pré-registrada: «agora busca» se ≥ 20% das sessões novas buscam e +15 pp sobre antes (n ≥ 20);
   «ansioso demais» se > 80% buscam ou a mediana devolvida passa de 20 mil caracteres. Ler 10
   buscas à mão para a qualidade. Linha de base: 278 sessões, 0 buscas.
2. **Escrita** — nenhum texto fez o agente gravar decisões (0/30). Candidatos: hook que propõe
   `nox_mem_decision_set` quando uma decisão aparece, ou resultado de tool que peça o registro.
3. **Agentes do OpenClaw** — rodar o T2 neles como experimento pré-registrado, só depois do (1).
4. **Escopo derivado do banco** — testar contra a frase escrita à mão; é a rota para quem instala
   pelo npm e não configura nada.
5. Opcional: nota de dados da avaliação.

**Linha de papers proposta (08/11, nada decidido): o USO da memória pelo agente**, o lado que os
papers de construção (B, B2, C, D, E, Memory Tax) não cobrem:
- **A memória que o agente nunca consulta**: o texto de «quando buscar» funciona nas `instructions`
  do MCP, e não na `description` da tool; o escopo corta o falso gatilho; cortar a saída da busca
  em 200 caracteres limitava qualquer ganho. Os dados existem e foram pré-registrados. Pode virar
  nota de dados depois de 15/11.
- **Memória empurrada não é lida, puxada não é pedida**: estudo de campo com o que já foi medido
  (0 buscas dos agentes, 7a com 0 de 9.398, 7b) mais o antes/depois de 15/11.
- **Escrita**: depende de um braço que funcione, já que 4 deram nulo.
- **Escopo como variável**: escopo derivado do banco contra frase escrita à mão, em mais de um
  modelo e de um cliente. Custo estimado de US$ 100 a 300, com pré-registro antes de gastar.

## ▶ Terça 03/11, 11h BRT — v1.1 do pré-registro PUBLICADA e o estágio 1 RODANDO

**v1.1 [`10.5281/zenodo.23914868`](https://doi.org/10.5281/zenodo.23914868)** (13:41 UTC, `is_latest`,
4 de 4 arquivos públicos batem com o pacote) · concept `10.5281/zenodo.23716612` · tag
`paper3-prereg-v1.1` → `f920303` (#622). **Emenda feita antes de qualquer braço.**

**Por que existe:** o gbrain-evals (W8, mesmo `longmemeval_s_cleaned.json`, sha256 idêntico) exclui
30 perguntas de abstenção; o nosso §11.1 dizia 0 — `lme-census.py` olhava `_abs` em `question_type`,
o sufixo está em `question_id`. Corrigido com controle positivo; as 30 saem de tudo. A §12 fixa o
que o §11 deixava ao runner: seed `20261103` (`stage1-manifest.json`, `--check`), smoke declarado
de 8 instâncias (universo do estágio 2 = **462**), servir a memória, os controles com limiar, o
contrafactual com **31** elegíveis (não 40), preflight do juiz contra aceitar abstenção, juiz da
2ª família em toda linha. Runner `lme-run.py`, análise keyless `lme-analyze.py --check`.

**Smoke** (`paper3-construction/runs/smoke-2026-11-03/`): 0 blocos falhos, preflight 0/16 nos dois
juízes, piso e positivo passam, **negativo falha 2/8** — pergunta ordinal que o servir por
importância embaralha; limiar mantido e falha declarada (§12.2.1).

**Estágio 1:** `tmux paper3-stage1` no Mac, saída em
`~/Claude-worktrees/memoria-nox/paper3-amendment-v1-1/.job_logs/stage1/`, teto US$ 40, ~US$ 16–20
medido no andamento (o "US$ 108" abaixo é da v1.0: o bloco custa 1/5 e a §12.4 reutiliza a
destilação). Ao terminar: `python3 -I paper3-construction/lme-analyze.py <saída>`; regra de parada
do §11.4 (IC todo acima de +5 pp ⇒ para). **Chave OpenAI do Mac trocada hoje** (a de 20/07 dava 401).

**Lacunas do Kimi (régua PT-BR):** as linhas por query da v3 em `/var/tmp/score-v3-161128/` foram
**apagadas** (o audit dizia que ficavam). Refeito como "um ranking de hoje, dois golds" —
`audits/2026-11-03-one-ranking-two-golds.{sh,py}`.

---

## ▶ Terça 27/10, 23h30 BRT — o pré-registro do paper 3 está PUBLICADO, e a corrida é a próxima ação

**DOI [`10.5281/zenodo.23716613`](https://doi.org/10.5281/zenodo.23716613)** · concept
`10.5281/zenodo.23716612` · tag `paper3-prereg-v1.0` → `23ee59f` · card em
[labf.bio](https://www.labf.bio/papers/construction-before-search).

**Publicado ANTES de qualquer braço rodar.** Nada foi executado sob este plano. A tag congelou:
um DOI público a cita, então ela não se move mais — mudança agora é versão nova do registro.

**▶ PRÓXIMA AÇÃO: o estágio 1.** n=200, α=0.03, **US$ 108**, ~6 h a 8 concorrentes. Até US$ 297
se o estágio 2 (500 instâncias, α=0.02) rodar. **Só sob pedido do Toto.**

### O que o plano pode e não pode decidir, para não ser relido errado

| | |
|---|---|
| primário | efeito **total** de consertar janela + prompt. 99,6% de poder em n=500, 80,8% em n=200 |
| secundário | a **interação** (13,0 pp). 78,1% no corpus inteiro — declaradamente sem poder |
| nulo substantivo | encadeamento **serial**, que prevê +0,4 pp contra os +13,0 pp medidos — 33× |
| 🔴 o que NÃO faz | **nenhum resultado refuta a tese mostrando que o reparo não faz nada.** Em n=500 nenhum IC é estreito o bastante para limitar o efeito perto de zero; equivalência exigiria n≈2.106 |

### Como o documento chegou aqui, em um parágrafo

Três famílias adversariais leram antes do depósito, e **cada uma achou defeito que as anteriores
introduziram**. Codex e DeepSeek moveram o primário (o poder dimensionava a interação com o efeito
total). GLM achou sete, e o pior era meu, do mesmo dia: a margem de equivalência que eu tinha
acrescentado para tornar a tese refutável era **inalcançável em qualquer n do corpus** — e o
`estimand-and-power.py`, escrito no mesmo dia como gate contra essa classe, não viu, porque media
**poder** (detectar um efeito) e não **limite** (bound). Hoje a seção 6 faz essa conta, com mutação
testada. Audits: `audits/2026-10-27-codex-and-deepseek-on-the-prereg.md` e
`audits/2026-10-27-glm-on-the-final.md`.

⚠️ **Duas famílias não entregaram** e o motivo não foi a voz: grok morreu três vezes no tempo de
parede (~60 KB não voltam em 480 s), gemini não chegou a invocar o runner em 2 h. E o
`verify-vozes-http.sh` diz `ok` com a conta **sem saldo** — o predicado dele é autenticação, e
saldo só aparece com key válida, que ele nunca manda.

### Pendências herdadas, nenhuma bloqueia a corrida

- conserto do destilador (see-once + prompt) e `retention_days` explícito — **depois** da corrida
- duas lacunas do Kimi em aberto: efeito **por query** da duplicação; estabilidade dos rankings v2→v3
- `/root/.openclaw/reports/prazos/prazos-2026-10-26.md` nunca lido

---

## ▶ Terça 27/10, 11h05 BRT — régua PT-BR: o gate era vermelho PARA SEMPRE, e 9 queries estavam fora na direção que nos favorece

Audit `audits/2026-10-27-ptbr-ruler-the-gate-and-the-eleven.md`. Custo **zero** (tudo read-only; nenhuma
chamada ao caminho de busca ⇒ nenhuma linha de telemetria, nenhum bump de `access_count`).

🔴 **Primeiro, correção do meu próprio relato.** Toda lista de próximos passos desde 22/10 dizia que a
régua tinha **«43 de 97 do gold confirmados»**. **Esse número não existe em audit, artefato nem
medição nenhuma.** O estado real: **55 de 66 queries aceitas**, **91 de 95** entradas de gold
resolvendo hoje, 23 negativas. 43/97 lê-se como régua quebrada; 55/66 com 91/95 resolvendo é régua
saudável. Usei o número inventado para argumentar prioridade em quatro listas.

**A decisão de chavear por âncora foi paga por um evento.** O resolvedor deu **0 não resolvidas** e os
ids dos entity files **mudaram** (o gold grava `chunk_id` 116814; hoje os chunks de lá são 227xxx) ⇒
houve re-ingest, e a chave da v1 teria morrido nele enquanto a âncora sobreviveu.

🔴 **Mas o gate saía 1, e sairia para sempre.** As 4 ambiguidades são todas `frontmatter`+`compiled` do
mesmo arquivo de entity — `ingestEntityFile()` emite exatamente um de cada e os textos se sobrepõem
**por construção** (invariante no CLAUDE.md §6). Não é decadência e nunca vai passar. O resolvedor
tratava isso igual a âncora morta ⇒ gate permanentemente vermelho, e gate sempre vermelho por motivo
conhecido é gate que se aprende a pular.

**Conserto: partir a ambiguidade por predicado COMPORTAMENTAL — a coluna `section`, não o caminho.**
`ambiguous_structural` (exatamente 2 hits, sections exatamente `{frontmatter, compiled}`) ⇒ **todos**
os hits entram como gold e **não** falha; qualquer outra ambiguidade e `unresolved` continuam fatais;
`moved` nunca falha (é a âncora funcionando). Guardar os dois em vez de escolher é deliberado: quem
devolve qualquer metade achou a informação, e punir por qual metade é o mesmo erro do check de 8
palavras, retirado em 26/10.

⭐ **E o gate afrouxado tem prova de que ainda morde.** `--selftest` injeta duas mutações e exige exit
!=0: âncora morta → `unresolved=1` **PASS**; ambiguidade não-estrutural (897 hits num arquivo) →
`ambiguous` **PASS**. Guarda afrouxada sem teste de mutação é indistinguível de guarda removida.
Hoje: **exit 0**, com os 4 casos estruturais nomeados na saída.

🔴 **Segundo achado: as 11 queries sem gold estão fora na direção que nos favorece.** Todas têm
`gold = []` — nunca receberam gold. Mas o motivo as divide, e dá para testar sem modelo: perguntando
se o corpus cobre o termo distintivo de cada uma, **9 das 11 são sobre tópicos que o corpus TEM**
(`cross-search` 11 chunks · `kg-build` 17 · `Cipher` 2.762 · `rotacion` 30 · `graphify` 24 ·
`reindex` 128 · `OpenClaw` 2.278 · `triplic` 32) e o pool profundo (BM25 top-40 ∪ KNN top-40) não
trouxe nada que o oráculo aceitasse. **Descartá-las remove justamente onde o retrieval falhou mais
feio.**

| | publicado (n=55) | as 9 como zero-hit (n=64) |
|---|---|---|
| nDCG@10 estrito | 0,2428 | **0,2087** (−14,1%) |
| nDCG@10 pooled | 0,5114 | **0,4395** (−14,1%) |
| zero-hit | 29/55 = 52,7% | 38/64 = **59,4%** |

⚠️ **É limite, não correção**: cobertura de tópico não é cobertura de resposta — 2.762 chunks com
«Cipher» não significa que algum responda *como Lex e Cipher se complementam em incidents*. A leitura
honesta é que **as duas pontas do intervalo publicado são até 14% otimistas**, e um passe de oráculo
sobre as 9 (construir gold onde houver resposta, promover a negativa onde não) resolve. ~US$ 0,05.

**Entregue: as 2 não cobertas viraram negativas.** Q93 `kg-reclassify` e Q94
`RELATION_TYPE_TO_REASON` passam o critério do `golden-negatives-v1` verificado de três formas com
controle positivo — raw=0, FTS5=0, kg_entities=0, e os controles `kg-build` (17/19) e `reindex`
(128/126) corretamente **recusados** como negativas. E os radicais existem (`reclassify` em 10
chunks, `RELATION_TYPE` em 7) ⇒ são a negativa **provocadora**, com vizinho plausível puxando, que é
o caso `recusa_com_vizinho`. `eval/golden-negatives-v2.jsonl`, 25 entradas. **v1 não foi tocada** — é
o artefato em que a linha de base de abstenção do item 8 (0,7826 / 0,3200) foi medida.

**Fica aberto:** o passe de oráculo sobre as 9 (decide se o −14,1% é real); a concordância
juiz-contra-humano numa amostra, que é o passe do artifact e só o Toto pode fazer; e as 4
`quote_unverified`, que o mesmo passe resolveria.

---

## ▶ Terça 27/10, 10h40 BRT — 🔴 CORREÇÃO: o fator janela não tem variância em 182 de 194 sessões

`audits/2026-10-27-window-variance-correction.py` + adendo em
`audits/2026-10-27-neither-cause-explains-it-alone.md`. Custo zero (recomputa de rótulos salvos).

**Achado ao escrever o CÓDIGO do pré-registro, não o plano** — e é a única razão de ter aparecido
antes de existir um DOI. O fator janela é a fração da sessão que o construtor viu. **Em 182 das 194
sessões elegíveis essa fração é ≥ 0,95**: o construtor viu praticamente tudo, logo W0 e W1 são o
**mesmo braço** e o fator é inestimável ali por construção. Dos 99 pares da corrida, **43** estão
nessa condição e entraram na média de todo modo.

**O limite, que é a metade mais importante.** A unidade de inferência é a **sessão**, não a pergunta:

| figura | pares | **sessões** |
|---|---|---|
| headline, todos os braços | 99 | **17** |
| faixa `50-200k` | 7 | **1** |
| faixa `200k-1M` | 40 | **5** |
| **a interação** (exige a janela variar) | 56 | **8** |

Os audits diziam "20 sessões, 99 perguntas". A interação repousa em **oito**, e a linha de 50–200k em
**uma**. Mesma classe do estrato de severidade que repousava numa família do painel — e não estava
declarada.

**E o viés, na outra direção: tudo foi SUBESTIMADO.** Restrito aos 56 pares onde a janela varia:

| | publicado (99) | **janela varia (56 pares, 8 sessões)** |
|---|---|---|
| memória como construída | 42,4% | **30,4%** |
| gap a fechar | 46,5 pp | **58,9 pp** |
| só a janela | +4,0 pp = 8,7% | **+10,7 pp = 18,2%** |
| só o critério | +4,0 pp = 8,7% | +3,6 pp = 6,1% |
| **as duas** | +21,2 pp = 45,7% | **+35,7 pp = 60,6%** |
| **interação** | +13,2 pp | **+21,4 pp** |
| D_full vs bm25_iso | 63,6% vs 63,6% (empate) | **66,1% vs 60,7% (memória à frente)** |

⚠️ Recomputação **post-hoc sobre dado já visto, não é confirmação** — é a leitura correta da amostra
que temos, com n=8 sessões, e entra porque os números publicados estavam errados numa direção
declarada, não porque o número maior seja preferível.

**O controle que torna a partição legível, e passa:** onde a janela é plana, os dois níveis têm de
coincidir — critério antigo 55,8% vs 53,5%, critério novo 62,8% vs 60,5%, 2,3 pp nos dois. Se
tivessem divergido, a partição estaria medindo outra coisa.

🔴 **E o plano de pré-registro fica NÃO DEPOSITÁVEL.** O §4 pede 60 sessões, 15 por estrato.
Disponível: `<50k` 185 · `50-200k` **3** · `200k-1M` **6** · `>1M` **0**; e **janela varia em 12**,
das quais **8 já foram usadas**. A faixa onde o efeito vive tem **nove sessões no corpus inteiro**.
Corrida confirmatória aqui reusaria as sessões que geraram a hipótese.

**Redesenho proposto, §10 do plano — decisão do Toto.** Recomendação: **duas pernas.** A existência e
a magnitude da janela são fato sobre **produção** e só lá se mostram (observacional, 12 sessões,
resultado de existência). A **interação** é claim quantitativo e precisa de n e de fator
**manipulado**: estimá-la num corpus **público** com a janela truncada sob nosso controle — o que dá
n, dá fator manipulado e dá **reprodutibilidade por terceiros**, resolvendo junto o problema de
release. ⚠️ Com a ressalva de declarar que a janela truncada é **nossa** truncagem: a de produção vem
de prune de 7 dias × lookback de 30 × teto de 50 sessões por corrida, e reproduzir essa forma em
bancada é escolha de modelagem, não detalhe.

---

## ▶ Terça 27/10, 10h15 BRT — braço D: NENHUMA causa explica sozinha, e as duas FECHAM o valor líquido

Audit `audits/2026-10-27-neither-cause-explains-it-alone.md`. Custo ~**US$ 0,48**.

**Isto corrige as duas leituras de hoje.** A da manhã chamou o see-once de mecanismo; a da tarde
chamou o critério de extração de mecanismo e a janela de questão de produto. Medido junto: **cada uma
explica 8,7% do gap e as duas juntas explicam 45,7%.** Não existe mecanismo único — existe
**interação**, e as duas atribuições anteriores davam a uma causa um efeito que exige as duas.

**O A/B:** `DISTILL_SYSTEM_V2` é o prompt do construtor com **um parágrafo** inserido, exigindo que
todo identificador da conversa seja copiado **letra por letra** (nome de arquivo, caminho, comando,
tabela/coluna, chave de config, porta, URL, canal, versão, valor) e dizendo que memória sem o
identificador não vale ser extraída. Blocagem, modelo, temperatura, filtro de importância e o **teto
de 10 itens** intactos — o teto é candidato próprio e fica fixo para o que mover ser atribuível.

| braço | entrada / prompt | acerta | calado | contradiz |
|---|---|---|---|---|
| A — oráculo *(controle)* | janela crua / — | 88,9% | 0,0% | 17,2% |
| **B — a memória real** | visível / ANTIGO | **42,4%** | 49,5% | 7,1% |
| C_visible — minha reimplementação | visível / ANTIGO | **42,4%** | 47,5% | 7,1% |
| D_visible | visível / **NOVO** | 46,5% | 39,4% | 13,1% |
| C_all | inteira / ANTIGO | 46,5% | 39,4% | 17,2% |
| **D_full** | inteira / **NOVO** | **63,6%** | 25,3% | 12,1% |
| D_iso — D_full no orçamento de B | inteira / NOVO | 48,5% | 43,4% | 7,1% |
| bm25_iso — RAG naive no orçamento de B | chunks crus | 63,6% | 24,2% | 15,2% |

**A interação é superaditiva, e é esse o achado:**

| o que muda | acerta | recupera | do gap de 46,5 pp |
|---|---|---|---|
| só a janela (C_all) | 46,5% | +4,0 pp | 8,7% |
| só o prompt (D_visible) | 46,5% | +4,0 pp | 8,7% |
| **as duas (D_full)** | **63,6%** | **+21,2 pp** | **45,7%** |

4,0 + 4,0 = 8,0 e juntas dão 21,2 — **interação de 13,2 pp**, maior que qualquer efeito principal. O
mecanismo é legível: instrução de carregar identificador só age sobre identificador que **está** no
bloco mostrado, e bloco que contém o identificador não serve se o critério o descarta. Cada conserto
é quase inerte sem o outro.

🔑 **E fecha a reivindicação de valor líquido.** Contra o RAG naive em 63,6%: B **−21,2 pp** ·
D_iso −15,2 pp · **D_full 0,0 pp**. ⇒ **o valor líquido negativo NÃO é propriedade de memória de
agente; é propriedade desta construção**, e dois ajustes — nenhum deles ideia nova — a empatam com
RAG naive sobre o texto cru. ⚠️ D_full recebe **2,41×** os caracteres de B (construtor que volta
produz mais memória; o braço B também recebeu todas as suas unidades). No orçamento estritamente
igual são **48,5%**, −15,2 pp. **Nunca citar o 0,0 pp sem o 2,4×.**

**A célula para a qual o prompt foi escrito moveu:** `context` **26,2% → 52,4%** (dobrou) e
`decision` 48,3% → 65,5% (passa o RAG). `lesson` 60,7% → 78,6%. `context` ainda fica 14 pp abaixo do
retrieval sobre o cru ⇒ critério **melhor, não resolvido**. Na faixa 200k–1M a memória vai de 27,5% a
**67,5%** e **ultrapassa** o RAG naive (62,5%).

**Controles:** ⭐ **fidelidade agora em acurácia** — C_visible (mesmo prompt, mesma entrada que o
construtor real teve) dá **42,4%** de acerto e **7,1%** de contradição, os números de B **exatamente**;
é isso que torna C e D legíveis, e a corrida anterior só podia mostrar volume (razão 1,17). **Controle
mecânico sem juiz**: identificadores sobrevivendo verbatim passam de **10,1% → 16,5%** (visível) e
**6,6% → 12,9%** (inteira) — a afirmação do prompt é de casamento de string e foi testada como tal,
antes de perguntar a modelo nenhum. Volume não colapsou (+8,5% de unidades). 0 de 563 blocos
falharam. D_full contradiz em 12,1%, **abaixo** do piso de 17,2% do braço A — **quarto dia sem
afirmar dano**.

⚠️ **Duas células em que a minha reimplementação não é fiel, declaradas em vez de alisadas:**
C_visible bate B no agregado e na contradição exatamente, mas dá 16,7% em `context` contra 26,2% de
B; e D_visible cai a 14,3% na faixa 50–200k contra 42,9% de B (n=7, três casos). A falta do dedup por
embedding é a causa provável. **Diferença per-célula desse tamanho está dentro do instrumento; o
agregado e a faixa 200k–1M não estão.**

**O que isto muda:** a tese do paper troca de forma e fica **mais forte** — não "memória de agente tem
valor líquido negativo", mas "**esta construção** tem, a causa é uma interação de janela e critério, e
consertar as duas empata". Resultado com mecanismo e remédio, em dado de produção. **Entregar as duas
ou nenhuma:** cada conserto isolado compra 4 pp e se leria como intervenção fracassada. E os números
dos dois audits anteriores de hoje **continuam válidos** — muda a **atribuição**, que nenhum deles
podia ver sem o outro braço.

---

## ▶ Terça 27/10, 09h30 BRT — braço C: o gap é EXTRAÇÃO, não a janela

Audits `audits/2026-10-27-the-gap-is-extraction-not-the-window.md` e
`audits/2026-10-27-the-insert-that-does-not-list-two-columns.md`. Custo medido **US$ 0,35**.

**A pergunta que isto fecha.** O valor líquido de −21,2 pp tinha duas causas indistinguíveis —
**extração** (o prompt perde o fato mesmo vendo o texto ⇒ o achado é do campo) ou **janela**
(o construtor nunca viu o texto ⇒ o achado é um defeito nosso). Publicar antes de separar seria
vender defeito de implementação como propriedade do campo.

**Braço C:** as mesmas 20 sessões re-destiladas da prosa **completa**, com o `DISTILL_SYSTEM`,
a blocagem, o modelo, a temperatura e o filtro `importance >= 0,5` do próprio construtor; mesmas 99
perguntas, mesmo juiz. 563 blocos, **0 falhas**. **872 unidades reais → 2.141 da prosa inteira =
2,46×**; em `9c75f331`, 19 → **480**.

| braço | acerta | calado | contradiz |
|---|---|---|---|
| A — oráculo *(controle)* | 88,9% | 0,0% | 17,2% |
| **B — memória como construída** | **42,4%** | 49,5% | 7,1% |
| C_iso — memória da sessão inteira, orçamento de B | 44,4% | 46,5% | 13,1% |
| **C_all — memória da sessão inteira, todos os 2,41×** | **46,5%** | 39,4% | 17,2% |
| bm25_iso — RAG naive, orçamento de B | **63,6%** | 24,2% | 15,2% |

🔑 **Consertar o see-once recupera +4,0 pp de um gap de 46,5 pp = 8,7%.** O tax residual contra o
oráculo é **47,7%** e o valor líquido contra BM25 fica em **−17,2 pp**. ⚠️ **Logo a leitura de hoje
cedo errou na ênfase, e na direção que nos favorecia**: o see-once parecia o mecanismo porque o valor
líquido acompanha o tamanho da sessão — e acompanha —, mas a dependência de tamanho é
majoritariamente outra coisa. **O defeito é o critério de extração.**

**Onde a sessão inteira ajuda, e onde não ajuda nada:**

| categoria | n | A | B | **C_all** | bm25_iso |
|---|---|---|---|---|---|
| `lesson` | 28 | 92,9% | 60,7% | **75,0%** | 67,9% |
| `decision` | 29 | 82,8% | 48,3% | **48,3%** | 55,2% |
| **`context`** | 42 | 90,5% | 26,2% | **26,2%** | 66,7% |

🔑 **Mostrar a conversa inteira melhora a lição e não melhora NADA o detalhe de projeto.** `context`
fica em 26,2% dos dois lados — nem um ponto. Isso resolve de quem é a culpa pelo `context`: o
construtor **lê** o turno e não guarda o nome. O `DISTILL_SYSTEM` pede *"contexto de projetos
relevantes (nomes, status, detalhes)"* e o modelo devolve o insight, não o caminho.

Na faixa 200k–1M, onde o see-once morde, C_all ganha **+15,0 pp** (27,5% → 42,5%) — a janela custa
memória real ali. E ainda termina 20 pp abaixo do RAG naive sobre o mesmo texto.

**Controles:** fidelidade (re-destilar o prefixo **visível** tem de reproduzir o B real) deu mediana
**1,17**, min 0,58, max 1,75 — minha reimplementação corre ~17% alta, na direção declarada (sem o
dedup por embedding); orçamento do C_iso em **0,971** com 0 pares acima; 0 de 563 blocos falharam.
⚠️ O 1,17 e a falta de dedup são a razão provável de C_all ficar 1,9 pp **abaixo** de B na faixa
<50k, onde os dois deviam ser idênticos por construção — e limitam a leitura: **diferença de dois
pontos está dentro do ruído deste instrumento, e o +4,0 pp do headline está perto dessa borda.** O
+15,0 pp da faixa grande não está.

**Achado lateral do outro item — a `INSERT` do destilador não lista duas colunas.** `memory_type` e
`retention_days` são **NULL em 6.898 de 6.898** chunks destilados. A categoria não está perdida: é
gravada no prefixo do texto e no `metadata` JSON, logo
`UPDATE chunks SET memory_type = json_extract(metadata,'$.category')` reconstrói tudo sem modelo.
`memory_type` **não tem leitor nenhum** no `src/` (único escritor é `consolidate.ts:490`), logo a
perda não tem sintoma hoje — vira perda no dia em que o retrieval tipado existir. Já
`retention_days` NULL ⇒ `resolveRetentionDays` devolve 0 ⇒ `recencyComponent` devolve **1,0**: o
componente de recência está **fixado no máximo, para sempre**, em 100% da memória destilada. 🔴 E o
código carrega a decisão **oposta** sobre a mesma coluna: `db.ts:437-452` faz backfill com `ELSE 90`
e é guardado por `WHERE retention_days IS NULL` — não alcança linha inserida depois dele. O
comportamento efetivo é **acidental**, mesma forma dos dois podadores do `pre-op`.

**E o `preference`**: ausente das perguntas porque o **gerador** não achou fato de preferência nas
janelas amostradas, não porque o construtor descarte a categoria. O corpus destilado não pode ser
conferido por coluna — o rótulo só existe no `metadata` e no prefixo.

**O que isto muda:** o achado de valor líquido é **do campo**, não defeito nosso de implementação —
sobrevive a dar a conversa completa ao construtor. Consertar o see-once é para o **produto** (15 pp
nas sessões grandes), não para o número. E a alavanca do `context` é o **prompt**, não a janela: um
`DISTILL_SYSTEM` obrigado a carregar identificadores verbatim é o único braço ainda não tentado, e é
onde todos os números apontam. **Terceiro dia sem afirmar dano:** C_all contradiz em exatamente
17,2%, o piso de falso positivo do braço A.

---

## ▶ Terça 27/10, 08h00 BRT — o VALOR LÍQUIDO da memória é NEGATIVO, e o mecanismo é see-once

Audit `audits/2026-10-27-net-value-and-see-once.md`. Custo medido **US$ 0,25** (respostas 0,2187 ·
juiz 0,0318 · smokes ~0,015; embeddings não passam pelo `tracked`, ~665k tokens não medidos).

**O número que o campo pede, e que ontem não podíamos dar.** As mesmas 99 perguntas, mesmo juiz,
mesmo `ANSWER_SYSTEM`. O braço B recebe **todas** as unidades de memória sem retrieval; os braços de
RAG recebem chunks do transcript cru recuperados pela pergunta, **truncados ao mesmo número de
caracteres que o B recebeu**.

| braço | acerta | vs B | calado | contradiz |
|---|---|---|---|---|
| A — janela oráculo no cru *(não é resultado)* | 88,9% | — | 0,0% | 17,2% |
| **B — memória, todas as unidades** | **42,4%** | — | **49,5%** | 7,1% |
| bm25_iso — cru, orçamento igual | **63,6%** | **+21,2 pp** | 24,2% | 15,2% |
| dense_iso — cru, orçamento igual | **64,6%** | **+22,2 pp** | 18,2% | 20,2% |
| bm25_k10 — cru, ~15k chars | 78,8% | +36,4 pp | 10,1% | 17,2% |
| dense_k10 — cru, ~15k chars | 79,8% | +37,4 pp | 4,0% | 20,2% |

🔑 **Valor líquido da memória: −21,2 pp contra BM25 e −22,2 pp contra denso, a custo de contexto
idêntico.** É o achado central do Memory Tax (*"many dedicated memory systems underperform naive RAG
… negative net value"*) reproduzido em **produção**, que é a lacuna que nenhum paper do lote de 26/10
pode fechar. O controle de orçamento é imposto em código e tem `assert`: agregado
`retrieved/memory` = **0,954**, e o primeiro smoke dava **3,56×** ao braço de RAG — reportar isso
seria reportar o orçamento.

**E piora monotonicamente com o tamanho da sessão**, com o oráculo parado em ~90%:

| prosa final | n | A | B | bm25_iso | valor líquido |
|---|---|---|---|---|---|
| < 50k | 52 | 90,4% | 53,8% | 63,5% | **−9,7 pp** |
| 50–200k | 7 | 71,4% | 42,9% | 71,4% | −28,5 pp |
| 200k–1M | 40 | 90,0% | **27,5%** | 62,5% | **−35,0 pp** |

**O mecanismo: `session-distill.ts:141-144`.** `SELECT id FROM session_distill_log WHERE
session_key = ?` → `continue`. A sessão é destilada na primeira vez que o cron a alcança, com o que
tinha naquele instante, e **nunca é revisitada**. Medido sobre as 684 sessões com os dois lados,
partindo a prosa pelo timestamp do turno em `processed_at`: fração vista mediana **100%** até 50k,
**72,1%** em 50–200k e **24,0%** em 200k–1M. 52 de 684 (7,6%) foram destiladas ainda crescendo. É
tax **operacional**, mesma família dos 259 nunca logados — invisível em bancada, onde o construtor
recebe o corpus uma vez, inteiro.

**Logo o 52,3% de ontem era piso CONTAMINADO por isso.** Separando as perguntas pela citação
verbatim estar ou não no prefixo visível ao construtor: 77 visíveis dão **A 89,6% → B 53,2% = tax de
40,6%**, e as 8 cuja evidência chegou depois dão **B 0,0%**. ⇒ **o tax de faithfulness honesto é
40,6%**, e o valor líquido nessa população limpa é **−13,0 pp**. ⚠️ O controle não é limpo: o braço A
difere 14,6 pp entre as duas populações, com n=8 — dois casos.

**A assimetria por categoria sobrevive e fica mais nítida** (população visível): `context` 90,0% →
**33,3%** (tax 63,0%) contra `decision` 26,3% e `lesson` 26,1%. E `context` é a **única** categoria
em que o retrieval sobre o cru ganha da memória de forma aberta — 70,0% contra 33,3%. Nas outras
duas empatam.

**A variação de 23× era minha, em dois lugares.** Hipótese de falha silenciosa de API **refutada**:
`provider_telemetry` tem **495 chamadas do destilador, 0 falhas**, `tokens_src='api'` em 100%. E
`9c75f331` não tinha 316 blocos (o loop **não quebra linha**, logo turno longo = um bloco grande):
tinha **84**, dos quais o destilador viu **4** — 18.999 de 631.998 chars = **3,01%**. Os 19 chunks
saíram de 4 blocos = **4,75/bloco**, contra a mediana do sistema de 5,0. O spread real é **3,8×**.
A reimplementação da blocagem é validada por fora: **469** blocos computados contra **495** chamadas
registradas pelo provider na mesma janela, razão 0,95.

Dois mecanismos descartados de graça: o **filtro de ruído** não pode ser (regra 2 devolve `false`
para texto ≥ 500 chars, e os 240 protótipos aprendidos somam **4 hits**); e o **fallback do Groq é
rota morta** — `session-distill.groq` tem **13 chamadas, 13 falhas (100%)** com a chave presente, e
`distillBlock` o escolhe por `geminiResult.length > 0`, que colapsa cinco causas de `[]` (sem chave,
non-2xx, sem texto, JSON inválido, **e o modelo corretamente não achou nada**) num só sinal.

**O predicado de dano segue reprovado pelo próprio controle**, segundo dia: o piso de falso positivo
do braço A é **17,2%** (ele leu a janela de onde a referência saiu, logo não pode contradizê-la); B
está em 7,1%, bm25 em 15,2–17,2%, denso em 20,2% — 3 pp acima de um piso medido com n=99, e 9 dos 17
flags de A trazem `contem` **e** `contradiz` juntos. **Nenhum braço é afirmado como respondendo
errado.**

**Controles que dispararam:** a prosa reconstruída batia 0/20 contra o `prose_chars` do replay-build
(o original junta turnos com `\n\n`, eu usei `\n`) → corrigido ao separador verbatim, 20/20 exato;
o orçamento a 3,56×; a partição deixando 502 de 1.186 sessões em bucket nenhum; e o **rótulo** que eu
dei a essa classe ("sem prosa") recusado pelo próprio controle, que contou 3.248 eventos de prosa —
são sessões de **cron**, excluídas com razão e nomeadas errado.

**Limites:** 20 sessões / 99 perguntas; `preference` continua sem gerar pergunta nenhuma, segundo
dia; os braços de RAG **não são o produto** (o sistema vivo não alcança o transcript cru — prune de
7 dias, só o archive guarda o passado), logo o que fica estabelecido é que a informação **sobreviveu
no texto cru**, não que um retriever implantável a alcance; e na faixa 200k–1M até o `k10` só traz a
evidência verbatim em 85,0–87,5%, logo parte do tax dele é recall próprio.

---

## ▶ Segunda 26/10, 22h40 BRT — frente 2 FECHADA: tax de faithfulness 52,3%, e concentrado em `context`

Replay do QA rodado. Audit `audits/2026-10-26-faithfulness-replay.md`. Custo total **US$ 0,13**.

**O número.** Sobre **99** perguntas cuja resposta o transcript cru comprovadamente contém, a
memória destilada responde **42,4%** contra **88,9%** do lado cru — tax de faithfulness de
**52,3% relativo**. É **piso** (ver limites).

**O achado acionável não é o agregado, é a assimetria por categoria** — e as categorias são as
quatro que o próprio destilador declara guardar (critério copiado verbatim do `DISTILL_SYSTEM`):

| categoria | n | A cru | B memória | tax | B calado |
|---|---|---|---|---|---|
| `lesson` | 28 | 92,9% | 60,7% | **34,6%** | 25,0% |
| `decision` | 29 | 82,8% | 48,3% | 41,7% | 37,9% |
| **`context`** | 42 | 90,5% | **26,2%** | **71,1%** | **71,4%** |

🔑 **O destilador guarda lição e perde detalhe de projeto.** Dos 42 casos em que o cru responde e a
memória fica calada, **27 são `context`** — nome de arquivo, caminho, comando, canal proibido. Uma
lição é autocontida e se lê como insight, logo sobrevive à extração; `active-tasks.md` e
`session-context.json` não.

Isso **explica mecanicamente** dois nulos que já tínhamos: os agentes não buscam no nox-mem (100%
das buscas canárias) e o brief não guia a 1ª ação (3 de 28, 0 de 10 nos decisivos). Memória com
insight e sem caminho de arquivo não guia ação nem se alguém a lesse.

**Duas previsões minhas que os dados recusaram**, e as duas vale registrar:
- **O bloco de 2.000 chars NÃO é o mecanismo.** `BLOCK_SIZE = 2000` sem overlap faria prever perda
  maior em evidência com span largo. Span 2.000-4.000 tem tax **37,5%** contra 52,6% do span
  <2.000 — direção oposta. A faixa >4.000 tem n=4 e o braço A em 50%, logo não sustenta leitura.
  Hipótese **não sustentada**, não refutada.
- **Evidência distribuída vai MELHOR**: tax 41,4% contra 57,6% da local. Também o oposto.

**O predicado de dano foi REPROVADO por controle dentro da própria corrida.** O braço A respondeu
lendo a janela de onde a referência saiu, logo **não pode contradizê-la** — e o juiz marcou A como
contraditório em **17,2%**. B marcou 7,1%, **abaixo do ruído do próprio predicado** ⇒ **nenhuma
evidência de que a memória minta**. E 9 dos 17 flags de A trazem `contem` **e** `contradiz` juntos:
os predicados não são exclusivos e o flag dispara por diferença de detalhe. A pergunta que mais
me interessava — silêncio ou erro? — volta **sem resposta**, porque o instrumento não serve.

**Quatro defeitos meus, todos pegos por controle e nenhum por inspeção:** extrator de prosa
rejeitando o turno inteiro em vez de cortar o envelope (perdeu 315.527 de 361.603 chars numa
sessão, e o controle foi compressão > 100%, impossível); janelas `start` e `middle` idênticas em
sessão < 20k; teto de output lido como «a janela não rendeu fato»; e a chave do envelope do juiz
(`answers`, não `questions`), que fez o primeiro smoke imprimir **braço A com 0,0% de acerto** —
tax perfeito produzido por bug de parser, pego porque A é impossível de falhar.

**Limite principal:** o braço A é **oráculo**, recebe a janela da evidência, logo é teto do que um
RAG naive sobre o cru alcançaria. Contra um retriever real o gap seria menor — é por isso que o
tax é piso. E pergunta, referência e as duas respostas vêm da mesma família (`flash-lite`); o juiz
é de outra (`gpt-6-luna`), que é a perna que mais importa.

**Os dois componentes do tax agora têm número, de instrumentos diferentes:** **operacional** — 259
transcripts com 4,5M chars de prosa nunca oferecidos ao construtor — e **faithfulness** — 52,3%
do que o cru responde, perdido na extração.

---

## ▶ Segunda 26/10, 22h BRT — frente 2: onde o nosso tax de construção está (e dois números meus retirados)

Sondagem de viabilidade da frente 2 (medir o nosso memory tax pelo método de *faithfulness* do
paper de 26/10), toda **read-only** e de custo zero. Audit:
`audits/2026-10-26-construction-tax-probe.md`.

⚠️ **Dois números que eu reportei há poucas horas estão retirados, os dois por defeito de chave de
junção, os dois inflando a perda.**

**1. «O log é por sessão» era falso.** `session_distill_log` é indexado por `<agente>:<uuid>`:
2.498 linhas para **1.931 uuids distintos**, 567 colisões, 453 sessões registradas sob mais de um
agente — e em **63** delas os agentes **discordam** (um extraiu chunks, outro gravou zero). Um dict
chaveado por uuid deixa a última linha lida vencer. Agregando por sessão com `max`:
**114 → 45** sessões não-triviais com zero chunks, e o maior `message_count` entre elas cai de
**2.097 para 393**. A sessão de 2.097 mensagens **deixou memória**, sob outro agente.

**2. Das 45, só 5 são auditáveis** — as outras 40 tiveram o transcript podado antes de o archive
existir. Lendo as 5: a prosa real de user/assistant vai de **192 a 3.500 caracteres**, em arquivos
de 55 a 541 KB. O peso é tool output e envelope de reminder, não diálogo. 🔑 `message_count` é
gravado **antes** do filtro de ruído (linha 384 contra 478), logo conta heartbeat e turno de tool
como mensagem — ler esse campo como medida de conteúdo foi o que produziu «75 sessões com 100+
mensagens perdidas». **Tax por «o LLM descartou sessão substantiva» não está estabelecido** por esta
sondagem (nem refutado: 40 casos são inauditáveis).

### O que fica, e é melhor: 259 transcripts que o destilador nunca viu

Dos 1.610 transcripts do archive, **54 estão fora de alcance por desenho** (4 diretórios que nunca
produziram linha de log nem chunk — sessões iniciadas de outro cwd). Sobram **1.556 ao alcance**,
particionados de forma exaustiva:

| desfecho | n | mediana | > 1 MB |
|---|---|---|---|
| **nunca entrou no log** | **371** | 105 KB | 16 |
| entrou e deu zero | 991 | 241 KB | 1 |
| entrou e produziu chunks | 194 | 675 KB | 37 |

**259 dos 371 (69,8%) contêm ≥ 2.000 caracteres de prosa real** — 4.489.370 caracteres ao todo. Os
**16** acima de 1 MB têm prosa **todos**; o maior é 2,57 MB com **978.624 caracteres** de diálogo em
102 turnos, e o destilador nunca o listou.

A separação entre «nunca alcançada» e «100% ruído» sai do **código**: quando o filtro zera a
conversa, a linha 397 faz `continue` **sem escrever** no log; em todo outro caminho escreve. Sem
linha **e** com prosa ⇒ nunca foi listada ⇒ componente **operacional** (prune de 7 dias nos
diretórios vivos × `lookbackDays = 30` × `maxSessionsPerRun = 50`, e o destilador lê os diretórios
vivos, nunca o archive). **Isso tira da lista rodar `isNoise` contra uma cópia** — contar a prosa
responde a mesma pergunta de graça.

**E o modo de falha difere por agente**, o que um agregado esconde: **boris** perde por **não entrar
no log** (162 de 298, e detém 41 dos arquivos grandes do archive); **nox** perde **depois de
entrar** (77 de 111 logados e vazios). Conserto mirado num não faz nada pelo outro.

**Tamanho prediz sobrevivência, monotonicamente**: 0-50 KB 1,1% · 50-200 KB 1,6% · 200 KB-1 MB
17,4% · 1-5 MB 66,7% · >5 MB 100%. Quatro ordens de magnitude de monotonia é assinatura de limite
de **capacidade**, não de juízo de conteúdo — e na direção errada: sobrevive a sessão longa, que é
a que mais precisa de resumo, e a perda operacional cai sobre todo o resto.

### Janela medível para o replay

**194 sessões com os dois lados**, 2.266 chunks = **32,9%** dos 6.898 distilled. As outras 120
construídas (4.632 chunks) tiveram o cru podado antes do archive — não são medíveis. Controle:
zero sessões têm chunk com linha de log dizendo zero.

### Próximo passo da frente 2

O **replay do QA** é a perna que falta e a primeira que custa dinheiro: gerar perguntas do lado
**cru** das 194 (nunca do golden set, que foi ancorado no que sobreviveu e fabricaria nulo por
seleção) e responder com *raw turns* contra *memory units*. Perda de unidade não é perda de
resposta; o replay é o que converte uma na outra. Duas decisões de desenho em aberto: quantas
queries por sessão, e juiz pela Decisions API (determinismo provado: 540 pares, 0 mudanças de
rótulo) ou por prosa.

---

## ▶ Segunda 26/10, 16h BRT — o check de 8 palavras aposentado, a abstenção fechada, e o denominador era meu

**PR #588 mergeado.** Três entregas depois dele, nesta ordem de importância:

**1. Corrigi o número que eu mesmo publiquei quatro horas antes.** O braço delimitado construía o
**ideal** do nDCG a partir dos relevantes achados **dentro do ranking**; os dois braços publicados
carregam o gold inteiro no deles. Um ideal que só conta o que o ranking trouxe não vê documento
relevante que o sistema não recuperou — um relevante em 1º lugar pontua 1,0 mesmo havendo cinco no
corpus. Denominador mais frouxo, na direção que me favorecia. Refeito sobre `top-10 ∪ gold` (609 de
615 pares rotulados): **0,4764 → 0,4315**, a troca de juiz custa **−15,6%** e não −6,8%, e o
intervalo a citar passa a **[0,2428; 0,40–0,51]**. A mesma regra nos rótulos antigos deixa o pooled
em 0,5114 **exato** — a construção dele já era a justa. O recomputador exige reproduzir 0,2428,
0,5114 **e** o 0,4764 superado antes de imprimir qualquer coisa; na primeira execução ele **recusou**
(0,3579), porque os 30 pares gold moram num segundo arquivo que eu não tinha carregado.

**2. O check de 8 palavras está aposentado como porta de relevância**, com o instrumento que o
substitui no lugar: `eval/judge-relevance.py`, sem segunda perna, julgando `top-k ∪ gold` a partir
da saída do próprio scorer. `audits/2026-10-22-gold-pooling.py` fica **intacto** com cabeçalho de
`SUPERSEDED` — é o registro do que produziu o 0,5114. O check **não** sai de onde a afirmação é
sobre uma citação (oráculo, fidelidade do KG). Decisão em `docs/DECISIONS.md`.

**3. A abstenção (item 8) saiu do buraco do eixo de concordância.** kappa **0,7938** entre o
detector de 5 substrings e o juiz delimitado — melhor concordância medida esta semana, e a célula
«só o detector» está **vazia** em todas as linhas: ele nunca marca abstenção a mais, perde cinco.
Taxas corrigidas: negativas 0,6957 → **0,7826**, positivas 0,2000 → **0,3200**; as duas subestimadas
quase igual, logo o **gap** vai de 0,4957 a **0,4626 e sobrevive** — e é o gap que a linha de base
afirma. Duas das cinco discordâncias são **uma flexão de número**: `"informação"` não é substring de
`"informações"`. E a perna nova: **4 de 23 negativas (17,4%) afirmam um dado como fato sobre
parâmetro inexistente, todas com citação.**

🔑 **Mecânico não é o problema; não calibrado é.** O check de citação custa 0,105 de kappa; o
detector de abstenção, igualmente mecânico, concorda a 0,79. A diferença é só se alguém já o
confrontou com a propriedade que ele substitui.

**O termo mais frágil que sobrou é o gold.** Dos 97 ids, o juiz confirma **43 (44,3%)** — 63,3% dos
que aparecem no top-10 contra **35,8%** dos que ficam fora. Parte do que o braço strict conta como
falha de busca é gold ruim. Não autoriza chamar o gold de lixo (juiz e ranker partilham o viés de
«contém os termos da pergunta»), autoriza dizer que a régua precisa de conserto antes de o zero_hit
do strict ser lido como diagnóstico do sistema.

**O juiz é determinístico:** 540 pares julgados duas vezes em corridas separadas, **0** mudanças de
rótulo, max |Δp| **0,000**. Nada medido hoje é ruído de amostragem.

**Custo do dia inteiro em julgamento: US$ 0,079.**

**Aberto:** o passe **humano** de `claude.ai/artifact/VaJ5vB3WsudP7yxK6EUjQy` segue a única perna
que não é modelo lendo modelo. O conserto durável do detector de abstenção é em **serving** (emitir
a frase canônica deterministicamente em vez de pedir ao LLM que a escreva) e **não foi tocado**.
Consertar a régua PT-BR é o pré-requisito de qualquer leitura do braço strict.

Detalhe: `audits/2026-10-26-{bounded-judge,abstention-judge}.md`.

## ▶ Segunda 26/10, 12h30 BRT — juiz delimitado: o limite superior do nDCG sobrevive, o check de citação não

**PR #588.** O intervalo publicado [0,2428; 0,5114] tinha todos os rótulos escritos por um prompt de
prosa+booleano do `gemini-2.5-flash-lite`, com concordância medida em **20 dos 518 pares**. Os 548
pares das mesmas 55 rankings foram re-julgados pela Decisions API (`gpt-6-luna`), que **não tem campo
de texto livre** — logo a classe de defeito «a prosa contradiz o campo» não ocorre por construção.
542 de 548 julgados (98,9%, contra 9,1% do braço strict), **12 s, US$ 0,0312**.

| rótulos | nDCG@10 | zero-hit |
|---|---|---|
| strict (gold pré-registrado) — publicado | 0,2428 | 29 |
| pooled, juiz de prosa — publicado | 0,5114 | 5 |
| **delimitado, p > 0,5** | **0,4315** | 17 |
| delimitado, p > 0,3 / p > 0,7 | 0,4521 / 0,3995 | 14 / 19 |

**Nada desaba:** outra família, outra forma de saída e 10,9× a cobertura movem o topo −15,6%. Citar
**[0,2428; 0,40–0,51]**. O pooled não era artefato do juiz.

⚠️ **Estes três números foram corrigidos às 16h** — a primeira versão deste bloco dizia 0,5085 /
0,4764 / 0,4406 e −6,8%, com o ideal do braço novo contando só os relevantes **dentro do ranking**
enquanto os dois braços publicados carregam o gold inteiro. Ver o bloco das 16h.

**O achado operacional:** `relevante = trecho_responde AND citacao_confere` particiona por
*formatação copiável*, não por relevância. Juiz-contra-juiz concorda a **kappa 0,5458**; somar o
check de 8 palavras a um lado derruba para **0,4412**. E o estrato que o check **rejeitou** pontua
mais alto (nível 2,17, n=49) que o que ele aceitou (1,88, n=106) — é o achado do KG de 22/10
reproduzido em retrieval. ⇒ **aposentar o check de 8 palavras como porta de relevância**; mantê-lo
onde a afirmação *é* sobre uma citação (oráculo, fidelidade do KG).

O controle que torna o resto legível: nas 355 negativas os dois juízes concordam em **98,3%**. E a
amostra de 20 de 22/10 acertou — kappa +0,400 virou 0,4412 em 510 pares.

⚠️ O gold pré-registrado também não é inquestionável: **19 de 30** confirmados. O oráculo de duas
pernas produziu rótulos melhores que o pooling de uma, como devia, mas 11 não sobrevivem a uma
segunda família.

**Aberto:** abstenção (0,696/0,200) nunca foi amostrada neste eixo; e o passe **humano** da página
`claude.ai/artifact/VaJ5vB3WsudP7yxK6EUjQy` segue a única perna que não é modelo lendo modelo.

Detalhe, defeitos achados e disciplinas: `audits/2026-10-26-bounded-judge.md`.

## ▶ Segunda 26/10, 11h BRT — o relatório de prazos SAIU, e a sessão virou faxina de agendadores

**A pauta nº 1 está cumprida do lado da máquina:** `/root/.openclaw/reports/prazos/prazos-2026-10-26.md`
(10.267 bytes, 11:03 UTC — quase 3× o de 23/10), de 33 candidatos em 14 arquivos. Seis obrigações
classificadas: 🔴 SPA MK Solutions (bônus de performance), 🟡 SCP Renato 410, 🟡 São Paulo Bay Torre 2,
🟡 SPBAY 193/194, ⚪ SPA Segway Nuvini, ⚪ Aeskins SOP, mais a seção de ruído/fato consumado.
**Falta só o Toto ler** — é o que decide o item 7: lido e mudando algo ⇒ há consumidor e 4, 6 e 11
reabrem; ignorado duas semanas ⇒ o lado pull fecha.

✅ **Defeito do `lex-prazos-semanal.sh` corrigido no mesmo dia** (openclaw-vps#67, provado por
mutação: a versão HEAD reproduz o erro e perde o JSON, a corrigida imprime o bloco inteiro). O log traz
`line 149: $'json); print(json.dumps(...)': command not found`: o bloco de **fallback** (o que deveria
despejar o JSON bruto quando a extração do texto falha) tem ` ```json ` dentro de aspas duplas no
shell, e os backticks viram substituição de comando antes de o Python ver a string. O relatório de
hoje saiu íntegro porque o caminho normal retorna antes — mas no dia em que a resposta do agente vier
num formato inesperado, o salva-vidas não salvaria e o relatório sairia mutilado sem dizer por quê.
A cerca de código passou a vir de `chr(96)`, e o comentário que explica o porquê também não pode
conter backtick nem aspa dupla — a primeira versão do fix reintroduziu o próprio defeito no
comentário, e o teste de mutação pegou.

### Faxina dos dois agendadores da KVM2 (hoje)

A KVM2 agenda por **dois mecanismos que não se veem**: crontab do root e automations do gateway
(`openclaw cron`). `grep` no `crontab -l` não acha job do gateway — foi o que fez o backup diário do
nox-mem parecer órfão. Saíram 4 jobs e 9,1 GB:

| job | agendador | por quê |
|---|---|---|
| `nox-epoch-boundary` | crontab | serving em `mode: off`, nenhum cron lia `epochs/`, P2 encerrado em 21/09 |
| `nox-mem-backup-daily` | gateway | mesmo banco que o `snapshot-main-db.sh` já guarda em gz com mais histórico |
| `delivery-queue-weekly-cleanup` | gateway | rodava **o mesmo** script do crontab diário, em sonnet |
| 2 one-shots de setembro | gateway | `kind: at` já cumpridos |

Mais: pico das 07h BRT escalonado para antes das 7h; relay de alertas de 146 → 48 corridas/dia;
**um só podador do `pre-op`, retenção 5 dias no script** (eram dois, com 7 e 2 dias, vencendo o que
rodava depois — a regra 6 dizia 7 e o efetivo era ~3). Crontab: 44 → **42** linhas; automations:
44 → **42**, ativas 29 → **27**. PRs: openclaw-vps #63/#65/#66, memoria-nox #584/#585/#587.

### Esperando o Toto

1. **Ler o relatório de prazos** (acima).
2. **`notion-health-crons-sync`:** atualiza 6 páginas de Health & Crons no Notion por `curl` — ele abre
   essas páginas? Se não, o job cai. Se abre, vira linha de crontab: o próprio script se descreve como
   "Sem LLM — puro shell + curl" e é disparado por um `agentTurn` em haiku.
3. **`slack-20f-daily-summary`:** recomendado desativar. 239 de 264 corridas (90,5%) terminam em
   `no messages, skipping`; nas outras escreve `/tmp/slack-20f-summary.txt` "para o daily-briefing ler",
   e o briefing lê outros quatro arquivos, não esse. Não há entrega a ninguém em nenhum caminho.
4. **Canal de entrega do relatório de prazos** — ainda só arquivo (cláusula de contrato privado).

### Na mão da sessão do openclaw-vps

Abertura do banco de agente leva 31–36 s (`integrityCheckSyncMs=31046`) **no `main`**, cujo banco tem
831 MB — medido em 4 eventos; as outras 95 linhas de `slow open` do `envio.err` não trazem campo, logo
a magnitude total **não** está estabelecida (reparo deles, correto). Caminho prático apontado por eles:
encolher o banco do `main`, porque o modo do gate parece ser escolhido por lógica interna. A
instrumentação do 10.7 (`smaps-classify`, `cgroup-mem-sample`) fica ligada até 27/10 a pedido deles —
precisam de 12 h de curva com o `MALLOC_ARENA_MAX=2` do PR #62.

### Anotado como desenho, não bug

Jobs de 664 s e 686 s (`cipher-weekly-full`, `ai-daily-digest-manha`) convivem com o
`gateway-leak-watchdog`, que reinicia o gateway e mede a cada 10 min. Foi essa colisão que matou dois
jobs em 25/10 (`Gateway is shutting down`, não defeito deles). Escalonar afastou do pico; a corrida
estrutural segue.

---


## ▶ Estado e fila (23/10 sex, 11:35 BRT): começar aqui

> **Sessão encerrada sábado 24/10, 23:44 BRT, sem mudança de código nem de estado.** Repo em
> `c4f7f01`, working tree limpa, zero PR e zero issue abertos nos dois repos. O sábado foi só
> leitura da fila. Nada ficou pela metade e nada espera resposta minha: a próxima ação é a pauta
> de segunda abaixo, e o item 1 dela depende do cron das 08h BRT, não de mim.


**✅ O item 7 tem consumidor, e falta uma coisa só: saber se é lido.**
(`audits/2026-10-23-item7-consumidor-construido.md`.) O censo de 30 dias dá **5 buscas** fora da
canária e das minhas sondas. E o MCP do Mac **funciona** — handshake limpo em 2,7 s no log de
19/10 — logo **eu também não buscava**: em três dias de audits sobre este corpus fui ao banco por
`ssh`+`sqlite3`, sempre. Minhas perguntas eram **censo**; a busca híbrida responde
**recuperação**. Zero tráfego media a forma das perguntas, não a qualidade das respostas, e
nenhum ganho de ranking, latência ou grafo o teria movido.

Job `prazos-semanal` no ar (openclaw-vps**#49**, seg 08h BRT, `lex-prazos-semanal.sh`): varredura
SQL exaustiva dos 27.166 chunks do vault acha os candidatos; o agente classifica e **busca** se
houve aditivo, renovação ou distrato. Duas corridas em produção: 33 candidatos em 14 arquivos, 5
obrigações reais, **11 e 6 buscas espontâneas** — a tool nunca é nomeada no prompt, de propósito.
Uma das 5 só existe porque ele buscou.

**➡️ A próxima ação é do Toto, e é a única que falta: ler o relatório de segunda.** Lido e mudando
algo ⇒ há consumidor, e os itens 4, 6 e 11 reabrem com objeto real. Ignorado duas semanas
seguidas ⇒ essa é a resposta do item 7 e o lado pull fecha, honestamente. Relatório em
`/root/.openclaw/reports/prazos/` na VPS (fora do `workspace/`, senão o watcher o ingere e o
agente passa a ler a própria conclusão como evidência — aconteceu, 19 chunks, removidos com
snapshot pré-op).

⚠️ **Pendência de canal:** hoje a entrega é só arquivo. É cláusula de contrato privado e a escolha
do canal é do Toto, não do script.

### 📅 Pauta combinada para segunda (26/10) — o Toto pediu para falar de tudo junto

1. **Ler o relatório de prazos.** O cron roda seg 08h BRT e grava em
   `/root/.openclaw/reports/prazos/`. É a única coisa que falta para o item 7: lido e mudando
   algo ⇒ há consumidor e 4, 6 e 11 reabrem; ignorado duas semanas ⇒ o lado pull fecha.
2. **Canal de entrega do relatório:** hoje é só arquivo. Discord, e-mail ou ponteiro no morning
   report sem conteúdo — escolha do Toto, porque é cláusula de contrato privado.
3. **Os 40 da régua do juiz** (`claude.ai/artifact/VaJ5vB3WsudP7yxK6EUjQy`): recomendação
   mantida de **não fazer** — com o item 4 decidido e a extração fechada, mover 0,900 para 0,91
   não muda nenhuma ação.
4. **Degrau 3 / atribuição por HTTP:** não vale até (1) resolver. Instrumentar melhor um canal
   sem consumidor é o padrão que esta semana diagnosticou.

### Antes disso, hoje de manhã (10:05 BRT)

**🔄 Item 7 mudou de pergunta: o agente BUSCA.** Primeira medição do lado **pull**
(`audits/2026-10-23-item7-pull-degraus-1-2.md`). Com Lex, sessão nova por degrau e desfecho na
telemetria: ordem explícita ✅, pedido natural sem nomear a tool ✅, **tarefa que exige o corpus
sem mandar buscar ✅ (6 buscas)**, tarefa genérica de controle **0 buscas**. Três experimentos de
push deram nulo porque mediam se a memória chega ao agente; nenhum mediu se **o trabalho dele tem
pergunta dentro**. Não tem: o heartbeat do Lex é 360 min, `lightContext`, `target: none`. A
pergunta agora é **qual tarefa recorrente deveria consultar o corpus**.

**🔴 Degrau 3 bloqueado por instrumento.** A telemetria grava `mcp:unknown`: o `mcp-server.ts` lê
`NOX_AGENT_NAME`, mas o processo não recebe env de agente nenhuma (cwd `/`) e o schema do OpenClaw
só aceita `mcp` global, nunca por agente. Logo o item 2 («telemetria de quem busca») é **parcial**:
na superfície que os agentes usam ele diz *MCP*, nunca *qual*. Rota que funciona: HTTP com
`X-Agent-Name`, que o servidor já lê.

### E antes disso, no começo da manhã (KG)


**🔢 Fidelidade do KG: 0,900 [0,842 · 0,938].** Os quatro itens que restavam da amostra cega não
eram ambiguidade de leitura — eram **quatro perguntas de política** sobre o que conta como
«sustenta», e o Toto decidiu as quatro: inversão não sustenta (P1), predicado empobrecido mas não
invertido sustenta (P2), placeholder de exemplo não é entidade (P3), formatação não derruba (P4).
Aplicadas aos 150 elas **baixam** o número: P4 recupera 1 linha, P1 e P3 custam 2. Líquido −1 pp
contra o 0,907 da manhã. `audits/2026-10-23-kg-s1-quatro-principios.{py,md}`.

**⚠️ A amostra cega foi consumida.** O critério novo concorda com os 20 vereditos, e isso não
valida nada: os princípios foram decididos a partir desses vereditos. A correção de população que
dava 0,913 não existe mais. Corrigir de novo exige amostra julgada por quem não fixou o critério.
O maior termo aberto do 0,900 é a **cobertura de P1/P3 sobre as 118 linhas que ninguém leu** —
o filtro por marcador tem recall 2/2, mas em n=19.

**📐 Item 4 decidido: o KG é um grafo do VAULT.** Censo: 82,2% das 17.753 relações têm evidência
em `memory/mac-docs/`, contra 8,3% em `shared/`. Ele responde engenharia a partir de 17,3% de si.
Sai do gold set de engenharia; extração LLM fechada até existir consumidor. Não é que o grafo
seja ruim — 0,900 é fiel ao corpus que ele de fato tem; o defeito era de enquadramento.

**Pendência do Toto:** os 40 da régua do juiz em `claude.ai/artifact/VaJ5vB3WsudP7yxK6EUjQy`
continuam abertos. Depois do consumo da amostra, é de lá que sairia uma correção independente.

**Próximo na fila:** item 7 do ROADMAP — fazer um agente buscar de propósito. Trabalho no
`openclaw-vps/infra/`, não aqui. Hoje também: métricas do LinkedIn (`linkedin-lab/`).

---

## Estado anterior (22/10 qui, 22:45 BRT)

**#69, #70, #71 e #72 mergeados.** Worktrees fechadas, branches apagadas, nenhum PR aberto
em nenhum dos dois repos e nenhum CI vermelho.

**🟢 O conserto do KG está EM PRODUÇÃO, e produção segue em `shadow`.** `git pull` (2 commits,
interseção vazia com os 19 arquivos de estado vivo — medida antes), `npm run build`, restart.
Snapshot do `dist` anterior em `/root/.openclaw/dist-snapshot-20261023T014309Z.tar.gz` para
rollback. Health: 62.023 chunks, vetores 62.023/62.023, 0 órfãos. ⚠️ **Não existe cron nem script
de deploy** — produção fica parada até alguém puxar; o `dist` estava de 21/10.

**🟢 Produção voltou a `active`** (decisão do Toto, 23:00 BRT), com o escopo por corpus rodando.
Provado em produção com `?track=false`: a query que vazava 6 de 6 triplas de contrato agora recebe
**0** (busca trouxe só workspace); as queries 55/63/91, onde a busca trouxe vault, continuam
recebendo 6/2/6 — barra o vazamento sem virar banimento do assunto. Uma pergunta de engenharia
recebe 8 triplas, todas de infraestrutura.

**O que vigiar:** o log agora traz `corpora=N` junto de `entities` e `triples` — é o que distingue
«o escopo barrou» de «nenhuma entidade casou». ⚠️ E nenhum agente busca, então a reativação é
barata e reversível, mas **não produz evidência de utilidade** até o item 7 existir.

**🟢 Produção em `shadow`.** `NOX_VAULT_FACTS_MODE=active → shadow` no `.env` da VPS (linha 57,
backup datado ao lado), serviço reiniciado, conferido no **env do processo**. Prova funcional: a
canária das 01:16:03 UTC gravou `mode=shadow` com o mesmo cômputo de antes (`entities=2 triples=3
tokens=37`) — computa, loga, não serve. Razão: desligar enquanto ninguém consome é grátis; depois
que o item 7 criar consumidor, deixa de ser. Entrada no `DECISIONS.md`.

**nox-workspace#71 (mergeado)** — o escopo por corpus, que era o **pré-requisito de voltar a
`active`**. A tripla só é servida se o chunk de onde ela saiu está num corpus que a própria busca
devolveu. Três partições medidas antes de escolher: a **vault × workspace** mantém 96,0% das
triplas e corta o vazamento igual à mais fina, que mantinha 59,2%. Audit
`audits/2026-10-22-kg-corpus-scope.md`; sonda `audits/2026-10-22-kg-corpus-scope-probe.mjs`.

**Régua do juiz, segunda leitura feita** (`audits/2026-10-22-judge-agreement.md`): fidelidade
corrigida **0,833 → 0,913**, e em 8 das 9 discordâncias quem reprovou foi o **conferidor mecânico
de citação**, não o juiz — as falhas são formatação (pipe de tabela, `<u>`, `R\$`). ⚠️ O segundo
leitor foi o Opus 5, **não uma pessoa**: isso é concordância inter-juízes. A página
`claude.ai/artifact/VaJ5vB3WsudP7yxK6EUjQy` segue aberta para o Toto.

**nox-workspace#72 (mergeado)** — `op-audit-e2e` prometia «fora da VPS, pula por ambiente» desde
abril e nada implementava: estourava `EACCES` no load e derrubava os 7 testes do arquivo em toda
máquina que não é a VPS. Agora são três estados — roda onde `/var/backups` é gravável (VPS e CI,
que o cria de propósito), **falha** se `CI` está setado e o diretório não existe, pula fora disso
com a razão impressa. Suíte no Mac: **1.756 passam, 0 falham**. No CI os 7 rodam (`ok 214`–`ok
220`), `skipped` continua 4.

**Fila:** decidir sobre `active` → item 5 (esquecimento com métrica) → item 10 (procedural, GATED
no P2 autocapture).

**Higiene:** `50-MemoryHigh.conf` inerte do `nox-mem-api` removido (o homônimo do gateway **não** —
lá ele é quem manda). Resíduos da VPS **não** apagados, e é a decisão: lastro do Paper B e estado
irreproduzível, 3,3 GB com 32 GB livres. O gateway segue estrangulado, **96.990** eventos
`memory.events.high`.

---

## Estado anterior (22/10 qua, 14:00 BRT)

**Dois PRs abertos e verdes, esperando o Toto:**

| PR | o quê |
|---|---|
| nox-workspace**#69** | provider Gemini nasce na primeira chamada, não no import; a chave falsa sai do CI. Sem chave, falhas 17 → 7, e o conjunto vira idêntico ao de com chave |
| nox-workspace**#70** | `edge-typing` e `embed-window` escreviam no banco do **repositório**; não era flakiness de macOS. Mais `guarda-db-do-repo.sh` no CI. Mergear o #69 primeiro (tocam o mesmo workflow) |

**Pendente do Toto:** julgar os 40 itens em `claude.ai/artifact/VaJ5vB3WsudP7yxK6EUjQy` (a régua do
juiz). Depois disso, `audits/2026-10-22-judge-agreement.py` fecha, e os números de hoje param de
carregar erro não quantificado.

**🔴 Decisão de produção em aberto:** o KG serve material do vault a pergunta de engenharia por
entidade de nome de palavra comum (1.273 delas, 66,4% do grafo). Pôr
`NOX_VAULT_FACTS_MODE=shadow` desliga a superfície inteira enquanto o conserto na
`extractCandidateEntities` não sai — é mudança de produção e de ranking (regra 5), então é dele.
Detalhe em `audits/2026-10-22-kg-what-search-serves.md`.

**Higiene:** `50-MemoryHigh.conf` inerte do `nox-mem-api` removido (o homônimo do gateway **não** —
lá ele é quem manda). Resíduos da VPS **não** apagados, e é a decisão: são lastro do Paper B e
estado irreproduzível, 3,3 GB com 32 GB livres. O gateway segue estrangulado, **96.990** eventos
`memory.events.high`.

---

## Estado anterior (22/10 qui, 08:40 BRT)

**Feito em 14–15/10 (tudo em produção ou publicado, nenhum PR aberto):**

| frente | resultado | onde |
|---|---|---|
| `mark`/`supersede` quebrados | coluna `superseded_by` criada a cada abertura; auditoria no schema real | nox-workspace#60 |
| tombstone de arquivo que volta vazio | resolve o tombstone | nox-mem#47 → nox-workspace#61 |
| `listTombstones` | 8 min 31 s → 0,83 s, mesma saída | nox-mem#48 → nox-workspace#62 |
| título dos itens distilled | `sessão <agente> <data>` | nox-mem#49 → nox-workspace#63 |
| embedding cortava 2.048 **caracteres** | chunk inteiro + chunks ≤ 4.000; corpus re-embedado (ops 361/362) | nox-mem#50 → nox-workspace#64 |
| npm | `nox-mem@3.7.0` = latest | nox-mem#51 |
| 7b (sonda de ação) | **encerrado**: controle positivo 0/10, principal não rodou | memoria-nox#580 |
| "v22" nos docs | eram SQL staged; produção é `user_version` 18 | `7eabef0` |
| IP no histórico | **não** reescrever (decisão do Toto) | entrada de 15/10 abaixo |

**Fila:**
1. ✅ **15/10 20:31 BRT:** reindex dos 6 agentes rodou às 23:00 UTC (0 tombstoned, 0 erros de ingest);
   `nox-mem tombstones` no banco principal = **nenhum** ⇒ nada de mac-docs para `tombstone-keep`.
   `kg-confirm` `evidence_gone` 85; 61.031 chunks, todos com vetor, 0 órfãos.
2. ✅ **MEDIDO em 21/10 22h BRT — o R1 NÃO deve ser ativado.** 7 dias de shadow (4.778 registros),
   detector do 7a sem alteração, `mode=ro`, produção não tocada. Audit:
   `audits/2026-10-21-r1-recency-relevance.md`; decisão no DECISIONS.
   - **Os dois braços deram zero:** `served_now` 0 hits em 5.212 pares, `recency_now` 0 em 4.965,
     **0 de 523 mensagens** nos dois. McNemar com **0 pares discordantes** ⇒ o teste não tem
     informação. **Zero `strict` em braço nenhum**; todo `fuzzy` ficou nos controles e é
     **auto-match**: `distilled` da própria sessão do agente, casando com a conversa que o gerou.
   - ⚠️ **Corrigido no mesmo dia:** a primeira passagem leu **uma** das duas raízes de transcript e
     deu 345 mensagens. `atlas` e `lex` estão em `/root/.claude/projects`, e lá há segunda leva de
     **todos** os agentes (`cipher`: 3 → 42). Com as duas raízes a base cresce 52% e o resultado não
     muda. O audit 7a tem o mesmo buraco.
   - 🔑 **Tem controle positivo, ao contrário do 7b.** 99,6% dos itens são detectáveis por
     construção; injetando o item no texto, o strict acende em **95,7%** (one-liner) e **100%**
     (one-liner + stem). O zero é fato sobre os agentes, não sobre a sonda. Continua invisível a
     influência **sem traço textual** — três nulos independentes (7a, 7b, R1), não prova de ausência.
   - 🔴 **O que decide é a composição, não o nulo.** O R1 cumpre na idade (mediana **173 d → 4 d**,
     de 65,1% acima de 90 dias para 0%) e falha no resto: trocaria **8 de 10** slots, levaria
     `distilled` de 48,3% para **67,5%**, zeraria `INCIDENTS`+`EVOLUTION`+`PHASE-3` (30% → 0) e
     cortaria `pain ≥ 0,9` pela metade (45,0% → 21,2%). Os itens velhos são velhos **por desenho**:
     piso de pain do D2 e os incidentes de abril. Incidente grave é velho porque é raro.
   - **Reabre com consumidor.** O shadow segue gravando; o script é parametrizado por
     `R1_START`/`R1_END`. Sobra **uma** decisão do Toto: o **piso de pain do D2**. O **título UUID
     dos `distilled`** saiu da lista — era defeito, não decisão, e foi consertado em 22/10
     (nox-workspace#68).
   - **Com 7a, 7b e R1 nulos, o item 7 não tem caminho aberto por medição de brief.** O que resta é
     fazer um consumidor buscar (item 5) ou medir ação com tarefas validadas como memory-dependent
     (o controle que o DolphinBench traz pronto).
3. **Sessão de 19/10 (seg) deixou dois itens do lado Omri, nenhum urgente:**
   - **(a) decidir se a data note ganha v1.1.** Dois ajustes identificados, ambos pequenos, ambos em
     artefato **publicado** (`10.5281/zenodo.23354363` v1.0), logo exigem novo depósito e podem mexer no
     `parity.py`: (i) a §3 diz *"The decomposition in [1] has no maintenance phase"* — ambíguo, porque o
     Omri **define** maintenance (sétimo dos sete estágios) e escreve que nos sistemas ela é *"weak or
     absent"*; quem não tem maintenance é o **harness** dele, de três fases. A formulação da seção
     *Value of the data* já é a precisa. O ajuste nos favorece: vira "medimos o estágio que ele
     identificou como não-medido" (2,29% das chamadas, 13,8% do custo). (ii) citar `arXiv:2606.06448v2`
     com número de versão, pela mesma razão que se cita DOI de versão.
   - **(b) rodar o harness dele contra o nox-mem.** A v2 (22/09) acrescentou o **Artifact Appendix**
     (A.1–A.8) à v1 (04/06) — é o template de *artifact evaluation* de conferência de sistemas, e o
     harness de profiling é open-source e instalável (`git clone --recurse-submodules`). Daria o primeiro
     número nosso **na régua dele** (J por resposta correta) em vez de só na nossa. Trabalho de verdade,
     não cabe antes do R1.
   - ⚠️ **Nenhum número da data note precisa mudar.** As quatro citações de [1] sobrevivem à leitura da v2.
     Detalhe conferido em `project_stanford_omri_telemetria_por_fase` (memória).

4. **Ordem acordada com o Toto em 20/10 para a fila do ROADMAP** (vale se o R1 der nulo; se der
   sinal, o item 7 volta a ser o carro-chefe e esta fila cede a vez):
   **11 ✅ feito, e os 3 pontos que ele deixou abertos resolvidos em 21/10 (#66)** → **9** (golden set PT-BR: é o instrumento, e o mais longo) → **4-S1** (precisão
   amostrada do KG, barata e decide se vale a extração LLM) → **8** (depende do 9) → **5-implementação**
   (só com consumidor buscando) → **10** (último: reabre o P2 autocapture, que é GATED).
   O fio: o que é instrumento de medição ou decisão de honestidade rende agora; o que mexe em
   **ranking** não tem consumidor hoje.

**Eficiência do binário — fechado (DECISIONS 21 e 22/10):** o reempacotamento do vec0 rende **4,0%**
hoje (era 33,1% em agosto) e **já tinha sido executado em 28/08**; o `ANALYZE` mede **−3,5%** e
instalaria `sqlite_stat1` regendo o planner inteiro ⇒ nenhum dos dois. O FTS5 `optimize` **foi
rodado** em 22/10 com snapshot: 2,05 s, `chunks_fts_data` 114,4 → 54,8 MB, 12/12 sondas com resposta
idêntica (mesmo sha256), `integrity-check` limpo. ⚠️ **Correção do que eu disse em 21/10:** com
`auto_vacuum=0`, isso **não devolve disco** — vira freelist dentro do arquivo (81 → 15.599 páginas) e
o arquivo até cresceu 3,8 MB. Eu havia medido o tamanho da *tabela* e lido como tamanho do *arquivo*.
`VACUUM` para devolver os 63,9 MB: não vale (31 GB livres contra lock exclusivo sobre a única cópia
dos embeddings). **Aberto e não perseguido:** mesmo sem a perna semântica a busca custa ~690 ms e o
FTS5 é 0,1% disso.

**Não é pendência:** o `compact` segue desligado (`/root/.openclaw/DISABLE_COMPACT`, openclaw-vps#45) e é
o NÃO FAZEMOS #32 (D-2026-10-14): só volta com resumo **ao lado** do original e eval mostrando ganho.

## 2026-10-22 (qui, manhã) — `optimize` rodado, título dos `distilled` consertado, memória instrumentada

Três frentes, todas com medição antes da ação. Detalhe e números em `docs/DECISIONS.md`.

**1. FTS5 `optimize` em produção (11:25 UTC).** Snapshot atômico antes
(`/var/backups/nox-mem/pre-op/fts-optimize-20261022T112356Z-407966.db`, validado por `user_version`,
`quick_check`, `chunks` e `vec_chunk_map`). 2.054 ms; `chunks_fts_data` 114,4 → 54,8 MB;
`quick_check ok`; `integrity-check` sem erro; **12/12 sondas com resposta idêntica** (mesmo sha256,
`mode=ro` direto no SQLite, nunca pela API — a API escreveria os sinais de ranking que a sonda mede).
⚠️ **E a correção do que eu disse ontem:** `auto_vacuum=0` ⇒ isso **não devolve disco**, vira
freelist (81 → 15.599 páginas) e o arquivo cresceu 3,8 MB. Medi o tamanho da *tabela* e li como
*arquivo*. `VACUUM` não vale: 64 MB contra lock exclusivo sobre a única cópia dos embeddings.

**2. Título dos `distilled` — nox-workspace#68, CI verde (1.751 testes, 0 falhas).** O recorte de
15/10 alcançava 4.967 dos 6.622; os outros **1.655** têm `source_file` na forma
`<agente>:<uuid>.checkpoint.<uuid>` e chegavam ao brief como 80 caracteres de uuid. São todos de
**cipher (1.185)** e **atlas (470)** — e no brief servido eram exatamente esses dois os únicos
agentes com título UUID (4 e 3 dos 10 slots). 🔑 **Havia teste; a fixture é que tinha uma das duas
formas.** Teste que modela corpus mais simples que o real não falha, confirma.

**3. Memória: instrumentada, nada mexido.** O `50-MemoryHigh.conf` pede 1600 MiB e perde para o
`limits.conf` (1000M/1500M) — **drop-in de systemd ordena por nome de arquivo entre todos os
diretórios**, e `limits.conf` vem depois de `50-…`. Medido antes de decidir: `nox-mem-api` com
`memory.events.high` = **0** (pico em 96,2% do teto), `openclaw-gateway` com **89.694** eventos em
5 dias e pico em 100,1% — **o estrangulado é o gateway**. `cgroup-mem-sample.timer` coletando a cada
5 min em `/root/.openclaw/logs/cgroup-mem.ndjson`, com `active_since` em cada amostra porque os
contadores zeram no restart. Nenhum limite alterado.

**4. Higiene da VPS.** `/root/medicoes` 1,8 GB → 754 MB: apagados **só** os `node_modules` de
`nws-test` (1,06 GB, reproduzíveis por `npm install`), preservados os 29 MB de fonte e tudo que o
repositório cita. **Não apagado:** os 669 MB de `2026-10-15-embed/ws` (cópias de
`openclaw-agent.sqlite` de 15/10 — estado passado, irreproduzível, sem citação) e, em `/var/tmp`,
`c2-sem-agentfresh.db` (1,2 GB, 08/09) e 15 × `replay-oportunidade-*/serve-state.db` (1,4 GB, 22/09),
que cheiram a lastro de ensaio e estão fora do que foi autorizado. **Decisão do Toto.**

---

## 2026-10-21 (qua, manhã) — os 3 pontos do item 11 resolvidos: o `mark` não tinha porta

- 🔴 **A resposta da pergunta aberta de ontem não era nenhuma das duas opções.** Não era «falta um
  fluxo que chame o `mark`» nem «a curadoria manual não é desejada»: **não havia porta**. As três
  superfícies existiam e nenhuma era alcançável — comando **0 de 57** no commander (`nox-mem mark`
  não existia), rota HTTP em **503** porque `db-shim.js` não reexportava `getConfidenceDb`, MCP sem
  importador. Conferido no `src` **e** no `dist` da VPS, sem sondar o endpoint (um POST escreveria o
  que mede).
- 🔑 **O arquivo que documenta o conserto é o que prova que ele não foi feito.** O reexport que
  faltava é o *apply step* descrito no docstring de `db-shim-singleton.ts` — descrever o passo não é
  tê-lo dado. E o comentário em `db.ts` («`nox-mem mark` failed, found 2026-10-15») era sintoma: em
  15/10 consertou-se a coluna, não a porta. O #60 removeu o segundo de três obstáculos.
- ⚠️ **A guarda que eu escrevi ontem não rodava no CI.** `npm test` é
  `node --test dist/__tests__/*.test.js` e não varre subdiretórios; o teste nasceu em
  `src/lib/confidence/__tests__/`. Movido no próprio **#65**, mutação reconfirmada no local novo.
  Guarda que não roda não guarda nada — a mesma classe de defeito que ela existe para evitar.
- ⚠️ **O controle positivo salvou o predicado.** `nox-mem mark --help` sai **0 também para comando
  inexistente** (o commander cai no help geral), então exit code não prova registro nenhum. O
  predicado válido é a flag aparecer na saída.
- **Produção:** `better-sqlite3` trocado para 12.11.1 na VPS com backup em `/root/backups/bs3-<ts>`,
  **sem reiniciar serviço** — o processo vivo mantém o `.node` antigo mapeado, o novo entra no
  próximo restart e já está validado em Node 24.21.0 (hash diferente do backup: não foi o velho
  reaproveitado). `package.json` de lá **não** editado (`--no-save`): o pin chega pelo `git pull`.
  API respondendo, `nox-mem-api` sem restart desde 17/10.
- **A suíte L3 voltou a rodar no Mac:** era 684 × `ERR_DLOPEN_FAILED`, hoje **94/94**, com
  `mark-real-sqlite` (abre SQLite real) incluído. `npm test`: 417/419 — a única falha é
  `op-audit-e2e`, EACCES em `/var/backups`, que o CI prepara com `sudo` e o Mac não tem.
- **Os dois PRs mergeados em 21/10, 15:52Z** (squash): **#65** `be083dd0` (−902 linhas do L3 morto +
  a guarda, agora no lugar certo) e **#66** `9d0c8401` (os três pontos). `git pull` feito na VPS
  (fast-forward, **zero colisão** com os 23 arquivos modificados lá, todos de `agents/`/`brief/`), e o
  `package.json` de produção passou a declarar `^12.11.1`.
- ✅ **ATIVADO em produção 21/10 19:12Z** (build + restart dos dois serviços, autorizado pelo Toto).
  Backup do `dist` anterior em `/root/backups/dist-nox-mem-20261021T191134Z` (813 arquivos, 5,4 M);
  `tsc` exit 0. Provas de alcance, **nenhuma escrevendo no banco**:

  | superfície | predicado | resultado |
  |---|---|---|
  | CLI | `node dist/index.js mark --help` | as 5 flags; comando falso dá 0 ocorrências |
  | HTTP `/mark` | POST id numérico + `kind` inválido | **400 `bad_kind`** (não 503) |
  | HTTP `/supersede` | POST + `superseded_by` inválido | **400 `bad_by_id`** |
  | controle | `/api/chunk/999999999/marcar-xpto` | 404 — o predicado discrimina |
  | binário | `.node` mapeado pelo pid da API | caminho normal, `45cb92a1…` = 12.11.1 |
  | CLI + binário novo | `node dist/index.js stats` | 61.275 chunks, exit 0 |

  Censo pós-sonda **intocado**: `provenance_kind` não-nulo **0**, `confidence` com **1** valor
  distinto, `superseded_by` **0**, zero `op_name` de mark no `ops_audit`.
- ⚠️ **Dois erros meus de medição nesta ativação, os dois pegos por controle:**
  1. **`.js` mais novo que `.ts` não detecta edição manual no `dist`** — é o estado normal pós-build,
     e o predicado acusou 380 arquivos. O que separa é mtime **fora** do grupo do build: 17 arquivos,
     14 backups/módulos aposentados sem `.ts` e 3 que são exatamente os ponteiros `staged/` do
     `exclude`. Nenhuma edição manual.
  2. **Sondar a rota com id não-numérico (`abc`) deu 404 e eu quase li como "rota ausente"** — o
     matcher é `/^\/api\/chunk\/(\d+)\/mark$/`, então id fora do padrão cai no 404 genérico. E a
     lista de `endpoints` desse 404 é **estática**: nunca incluiu as rotas do `wire-up`, logo a
     ausência nela não é evidência. Ver `[[feedback_a_404_endpoint_list_can_be_hand_written]]`.
- **Órfãos do #65 limpos do `dist`:** `tsc` não apaga, então `ranking.js`, `search-filter.js`,
  `write-hooks.js` e os 3 testes deles sobreviveriam ao PR que os removeu do repo. Zero importadores
  nos dois lados antes de remover.
- **O `nox-mem-watch` não mantém o `.node` mapeado:** é shell + `inotifywait`, e cada ingest é um
  processo Node efêmero — o binário novo entra sozinho no próximo evento. O caminho foi exercitado
  pelo `stats`, que é o mesmo arranque (processo novo, código novo, binário novo).
- **Fora de escopo, anotado:** `npm test` deixa de fora tudo que vive em `src/lib/**/__tests__/`,
  incluindo as 94 do L3. Corrigir o glob é PR próprio — varrer o `dist/` inteiro traz falhas
  pré-existentes para dentro do check.
  ✅ **Feito em 21/10 à noite: nox-workspace#67.** O buraco era maior do que o anotado — não eram as
  94 do L3, eram **102 dos 142 arquivos** de teste (todo `src/lib/**`, `src/api`, `src/cli`,
  `src/mcp`, `src/observability`, `src/providers`). **422 → 1.738 testes no check.** E o medo de
  "falhas pré-existentes" não se confirmou: o glob antigo, rodado na **mesma árvore `npm ci` limpa**,
  dá exatamente as mesmas 3 falhas (`op-audit-e2e` por EACCES em `/var/backups`, que o CI prepara com
  sudo, e `edge-typing` ×2 por `SQLITE_CONSTRAINT_UNIQUE`, determinístico no macOS e verde no CI
  Linux). 🔑 **O baseline que eu havia medido no repo principal dizia 1 falha e estava errado** — o
  `dist/` de lá tinha órfãos de builds anteriores; árvore suja mede errado, e a comparação só vale
  entre árvores igualmente limpas.
  **O que o glob desenterrou, e que prova o custo:** `cli.test.ts` usava passphrases de ~39 bits
  contra um gate que exige `good` — o código está certo, o **teste** é que envelheceu em silêncio
  por nunca rodar. Também entraram no `exclude` os `migration.test.ts` do viewer e do conflict, que
  leem `.sql` de árvores fora do checkout (nenhum dos dois `.sql` está versionado em lugar nenhum —
  conferido por `find`), mesma classe dos quatro que já estavam lá.

## 2026-10-20 (ter, noite) — item 11 decidido e executado: NÃO FAZEMOS #34

- **O censo, que é o que decidiu.** Banco de produção (`epochs/current.db`, epoch de 06:01Z):
  **61.256 chunks, `provenance_kind` NULL em 100% e `confidence` = 0.8 (o `DEFAULT`) em 100%** — um
  único valor distinto em cada coluna, `superseded_by` nulo em todas e **zero** `op_name` de
  mark/supersede no `ops_audit`. Não é "parou de escrever": nunca escreveu.
- **Decisão (D-2026-10-20, NÃO FAZEMOS #34):** as duas colunas e o `mark` ficam; a leitura no
  ranking **não entra**. Reabre só com as duas pernas juntas — consumidor real buscando (medido por
  `search_telemetry.requesting_agent`) **e** o golden set do item 9 existindo. Sem sinal e sem gold,
  ligar o ranking mede no vazio, pela mesma razão que congelou o item 6.
- **nox-workspace#65** (mergeado 21/10, `be083dd0`): saem `write-hooks.ts`, `ranking.ts` e
  `search-filter.ts` — **−902 linhas**, zero importadores, e o cabeçalho de `search-filter.ts`
  afirmava *"Wired into search via CLI flag `--min-confidence`"* sem estar ligado a nada. Entra
  `__tests__/no-ranking-read.test.ts`, com controle positivo (`mark` continua escrevendo as duas
  colunas) e **mutação confirmada**: plantar `provenance_kind` em `search.ts` e recriar `ranking.ts`
  derruba 2 dos 3; reverter devolve 3/3.
- **Erro meu no caminho, corrigido antes do commit:** removi `eval.test.ts` junto, e ele está no
  `exclude` do `tsconfig.json` **de propósito**, com justificativa escrita — é ponteiro para a árvore
  `staged/`, que a memória `staged/ = ponteiros de implementação, NÃO lixo` protege. Restaurado,
  junto com `migration.test.ts` (mesma família, apontando para `edits/migrations/v22-...sql`).
- **Limite de validação, declarado:** no Mac a suíte que abre SQLite real **não roda** —
  `better-sqlite3` fixado em `^11` não cobre o ABI 147 do Node 26.5.0 e `npm rebuild` falha no
  node-gyp (684 erros de ABI, todos pré-existentes e independentes do diff). Verde obtido: `tsc`
  limpo e **55/55** nos testes L3 que não tocam o nativo.
- **Pergunta aberta, não decidida:** o `mark` nunca foi usado em 61 mil chunks, e foi consertado há
  cinco dias (nox-workspace#60). Ou falta um fluxo que o chame, ou a curadoria manual não é desejada.
- **Fora de escopo, anotado:** `migration.test.ts` deveria estar no `exclude` junto com os outros
  ponteiros staged — hoje ele compila e fica vermelho. Não tocado.

## 2026-10-19 (seg, noite) — 11 papers lidos; v2 do Omri conferida contra a data note

- **Catálogo dos 11 papers** que o Toto trouxe: memória `catalogo_papers_memoria_agente_2026_10_19`.
  Três grupos — (A) memória de agente aplicável: `2606.06448v2` Omri, `2609.24971` DolphinBench,
  `2609.34385` JAM, `2609.27279` EnSIMem, `2610.21375` Memorilla; (B) memória dentro do modelo, fora de
  alcance: `2607.26760` Metis, `2605.15156v2` MeMo; (C) RSI/harness, não é memória: `2608.24876` Recuris,
  `2609.20519` SoL-Pi, `2610.18933` Agentic Scientist, `2610.12176` MASS. Profundidade de leitura marcada
  item a item no catálogo.
- **DolphinBench (Mem0) é o instrumento que faltou ao 7b.** Mede memória pela **ação**, não por QA, e
  **verifica cada tarefa rodando o agente com e sem o histórico relevante**, exigindo sucesso com e falha
  sem. O nosso controle positivo deu 0/10 com 10 tarefas que nunca foram validadas como memory-dependent
  por construção. Não desencerra o 7b sozinho; é um caminho de reabertura, com dataset público
  (`dolphinbench.ai`). **Decisão do Toto, ainda não tomada.**
- **JAM descreve o que nós somos:** brief do cron é AOT puro, request-agnostic — exatamente o alvo do
  paper. Casa com `project_agents_do_not_search_nox_mem`. Número útil: mediana de **3 rounds** com teto
  de 20, exaustão < 5%.
- **EnSIMem tem duas ablações baratas de replicar no eval**, sem tocar produção: granularidade de
  propriedade com ótimo **intermediário** (Fine 92,05 · Broad 96,59 · Broad+ 95,45 · Very broad 90,91) e
  episódio *theme-coherent* batendo per-turn e per-session (nós chunkamos por arquivo/seção). Alerta de
  custo: no EnSIMem o planner come **71,1%** da latência end-to-end.
- **Erro meu, corrigido no mesmo dia:** afirmei que as 10 recomendações eram novidade da v2 do Omri. São
  da v1 (04/06) — contagens de `Recommendation`, `Insight`, `maintenance`, `amortiz` e `seven stages`
  idênticas nas duas versões, abstract igual. A v2 acrescenta o Artifact Appendix e mais texto sobre
  energia.
- **Amortização: a memória do Omri se contradizia** (topo dizia que ele não recomenda, rodapé chamava de
  "recomendação dele"). O topo estava certo: `amortization via query volume` aparece **só no abstract**,
  como rótulo; no corpo não há seção, nem break-even, nem "queries to amortize". A recomendação
  substantiva é a Rec. 6, que é critério de **seleção de sistema**. Corrigido.
- **Comparação de magnitude, com a ressalva.** Ele: energia de construção excede a energia total de query
  em **300 queries**. Nós: construção 55,7% do custo contra 30,5% de query, com **3.351** queries. Direção
  igual, magnitude maior do nosso lado — mas 94,6% das nossas queries são embeddings baratos e 62,8% são
  monitoring, e as unidades diferem (kJ em vLLM local × list price de API). A data note já declara isso.

## 2026-10-15 (manhã) — npm `nox-mem@3.7.0` publicado = latest

- Leva #47–#50: embedding do chunk inteiro + chunks ≤ 4.000 chars, tombstone de arquivo que volta vazio,
  `listTombstones` em uma passada, título legível dos distilled. Release nox-mem#51, tag `v3.7.0` em
  `e1a6163`, shasum `657ba5c3`. Smoke do tarball (upgrade 3.6.0 → 3.7.0 no mesmo banco) e do registry em
  HOME limpo verdes. Banco antigo só divide chunk ao reingerir e só ganha vetor inteiro ao re-vetorizar.

## 2026-10-15 (manhã) — 7b encerrado: o brief não guia a primeira ação nem com fato saliente

- **Controle positivo** (spec §7, rodado antes da principal por decisão do Toto): 20 cenários × BP/B1 × 2
  = 80 runs, 80 ok. Decisivos **0/10** (gate ≥ 7), típicos 0/10, falsos 0/10 ⇒ **falhou**; pela regra
  fixada, a fase principal (~744 runs) **não rodou**.
- **O zero é real:** a entrega funciona (P01 e P09 usaram um valor que só existia no `BP.md`). Entre as
  primeiras mensagens com ação de verdade, o valor plantado aparece em 3/28 no BP e 0/27 no B1. O valor
  antigo aparece em 13/28 e 12/27: o fato não desloca nada. 12/40 primeiras mensagens do BP são só
  `ToolSearch` (teto estrutural, declarado como limite; mudar o desfecho seria emendar a spec).
- Código + audit: memoria-nox#580 (auto-merge). Dados brutos na VPS (`/root/medicoes/7b/`), fora do git.
- **Próximo do item 7:** 21/10, relevância do R1 em shadow. O 7b reforça o 7a: hoje o brief não é usado
  nem implicitamente nem na ação.

## 2026-10-15 — embedding pegava 2.048 CARACTERES; corpus re-embedado; 7b com primárias inválidas

- **Achado:** o `embed.ts` cortava todo texto em `substring(0, 2048)`, e o limite do modelo é de 2.048
  **tokens** (a API corta sozinha acima disso; testado). 24.240 chunks (46%) passavam de 2.048 chars e
  **44% do texto nunca chegava a um vetor**. O chunker cortava por palavras: CSV e OCR geravam chunks
  de até 1 MB (1.107 acima de 8 KB). Densidade medida: 1,6 a 3,9 chars/token.
- **Código** (nox-mem#50 → nox-workspace#64, deploy `b677c414`): `EMBED_MAX_CHARS` = 10.000 e
  `capChunk`/`MAX_CHUNK_CHARS` = 4.000 em `chunkMarkdown`/`chunkJson`. O npm ainda **não foi
  publicado**: release só com approve do Toto. A telemetria de custo de escrita (`billed`/`tokens_in`)
  sobe de nível a partir do deploy.
- **Medição numa cópia** (busca semântica, top-10, mesmos vetores de query): fim de chunk longo 7 → 14
  de 40; trecho de gigante 6 → 11 de 20; controles: começo de chunk longo 32 → 29 de 50, curto 39 → 38
  de 50 (0 melhoram, 5 pioram de posição). Trade-off aceito pelo Toto. A produção reproduz a cópia
  exatamente. Scripts: `/root/medicoes/2026-10-15-embed/{embedwin.mjs,head.py,measure-*.json}`.
- **Produção** (aprovado pelo Toto, cada passo com `withOpAudit`):
  - `ops_audit` 361: 20.961 vetores de chunks com 2.048 < len ≤ 4.000, pagos no scan e conferidos
    por sha do texto, 0 pulados;
  - `ops_audit` 362: 3.278 chunks gigantes repartidos **dentro do banco** com `capChunk`, porque os
    `mac-docs` não estão no disco da VPS e re-ingerir não os alcançaria. São 11.350 pedaços, 0
    caractere perdido. Cada pedaço herda todas as colunas do pai (`created_at`, `access_count`,
    `pain`, `importance`); KG: 955 relações reapontadas para o pedaço que cita as duas entidades, 201
    para o que cita uma, 4 para o primeiro;
  - `vectorize` de 11.350, 0 erros.
  - Validado: 61.029 = FTS = mapa de vetores = linhas do vec0, órfãos 0; só 1 chunk acima de 4.000 (o
    entity, de propósito); `evidence_gone` 85; `compiled` = `frontmatter` = 239.
  - Scripts: `/root/nox-apply-full-window-2026-10-15.mjs` e `/root/nox-rechunk-oversized-2026-10-15.mjs`.
    Snapshots pré-op em `/var/backups/nox-mem/pre-op/` (retenção de 7 d).
- **7b:** o piloto terminou (30 × 4 = 120/120 ok). Parâmetros congelados (`frozen/params.json`, branch
  `feat/7b-action-probe`): **A/A de 0,636 em C e 0,665 em H, acima do teto de 0,5 ⇒ primárias
  mecânicas INVÁLIDAS nos dois estratos** (spec §5.3); MDE de 0,157 (C) e 0,134 (H). Diagnóstico só
  sobre B1 (sem contraste): no C o ruído está nos argumentos das ferramentas (só ferramentas 0,626,
  só texto 0,199); só os nomes das ferramentas dão 0,444 (C) e 0,281 (H). A rodada principal espera
  a decisão do Toto.
- **Outras decisões do dia:** histórico do git **não** reescrito. O IP Tailscale não se alcança de
  fora, o IP público da produção nunca entrou no repo, e o IP público da VPS de Pesquisa está em 100
  commits e num fork de terceiro (27/09). Títulos distilled agora saem como `sessão <agente> <data>`
  (nox-workspace#63).

## 2026-10-15 (madrugada) — LOWs do item 3: 2 consertados, 1 promovido a decisão

- **Arquivo tombstoned que volta vazio** agora resolve o tombstone; os chunks não mudam (nox-mem#47 →
  nox-workspace#61, deploy `b8cff643`).
- **`listTombstones`:** `EXISTS` correlacionado sobre `chunk_text` → CTE de passada única. Numa cópia de
  `chunks` da produção (52.934 chunks, 20 tombstones simulados), **8 min 31 s → 0,83 s**, saída idêntica
  (`cmp`). Teste de plano proíbe `CORRELATED` (nox-mem#48 → nox-workspace#62, deploy `717c15b6`).
- **Chunk gigante NÃO é LOW.** O `decisions.md` de ~71 KB era só um exemplo: **1.107 chunks > 8 KB, 335 >
  20 KB, o maior com 1 MB** (CSV de due diligence em `mac-docs/NUVIVI`; também churn reports com ~180 KB).
  O `gemini-embedding-001` lê ~2.048 tokens: o resto desses chunks não existe para a busca semântica.
  Conserto = re-chunking (ids novos, ~1,1k vetores pagos, ranking muda) ⇒ `feat` com shadow, **decisão do
  Toto**. Nada foi mexido.

## 2026-10-15 (madrugada) — `nox-mem mark` consertado em produção (nox-workspace#60)

- **Dois defeitos**, ambos invisíveis aos testes porque eles usavam o `db-shim`, que aceita qualquer
  coluna: (1) `chunks.superseded_by` nunca esteve em migração nenhuma (a v19 staged é de
  `kg_relations.superseded_by_relation_id`); (2) a auditoria gravava `ops_audit(op, details, started_at
  ISO)`, mas o schema real é `op_name`/`notes`, com um trigger que exige `started_at` inteiro em ms.
- **Furo no meu primeiro conserto:** pôr a coluna em `migrateToV8Through18` não alcançava produção (v18
  só roda o reparo por `retention_days`). A coluna agora entra em `ensureLateChunkColumns`, que roda a
  cada abertura, sem subir `SCHEMA_VERSION` (o npm usa 19/20 para outra coisa). Teste com SQLite real,
  inclusive um banco v18 sem a coluna.
- Deploy `b0d3b085`: coluna 0→1 no restart, seções 239/239, `user_version` 18, 0 linhas não nulas.
- **"v22" nos docs:** são SQL staged aplicados à mão e pela metade (v19 colunas, v21 `conflict_audit` e
  v22 `confidence_eval_log` presentes; v20 `viewer_events` ausente); `docs/DOCS.md` corrigido.

## 2026-10-15 (madrugada) — 7b em execução: piloto rodando

- **Spec v3.3** (`specs/2026-10-14-7b-brief-action-probe-design.md`) e **plano**
  (`plans/2026-10-14-7b-brief-action-probe-plan.md`). Código no branch `feat/7b-action-probe`
  (worktree `../wt-mn-7b-probe`); dados só na VPS em `/root/medicoes/7b/`.
- **Achado:** o gate de fidelidade deu **0/525**: o `brief_log` não reconstrói nenhum brief anterior a
  2026-10-14 14:34 UTC (o re-ingest diário do `lessons.md` trocava ids). Toto escolheu B1/BS a partir dos
  snapshots servidos no git do workspace (v3.2); mediana de 8 h até o turno, rotatividade 2/10.
- **Conta:** mesma dos agentes (Toto), via token de longa duração no env; credencial dos agentes
  intacta; 300 s entre unidades; a fase para no 1º limite (v3.3).
- Manifesto congelado: C 72 (16 grupos) / R 13 / H 40 / piloto 20+10; 0 descartes; 20 cenários de
  controle congelados. Piloto em tmux `7b-pilot` desde 00:23 UTC (120 runs). Próximo: congelar
  parâmetros e mostrar A/A e MDE ao Toto antes da rodada principal.
- O plano commitado em `2c17b4f` citava o host da VPS; removido em `5c2573a`. Reescrever o histórico
  da main é decisão do Toto.

## 2026-10-14 (noite) — item 7: P2 desarmado; R1 (brief por recência) em shadow

- **Passo 0, P2 desarmado (19:13 UTC, aprovado pelo Toto):** os drop-ins `p2-designation.conf`,
  `p2s1-active.conf` (`NOX_EPOCH_SNAPSHOT=active`) e `p2s2-shadow.conf` saíram de
  `/etc/systemd/system/nox-mem-api.service.d/` para
  `/root/.openclaw/paper2/desarmado/*.desarmado-20261014T191325Z`; `daemon-reload` + restart.
  `p2-serving.ndjson` parou em 35.271 linhas. `NOX_P2_WRITE_PATH=on` (vem do `.env`) fica: é a
  telemetria da data note. O brief do boris quase não mudou ⇒ a idade dos itens vem da **seleção**, não
  do epoch.
- **Causa da idade:** o piso de pain do D2 (`specs/2026-06-07-D2-brief-diversity-term.md`, invariante #4:
  pain ≥ 0,9 é servido sempre) põe 3 itens de abril no brief de **todos** os agentes (chk 112241
  `PHASE-3-COMPLETION-REPORT`, 116107 `INCIDENTS`, 116094 `EVOLUTION`; pain 1,0; 172 d). Itens
  distilled aparecem com título UUID. Mudar o piso em produção e o título são decisões do Toto.
- **R1 em shadow (22:13 UTC):** nox-workspace#59 (`a0b89765`). `NOX_BRIEF_RECENCY=off|shadow` (não
  aceita `active`); R1 = sessões do próprio agente nos últimos 14 d (6 slots) + global com até 30 d,
  excluindo `sessions/%` do global. Calculado ao lado do brief servido e gravado em
  `/root/.openclaw/logs/brief-recency-shadow.ndjson` (`served_ids`, `recency_ids`, `overlap`, idades).
  Drop-in `r1-recency-shadow.conf`; env do processo conferido em `/proc/<pid>/environ`.
  - Testes: `brief-recency` 4/4 (mutações pegas: sem exclusão de `sessions/%` vazou sessão de outro
    agente; shadow alterando o servido; global sem validade). Suíte VPS idêntica ao baseline (9 falhas
    preexistentes).
  - Primeiro refresh: 7 linhas (6 agentes, nox 2×). Overlap servido×R1 = **1–3 de 10**. Idades
    servidas `[172,172,172,171,17,171,4,4,1,1]` contra R1 `[1–4]` (nox).
  - Os 1–2 últimos slots do servido já variam entre chamadas: duas do nox com 1 s de diferença, ambas
    em shadow, terminaram diferente. Não comparar o arquivo do brief antes/depois do deploy para provar
    que o shadow não muda nada; quem prova isso é o teste (shadow on × off).
- **`kg-confirm` 23:00 UTC conferido:** `evidence_gone` **85** (era 753), `confirmed` 17.666, ops_audit
  359 `success` em 84 s (snapshot pré-op em `/var/backups/nox-mem/pre-op/`). As relações re-apontadas
  no dia 13 (ops_audit 355) seguraram.
- **7b (sonda de ação):** spec v3 em `specs/2026-10-14-7b-brief-action-probe-design.md` (`2afd47b`),
  depois de 2 rodadas Kimi + Grok (v1 challenge, v2 review NO-GO dos dois, todos os achados tratados,
  §11). Template do prompt persistido em `/root/medicoes/7b-scaffold/` (sha256 na spec).
- **Próximo (21/10, 7 dias de shadow):** medir a relevância do R1 com o detector da auditoria 7a (itens R1
  × respostas posteriores), descontando a continuidade de assunto, que favorece o R1 por construção.
  Depois, ativação comparada (metade dos agentes ou blocos de tempo) e a auditoria de novo. Ativar é
  decisão do Toto.

## 2026-10-14 (fim de tarde) — D49/D50 executado; npm 3.6.0 publicado

- **Produção (17:19 UTC):** drop-in `d49-temporal-shadow.conf` fora do `nox-mem-api` (guardado em
  `/root/medicoes/2026-10-14-d49-dropin/`); `search_telemetry.was_temporal_query` gravado em toda
  busca, 0/1/2 (nox-workspace#57 `36d347c8`). Smoke: ids 15405–15407 = 0/1/2, `probe:smoke-d49`.
  Seções 239/239 antes e depois. Medir o gatilho do #33 só a partir de 17:19 UTC (antes é `DEFAULT 0`).
- **npm:** nox-mem#43 (`ba2cd6f2`) porta `requesting_agent` + `was_temporal_query` (schema **v20**),
  `NOX_AGENT_NAME` no README. 733 testes, 729 passam, 0 falham, 4 skipped preexistentes; mutações
  na INSERT e na migração pegas.
- **3.6.0 pronta, não publicada** (tag `v3.6.0` em `1064bd0c`, movida do `5bb40ac` antes de qualquer
  publish). Leva #42, #43, #45 e **#46**, os dois últimos achados no smoke do tarball em HOME limpo:
  - **#45** (`2b093c62`): o CLI do tombstone guardava argumento relativo como digitado e recusava chave
    fora do workspace. Agora aceita a chave como `tombstones` lista **ou** caminho a partir do cwd; se as
    duas leituras existirem e diferirem, recusa. Portado para produção: nox-workspace#58 (`67ab237a`),
    deployado (`pull` + `tsc`; só CLI).
  - **#46** (`1064bd0c`): standalone (sem `$OPENCLAW_WORKSPACE` e sem `/root/.openclaw/workspace`) passa
    a chavear a partir de `~/.nox-mem` (`lib/workspace.ts`). Antes: chaves `../../../home/u/…`, arquivo
    de entity nunca roteado, `watch` vigiando 0 diretórios, `reindex` sempre recusando. A v20 reescreve
    uma vez as chaves de quem vem da 3.5.x (marcador em `meta`, backup `<db>.pre-v20-keys.bak`); sem
    isso o primeiro reingest duplicaria tudo. Módulos só da origem (session-distill, cross-search,
    project-context-gen, api-impact) mantêm o default antigo. Produção não muda (tem a pasta da origem).
  - Suíte 740: 736 passam, 0 falham, 4 skipped preexistentes. Tarball final shasum `32af0ae9`: smoke
    verde (chaves `memory/…`, entity com 3 seções, adoção no rename, chave colada com cwd `/`, schema 20).
  - ✅ **PUBLICADA 14/10 ~18:47 UTC = `latest`** (stage id `c4efe362`, approve do Toto). Smoke do
    registry em HOME limpo: versão 3.6.0, chave `memory/a.md`, reingest 0 new / 1 unchanged, schema 20.
- **Item 2 fechado sem objeto (medido):** os agentes **não buscam** no nox-mem. Outubro: 48
  buscas/dia, todas da `semantic-canary.sh`; desde 01/09, 0 `nox_mem_search` nos transcripts dos
  agentes (`/root/.claude-nuvini-team/projects/`; 4 chamadas MCP no total: 2 ingest, 1 stats, 1
  cross_search). Eles escrevem (ingest, session-distill) e recebem memória pelo brief que o cron
  `nox-mem-brief-refresh.sh` gera a cada 15 min (`brief_log.agent` = nox/atlas/…; NULL = hooks do
  Mac). A canária passou a mandar `X-Agent-Name: semantic-canary` (editada na VPS, script não
  versionado; backup `semantic-canary.sh.bak-pre-agent-name-20261014`). **Consequência para a fila:**
  latência de busca (item 6) não tem tráfego de agente para melhorar; o item 7 (o brief é lido e
  usado?) vira a pergunta central, e "servido" no `brief_log` mede geração do cron, não leitura.
- **Item 7 (o brief serve?) — subido pelo Toto e começado (14/10, só leitura):**
  - **Chega ao prompt: sim.** Cron `nox-mem-brief-refresh.sh` (:07/:22/:37/:52) grava
    `agents/<p>/brief/MEMORY.md` (main → `workspace/brief/`); o hook `bootstrap-extra-files`
    (`hooks.internal.entries`, `paths: ["brief/MEMORY.md"]`) entra no contexto de bootstrap, e o backend
    Claude CLI do OpenClaw 2026.7.2-beta.7 o anexa ao prompt de sistema **em toda execução**
    (`--append-system-prompt-file`, `systemPromptWhen: "always"`). Prova: um prompt de sistema que sobrou
    em `/tmp/openclaw/openclaw-cli-system-prompt-iAlfiE/system-prompt.md` (forge, 30/09 22:31) contém o
    brief gerado às 22:22. O log do gateway não registra a injeção.
  - **Exposição (7 dias):** turnos do assistente desde 07/10: main 571, boris 1.310, forge 140,
    cipher 95, nox 23, **atlas 0, lex 0**. O `brief_log` registra 6.720 itens "servidos" por agente
    (13.440 para nox, que alimenta main e nox) em 7 dias porque conta **cada geração do cron**, inclusive
    para agentes sem nenhum turno.
  - **Conteúdo:** 195–340 chunks distintos por agente na semana; idade média dos itens **91–154 dias**
    (exemplo do forge: incidentes e relatórios de abril, pain 1,0).
  - **Uso: nenhum sinal explícito.** O brief diz "detalhe de qualquer item: `nox_mem_search` por
    id/título": 0 chamadas desde 01/09; 0 menções a `(chk N)` nos 191 transcripts de outubro.
  - **Uso implícito medido (`audits/2026-10-14-brief-usage.md`):** 1.120 respostas de 4 agentes,
    21/09–14/10. **0 de 9.398 pares** (item no brief do prompt × resposta) com traço estrito ou fuzzy.
    Controle positivo: 22 acertos no braço "futuro", que são chunks derivados das próprias conversas
    (session-distill, EOD) entrando no brief depois ⇒ o detector enxerga sobreposição quando existe.
    A v1 deu 8 acertos falsos (`EVOLUTION` casou "Marginal Revolution" por substring); corrigido na v2.
    Não mede influência sem traço textual (isso é o 7b, sonda de ação).
  - **Leitura:** o brief é entregue e não é usado de forma visível; seleciona pain global de abril
    enquanto o trabalho dos agentes é recente e próprio. Mudar a seleção é ranking (regra 5: `feat` +
    shadow); esta medição é a linha de base. Decisão de rumo é do Toto.
- **Falta:** conferir `kg-confirm` hoje 23:00 UTC; reindex dos agentes 15/10 23:00 UTC.

## 2026-10-14 (tarde) — item 3 (escrita sem perda) em produção

- **No ar desde 14:34 UTC**: nox-mem#42 (`95ccf0ea`) e nox-workspace#56 (`9a509eab`). Desenho e
  porquês em `docs/DECISIONS.md#D-2026-10-14c`. Reingerir arquivo não troca mais ids; arquivo apagado
  ou movido vira tombstone (`nox-mem tombstones`); rename mantém id por adoção de arquivo inteiro.
- **Revisão:** Codex NO-GO (5 achados) → consertos → NO-GO (3) → consertos → GO. Kimi GO (2 achados
  aplicados; a casca cortou ~31 KB do início da saída com `tail -c 60000`, veredito inteiro).
- **Testes:** npm 724, 0 falhas (`write-path.test.ts`, 22 casos, cada conserto com mutação pega). VPS
  (Node 24, `/root/medicoes/2026-10-14-write-path`): write-path 22/22; os outros 135 arquivos
  idênticos à baseline `origin/main` (9 falhas preexistentes nas duas).
- **Deploy conferido:** antes 52.931 chunks / 52.929 vetores / `compiled == frontmatter == 239`;
  depois igual, com 1 vetor a menos até o catch-up de 4 h (o chunk que mudou). Smoke: regravar
  `decisions.md` e uma entity idênticos → entity `0 new, 3 unchanged`; `decisions.md` `1 new, 21
  unchanged, 1 removed` porque o último chunk estava atrás do disco (perda do debounce antigo).
- **Primeiro efeito grande:** `reindex` dos bancos dos agentes em 15/10 23:00 UTC (dia ímpar) colapsa
  as duplicatas (~2.000 por banco). Conferir no `/var/log/nox-maintenance.log`: `deleted` alto,
  `ratio` ~100%, `ingest-errors=0`. A partir daí, `tombstones` lista os `missing-at-reindex`
  (incl. mac-docs PESSOAL/BANCOS): marcar com `tombstone-keep` os mantidos de propósito.
- **▶️ Próximo (do plano aprovado):** (1) `kg-confirm` hoje 23:00 UTC; (3) agentes se identificam
  (`X-Agent-Name` / `NOX_AGENT_NAME`); (4) D49/D50 execução. Release npm 3.6.0 com o item 3 só com
  o stage approve do Toto.

## 2026-10-14 (madrugada) — fechamento: itens 1, 2 e 9 em produção, 27 arquivos de volta, npm 3.5.2 aguardando login

- **Embeddings (item 2) — fechado.** Fix em produção (nox-workspace#54) e no npm (nox-mem#40). O scan dos
  49.511 vetores achou **919** que não eram `RETRIEVAL_DOCUMENT` (907 na faixa 0,90–0,97 = vetor de pergunta;
  7 abaixo de 0,90 = vetor velho para texto atual); trocados (`ops_audit` 356). Prova: 40 reembedados batem a
  cosseno 1,000000. Scripts: `/root/nox-reembed-query-vectors-2026-10-14.mjs`.
- **Quem busca (item 9 do pedido = item 2 do v6) — em produção** (nox-workspace#55): `requesting_agent` grava
  `<superfície>:<agente>` (`http`, `mcp`, `cli`, `answer`, `reflect`, `eval`) e `probe:<agente>` quando vem
  `track=false`. Conferido: `probe:smoke-1014` e `http:unknown`. ⚠️ Os agentes ainda não se identificam: falta
  mandar `X-Agent-Name` (HTTP) ou `NOX_AGENT_NAME` (MCP) — sem isso tudo cai em `*:unknown`. Próximo passo do item.
- **Discurso = produto (item 1) — docs feitos** (memoria-nox#577): README, CONFIGURATION, COMPARISON e
  POSITIONING sem knobs de eval apresentados como produto; 4 variáveis fantasma removidas. `.env` de produção
  sem `NOX_TEMPORAL_BOOST_MODE` (backup `.env.bak-pre-flag-cleanup-20261014`). **Decisão em aberto:** D49/D50
  (temporal path: implementar com gate ou NÃO FAZEMOS).
- **28 arquivos compactados sem disco:** 27 restaurados do `nox-mem-pre-vacuum-20260428-1204.db` (Pesquisa),
  3.443 chunks, filtro de privacidade aplicado (5 redações), `ops_audit` 357. O 28º (waiver de debênture da
  Nuvini, compactado em 27/04, antes do backup) fica como resumo; o `.docx` original está no Mac.
- **Banco agora:** 52.928 chunks, 52.928 vetores, `compiled == frontmatter == 239`, 1 resumo de compact restante.
- **npm 3.5.2 = `latest`** (shasum `0f615820`; aprovado pelo Toto em 14/10 ~00:03 BRT; smoke em HOME limpo ok).
  Um segundo `npm stage approve` do mesmo id dá `E404`: significa já aprovado, conferir `npm view nox-mem dist-tags`.
- **D49/D50 decidido:** NÃO FAZEMOS #33 (D-2026-10-14b).
- **▶️ Amanhã, 2026-10-15 (tudo aprovado pelo Toto), nesta ordem:**
  1. Conferir o `kg-confirm` (`grep -A3 kg-confirm /var/log/nox-maintenance.log | tail`): `evidence_gone` ~85.
  2. **Item 3 do ROADMAP v6, escrita sem perda:** NOOP por hash de conteúdo (reaproveita vetor **e id**),
     tombstone soft em delete/rename (nunca apaga sozinho; respeitar o D-2026-09-30), `ingestFile` sem fechar
     o handle do `getDb()`. Conferir junto: `reindex` com `skipDelete`, `mark.ts`/`superseded_by`,
     `SCHEMA_VERSION`. Fluxo: nox-mem (npm) → port para nox-workspace → testes na VPS (Node 24, cópia isolada
     em `/root/medicoes/`, rodar por arquivo e em série: há 3 arquivos com crash nativo intermitente).
  3. **Agentes se identificam:** `X-Agent-Name` (HTTP) e `NOX_AGENT_NAME` (MCP) na config do OpenClaw
     (`~/Claude/Projetos/openclaw-vps/infra/`).
  4. **D49/D50:** tirar o drop-in `d49-temporal-shadow.conf`; escritor do `was_temporal_query`; portar o
     `requesting_agent` para o npm.
- **Conferir hoje às 23:00 UTC:** `kg-confirm` com `evidence_gone` ~85 (era 753). Domingo 18/10: `compact SKIPPED`.

## 2026-10-14 — `compact` pausado, 182 arquivos restaurados, 681 relações do KG com evidência de volta

- **O que aconteceu:** a sessão de ideias (13/10) virou auditoria de ROADMAP contra produto. O
  achado maior: `nox-mem compact` rodava todo domingo e apagava os originais (10.204 chunks → 210
  resumos desde abril), levando a evidência de 610 relações do KG. Detalhe e números em
  `docs/DECISIONS.md#D-2026-10-14`.
- **Feito em produção (aprovado pelo Toto):** flag `/root/.openclaw/DISABLE_COMPACT` +
  openclaw-vps#45; reingestão dos 182 arquivos ainda em disco (`ops_audit` 354, 43.284 → 49.511
  chunks); evidência reapontada (`ops_audit` 355, 681 relações; 85 seguem decaindo); `vectorize`
  em lote (6.817 como `DOCUMENT`). Validado: 49.511/49.511 vetores, `compiled == frontmatter ==
  239`, KG 15.620/17.753.
- **Próximo:**
  1. **Item 2 do ROADMAP v6:** corrigir o `ingest.ts:182` (embed inline usa `RETRIEVAL_QUERY`
     para documento; censo de 1.000 chunks: 2,6% afetados) e fazer a passada `DOCUMENT` que acha
     e troca os vetores errados. Mexe no vec0: snapshot + janela.
  2. **ROADMAP v6** (aprovado): o produto real (knobs do eval fora do "SHIPPED"; flags mortas;
     pilar A sem troca de provider no embedding; A2/P4 fora do npm), as prioridades da sessão e o
     que sobra do roadmap antigo.
  3. `kg-confirm` das 23:00 UTC de 14/10 deve confirmar as 681 relações: conferir
     `kg-confirm ... evidence_gone` no `/var/log/nox-maintenance.log` (esperado ~85).
- **Armadilha nova:** `ingestFile` fecha o handle do `getDb()`; op que o chama dentro de
  `withOpAudit` termina `failed` com o trabalho feito.

## 2026-10-13 — data note da telemetria PUBLICADA: `10.5281/zenodo.23354363` (concept `23354362`)

- **Publicada pelo Toto em 2026-10-13.** Conferido pela API pública (`published`, 4/4 md5 = disco) e doi.org 200. Card no labf.bio (site-labf #15, `abcc9bf`), EN e PT conferidos no ar. Infra das vozes: Claude#127 mergeado (`1000885`). Readback ok: 15 campos, 4 arquivos (PDF 6 p., `.md`, `code-v1.0.zip`, `SHA256SUMS`), PDF com a linha do DOI. Relações: `describes` o dataset `10.5281/zenodo.23130191`; `references` arXiv:2606.06448 e o relatório nox-mem v1.0.6; `issupplementedby` a tag `datanote-v1.0` (GitHub 200).
- **Título:** *Expensive writes, noisy reads: provider-call telemetry from a production agent-memory system* (escolha do Toto). Layout = preamble do Paper B.
- **Código:** `datanote-telemetry/` (PR #574, merge `6fdcd42`): `analysis.py` (recalcula do Zenodo), `parity.py` (79 amarrações número→métrica, selftest 12/12 mutações), `figure.py`, `pdf-build/`, `deposit/deposit.py` (sem chamada de publish).
- **Revisão:** Grok + Codex (leitura completa) → correções → Grok GO no diff + Kimi leitura completa (0 HIGH, 1 MEDIUM aplicado: razão por chamada 55× bruta, ~25× sem as linhas com flag). Registro em `REVIEW-rc2-grok-codex-2026-10-13.md` e `reviews/`.
- **Opcional:** nova versão do dataset com `isdescribedby` apontando para a nota.
- **Infra (repo Claude):** PR totobusnello/Claude#127 (mergeado): as 6 cascas passam a usar `--keep-output` (a opção já existia; as cascas não a usavam) e ficam proibidas de canalizar o stdout. Motivo: Kimi e Codex cortaram a saída com `tail -c 60000` (os achados sobreviveram; recuperados dos logs dos CLIs).

## 2026-10-07 (noite) — fechamento: Paper 0 publicado, metodologia fechada, próximos passos

**Próxima sessão (decisão do Toto):**
1. **Paper de metodologia — JÁ NO `7_problems`** (PR #114, `fa53366`): `PNP_AI/drafts/methodology/` (README + `METHODOLOGY-v4.md`, *Certify, don't vote*, 8.572 palavras; leitura completa Codex+Fable NO-GO → v4 → confirmação do diff Fable GO, 2 frases do Codex corrigidas in place). Continuar **lá**, começando por `PNP_AI/notes/handoff_papers_2026_10_07.md` (7_problems PR #116). A cópia em `memoria-nox/paper2-interventional/_sprint-2026-10-04/metodologia/` ficou não versionada e é só histórico. Pendentes: `[NIGHTLY-32]` (ok do Toto na sessão do 7_problems para os 31 certificados no job noturno; sem isso, "1 nightly plus 31 re-verified on 2026-10-05") e venue (Toto: depois). O checkout local do 7_problems só vê o #113/#114 depois de `git pull` (a sessão `7-problems-63` tem mudanças não commitadas).
2. **Data note do dataset de telemetria** (`10.5281/zenodo.23130191`): conversar escopo; fica no memoria-nox. Ideia: custo por fase (construção/consulta/manutenção) de manter memória de agente em produção, 4–6 p.

**Feito hoje (além do Paper B abaixo):**
- **Paper 0 (7_problems) PUBLICADO pelo Toto:** *The Unit Gap Is Base-Dependent: A Mechanically Verified Refutation and a Cross-Base Census*, preprint v1.0, DOI `10.5281/zenodo.23226734` (concept `10.5281/zenodo.23226733`), isSupplementedBy artefatos `10.5281/zenodo.21630762`. Conferido pela API (`published`, md5 = disco) e doi.org 200. Texto = `main.tex` corrigido (Theorem 7 refutado pela nota `0x03de`, fórmula de 9 portas negada, Tarui/3n−3, 4 campos de bib). `arxiv-submission/` congelado (arXiv `submit/7912234` em moderação desde 08-05; o corrigido vira v2). 7_problems PR #113 (`8ce9c38`). A nota do Theorem 7 (`theorem7/`) não está em nenhuma versão Zenodo dos artefatos (todas de 27/07): cortar v1.0.3 dos artefatos se quiser citá-la por DOI.
- **labf.bio:** todos os papers linkam para o Zenodo (concept DOI), nenhum PDF hospedado, sem menção a arXiv (site-labf #3 e #9).
- **Regra nova gravada** (`feedback_review_loop_needs_a_stopping_rule`): após GO duplo, só diff e só FALSO barra; LOW nunca gera versão. Aplicada hoje: metodologia e Paper 0 fecharam em 1 leitura + 1 confirmação.
- **Codex** agora logado em `lab@generantis.com.br` (o workspace da Nuvini ficou sem créditos).

## 2026-10-07 — Paper B v2.0 PUBLICADO: `10.5281/zenodo.23223385`

- **Publicado ~21:22 BRT** pelo Toto. Versão 2.0 do concept `10.5281/zenodo.21964093` (versões: 1.9, 1.11, 1.12, 2.0). Título: *A registered horizon that outlived the intervention the trial ran: a pre-registered randomized trial of memory dosing in a production agent fleet*. Conferido pela API pública (`published`, 6/6 md5 = disco) e doi.org 200.
- **Texto = rc28** (`paper2-interventional/_sprint-2026-10-04/B-v2-rc28.md`); arquivos `registered-horizon-outlived-the-intervention-the-trial-ran-v2.0.{md,pdf}` (77 p.). Análise registrada v4: nada rejeita. Sham da janela: 132 vs 81–122 nas épocas w=4 (790 vs 449–583 é contrafactual). Vale também como emenda agrupada do registro Zenodo (OSF yf7d2 inalterado). Tag `paper2-v2.0` → `73b3f262`.
- **Leituras finais:** Codex e Fable GO no rc28 (só-falso); Grok e Fable NO-GO no rc27, achados aplicados. Lição gravada: revisão precisa de regra de parada (rc6→rc28 foi laço).
- **Fila:** ver o bloco de fechamento acima.

## 2026-10-05 — Paper A v1.1 PUBLICADO: `10.5281/zenodo.23163119`

- **Publicado 16:18 BRT** pelo Toto. Versão 2 do concept `10.5281/zenodo.22181414` (v1.0 = 22181415). Título novo: *Spare capacity, narrow surface: the exposure record of a production agent-memory system*. PDF `spare-capacity-narrow-surface-v1.1.pdf`, 53 p. Conferido pela API pública (`published`, 18 arquivos, md5 dos 5 novos = disco) e doi.org.
- **Texto = rc18** (`paper2-interventional/_sprint-2026-10-04/A-v1.1-rc18.md`, byte-idêntico ao `.md` depositado). Caminho: rc4→rc8 regressões do Codex; rc9 passe `avoid-ai-writing` no texto inteiro; rc10→rc18 Fable + Codex + DeepSeek, com leitura **completa** e veredito GO/NO-GO antes do Publish (Fable GO no rc15 inteiro e em cada diff até o rc18; Codex completo no rc16, achados aplicados). Cada rodada tem `REVIEW-A-*`, `APPLY-A-*` e `parity-rcN.py` com selftest.
- **Retirada declarada:** a frase da v1.0 «cinco dias seguidos sem item novo, idade mínima +1,00/dia» não tinha artefato e era falsa (52 itens em 20/08); a descrição da v1.1 registra.
- **Pacote:** `deposit/paperA-v1.1/` (build-package.py com censo de citações 97/0 e gate de privacidade; deposit-v1.1.py; DRAFT-READBACK.md). PRs #564–#568.
- **~~Próximo (A)~~ feito:** PR #569 mergeado 2026-10-05 (`MANUSCRIPT.md` = v1.1 depositada; `claims_check.py` + scripts de `measurement/` portados para o inglês; a mudança local do `claims_check.py` entrou no PR). O Paper A não tem pendência que bloqueie nada. Abertos, não bloqueantes: item 5 dos *Open items* (varredura sistemática de afirmações envelhecidas, para uma eventual v1.2) e a emenda agrupada do pré-registro, que sai junto com o depósito do Paper B. A pendência de 09-29 sobre `e20260826T060003Z.db` está resolvida na v1.1 (o texto declara a poda, §5.6).
- **Próximo (B):** sham da janela inteira (`job-janela2`, VPS de Pesquisa, ETA ~2026-10-07T03:00Z) → integrar, aplicar o texto do Apêndice B de `LASTRO-B-item10.md`, revisão final, depósito. Lastro item 10 fechado (manifesto 50 artefatos, 2 pernas 16/16).
- **B em 2026-10-06 13:55 BRT:** texto CONGELADO = `_sprint-2026-10-04/B-v2-rc22.md` (título *A registered horizon that outlived its intervention*). Reanálise conforme o registro (`out/ITT-REGISTRADO-v4-2026-10-05.json`): nada rejeita. GO do Codex no rc21 (recibo em `_sprint-2026-10-04/receipts/`) e do Fable no rc18; vereditos em `REVIEW-B-rc16-to-rc21-2026-10-06.md`. Censo tentado e não restaurado (`B-censo/GATES.md`). Falta: sham → leitura curta das 2 vozes → lastro (artefatos rc7–rc22 fora do manifesto) → PR → Zenodo (Toto publica).

## 2026-10-04 (noite) — apelação do arXiv ENVIADA: `MOD-107053`

- **Enviada 22:38 BRT** pelo Toto: https://arxiv-org.atlassian.net/servicedesk/customer/portal/2/MOD-107053. Anexo: paper **v1.0.6** (`10.5281/zenodo.23147633`, PDF md5 `6bf378c01d8e35b672f5b66e899c6f86`). Uso único: aguardar a resposta, não reenviar.
- **Evidência por query do §6 publicada:** `10.5281/zenodo.23146656` (saídas sem texto de benchmark, `verify_dataset.py` confere 135 números e afirmações: 132 contra arquivos, 3 aritméticos; 12 grupos declarados não recomputáveis).
- **v1.0.6 (PR #562):** o scorer do §6 creditava id repetido a cada ocorrência (3 queries do Mem0 com nDCG > 1). Corrigido; nove valores do Mem0 caem no máximo 0,004, nenhuma ordem muda. §6.3.2 sem afirmação causal sobre colisão e ablação de tipo de tarefa ("the lead persisted").
- **Recibo do arXiv de 1/7: `Categories: cs.IR`** (sem cs.LG). A oferta de tirar o cs.LG saiu da carta.
- **Próximo:** Paper A (rc3 tem 14 achados confirmados de Grok/Gemini + 4 vozes a reexecutar com o `adversary-run.sh` novo, PR Claude#106); Paper B (sham v2 concluído, p = 1/21, resultado em `_sprint-2026-10-04/B-sham-v2/job-v2b/`); workdir do sham na VPS de Pesquisa (1,7 GB) a apagar.

## 2026-10-04 — bancos do ensaio P2 saíram da produção (−5,2 GB)

Conferido antes: a análise ITT fechada (`estimador_itt.py`, `rerandomizacao.py`,
`controles_instrumento.py`, `cobertura_e_m10.py`) **não lê banco nenhum**. As entradas dela são
episódios, vereditos, `p2-serving.ndjson`, a designação e o assignment, e todas estão no lastro
(Mac + Pesquisa). Banco só entra no sham/replay do B e em medições do `DEVIATIONS`.

| banco | antes | agora |
|---|---|---|
| `corpus-preservado-20260908.db` | `srv1826603:/var/lib/nox-mem/p2/` (cópia única) | `srv1465941:/var/backups/nox-mem/paper2-bancos-ensaio/` |
| `corpus-SERVING-REAL-e20260903-recuperado.db` | idem | idem |
| `corpus/e20260907T060001Z.db` | `srv1826603:/var/lib/nox-mem/p2/corpus/` | `…/paper2-bancos-ensaio/corpus/` |
| `corpus/p2-ord-ro-2026-08-26.db` | idem | idem |

sha256 recalculado **no destino** (4/4) + `quick_check` ok + `RECIBO.txt`; manifesto
`p2-bancos-ensaio.sha256` nas duas pontas; aviso `ONDE-ESTAO-OS-BANCOS.txt` na produção.
Disco da produção: 26 → **31 GB livres** (69%).

⚠️ `measurement/gera-shams.py`, `measurement/roda-sham.sh` e o `scripts/ordem.mjs` da VPS têm o
caminho antigo fixo. Para rodá-los, copiar o banco de volta (~5 min) ou rodar na Pesquisa.
Os caminhos citados no `DEVIATIONS` são registro histórico e ficam como estão.

🔴 **Pendência do Paper A:** `MANUSCRIPT.md:1150` cita `e20260826T060003Z.db` como procedência de
uma rodada, e esse banco **não existe em lugar nenhum** (foi podado; procurei nas duas VPS e no Mac).
O B já declara isso (`MANUSCRIPT-B.md:447`); o A precisa da mesma declaração.

## 2026-09-29/30 — faxina: corpus 66.878 → 43.255, índice vec0, crons, nox-mem 3.5.1, Paper 1 v1.0.2 no Zenodo

### ▶️ PRÓXIMO PASSO

Nada pendente do lado técnico. Único item aberto é do Toto: conferir em
openreview.net/profile se a conta do TMLR saiu da moderação (bloqueio desde 12/09).

### O que mudou em produção (VPS `srv1826603`)

| quando (UTC) | o quê | registro |
|---|---|---|
| 29/09 10:29 | duplicatas exatas **no mesmo arquivo** apagadas (66.878 → 60.158) | ops_audit 317 |
| 29/09 10:42 | timeout no embedding da query (`NOX_QUERY_EMBED_TIMEOUT_MS`, 5 s → FTS5) | nox-workspace#49 |
| 29/09 19:50 | query string da API via `URLSearchParams` | nox-workspace#51 |
| 29/09 20:13 | duplicatas exatas **entre arquivos** que não voltam no ingest (→ 51.919; textos distintos inalterados) | ops_audit 318 |
| 29/09 20:37 | semantic-canary aceita o envelope `{results, vaultFacts}` (quebra causada pelo #51) | openclaw-vps#36 |
| 29/09 20:30 | `decay-watch` voltou a rodar (diretório do log não existia) | — |
| 29/09 ~23:00 | crons `seh-report-daily` e `bvv-extract` apagados; aplicador sem as 7 linhas `p2-` | openclaw-vps#37, nox-workspace#52 |
| 30/09 01:21 | índice vec0 reempacotado (68 → 51 blocos; KNN ~−20%) | ops_audit 320, D77 |
| 30/09 15:42 | importação estática de abril removida: `shared/imports/Claude/skills/` + 2 cópias dos planos do memoria-nox (→ 43.255; 34 protegidos ficaram) | ops_audit 322, nox-workspace#53 |

Estado ao fechar: **43.255** chunks, 43.255 vetores, 0 órfãos, `compiled == frontmatter == 239`,
índice em **47** blocos (o vec0 devolveu sozinho os que a última limpeza esvaziou), KNN mediana
~297–323 ms, canário OK, epoch de 30/09 com integridade ok. Snapshots pré-op em
`/var/backups/nox-mem/pre-op/` (retenção 7 d).

### Fora da VPS

- **nox-mem 3.5.0 e 3.5.1 publicados no npm** (3.5.1 = parser de query + CodeQL no repo; tag
  `v3.5.1` em `75e6733`). Publicar = `npm stage publish` aqui + `npm stage approve` do Toto.
- **Paper 1 v1.0.2 no Zenodo**: DOI `10.5281/zenodo.23041503` (v1.0 = `22649269`, concept =
  `22649268`); citações do repo apontam para ele; tag `paper-v1.0.2` em `ca83841`.
- **memoria-nox**: CodeQL religado (estava manual desde 22/06 e os alertas congelados em 15/06);
  Docker removido (nunca buildou); `staged/` fora do CodeQL e documentado como snapshot congelado;
  `abstract.md` e bloco do TechRxiv alinhados ao paper.

### Decidido pelo Toto (não reabrir) — detalhe em `D-2026-09-30`

- Ficam na memória: `memory/mac-docs/PESSOAL` e `BANCOS` (arquivos de origem já não existem no
  disco), o resto de `shared/imports/` (3.095 + 1.218 chunks) e os 579 grupos de texto repetido
  em arquivos vivos (1,3% do banco).
- O token npm de id `61c1ff` não será revogado.

### ⚠️ Armadilhas descobertas (valem para a próxima sessão)

- O watcher **ignora arquivo apagado**: tirar o arquivo do disco não tira o chunk do banco.
- A `/api/search` lê o **banco principal**; o epoch serve só o `/api/brief`. Mexer em `vec_chunks`
  exige parar API e watcher (janela xx:21–29, sem health-probe nem canário).
- `withOpAudit` recusa `opName` fora de `^[a-z0-9-]{1,32}$` — aborta antes do snapshot.
- `shared/imports/Claude` é um clone embutido do repo `Claude` (gitlink sem `.gitmodules`,
  parado em 24/04), não um submódulo.
- A rede do escritório do Toto (Fortinet) bloqueia porta 22 e Tailscale: VPS só de casa.

---

## 2026-09-23 (00:40Z) — o sham não precisa de 82h: 3 minutos mostram que ele não teria poder

### ▶️ PRÓXIMO PASSO

✅ **DECIDIDO pelo Toto em 2026-09-22 22:36 BRT — o Paper A vai primeiro, o B depois**
(`D-2026-09-23`). O próximo trabalho é a lista do fim do `MANUSCRIPT.md`: as seis
reconciliações do A. O B não está cancelado, está **a seguir**.

**Não lançar as 21 corridas.** O que elas produziriam já é conhecido, e custaria de 82h
(desenho de ontem) a 165h (desenho corrigido, com controle positivo).

### O que foi medido, e em quanto tempo

| corrida | escopo | resultado | custo |
|---|---|---|---|
| calibração | 20.232 estados, `--w 4` | `exit=0`, **3h55** · `mexeu=0` | 3h55 |
| sonda 2 | **1** estado de tratamento, `--w 4 --w 100000` | `mexeu=0` nas duas doses | **21 s** |
| sonda 3 | **132** estados — TODOS em que a produção registrou alteração | `mexeu=0` nas duas doses | **2m49s** |

Artefatos: `out/NOGO-replay-sonda{2,3}-2026-09-23.json` + a lista de ts.

### 🔴 O achado, e como NÃO o ler

O replay, rodado hoje, devolve `churn = 0` **nos 132 estados em que a produção registrou
`ids_tratado ≠ ids_controle`** — inclusive com dose absurda (`w = 100.000`). O instrumento
imprime:

> ⛔ NO-GO: `w ≥ 100.000` não movimentou nenhum estado. […] Isto é um RESULTADO.

⚠️ **Não é.** Ou melhor: não é *esse* resultado — ler isto como *"o canal não existe"*
contradiria o controle positivo do próprio §5, que **passa em 6 de 6** epochs de
tratamento (2,83% a 5,65%). Duas medidas do mesmo fenómeno em contradição direta.

🔴 **ERRATA, 20 min depois e por medição.** A primeira versão desta entrada atribuiu o
zero ao viés do `SPEC §5` — *"o replay descarta os briefs em que a dose agiu"*
([[feedback_replay_drops_exactly_the_briefs_where_the_dose_worked]], 06-09). **Está
errado, e o próprio artefato desmente:** aquele defeito produz `erro` + `continue`, e nos
264 itens de `sonda3` há **zero** campos `erro`. O replay processou os 132 estados
limpos, emitiu `boosts_emitidos: 19` em cada um, e mediu `churn: 0`.

**A hipótese que resta** (não medida, não concluir sem a testar): o §5 diz que o
comparador é lexicográfico em `(last_served, −salience)` e o bónus entra na coordenada
**subordinada**. Se o serve-state derivado hoje não reproduz os **empates de
`last_served`** que existiam quando a produção rodou, os estratos ficam singletons e a
coordenada subordinada nunca decide ⇒ `churn = 0` para qualquer `w`, inclusive 100.000.
Isso seria infidelidade do **serve-state**, não do casamento do brief. Teste barato:
comparar a distribuição de tamanhos de estrato de `last_served` no serve-state derivado
contra a que a produção viu.

### Consequência para o sham — e é ela que dispensa as 82h

O sham compara o REAL contra 20 shams **através do replay**. Se o replay devolve zero onde
a dose age, então:

- o REAL é **0** (medido);
- cada sham é 0 (não podem ser mais que o real, por construção do viés);
- `p = #{sham ≥ real} / 21 = 21/21 = 1,0`, **por construção, não por medida**.

⇒ O sham não pode falsificar especificidade, porque o seu instrumento é cego ao efeito
cuja especificidade ele deveria testar. Não é "resultado nulo": é **teste sem poder**, e
a diferença tem de estar no texto do Paper B.

### Duas correções minhas, registadas

1. **Não é expiração dos designados.** `boosts_emitidos: 19` em todos os estados — a
   designação carrega e os boosts aplicam. A hipótese do relógio (`julianday('now')` +
   janela de 30 d encerrada em 20-09) está **descartada por medição**.
2. **O custo é por-estado, ~0,7 s, com setup de ~20 s.** Logo `--so-ts-file` corta o custo
   proporcionalmente — foi o que tornou as sondas viáveis. Recortar a janela **era** uma
   opção válida; o que a dispensou foi o achado, não o custo.

### ⚠️ E o `--w` tem uma armadilha que custou a calibração inteira

`replay-oportunidade.mjs:491` — `const doses = MODO === "dose" ? (A.w ?? [2, 100000]) : [null]`.
O **default já traz o controle positivo**. Passar `--w 4` não acrescenta: **substitui**, e
desliga a dose absurda. Foi o que fez a corrida de 3h55 devolver um zero ininterpretável.
Quem rodar `--modo dose` à mão passa **sempre** a dose absurda junto.

---

## 2026-09-22 (manhã) — o sham queimou 12h e mediu ZERO; loop abortado, calibração no ar

### ▶️ PRÓXIMO PASSO

🔄 **Job desacoplado na VPS OpenClaw** (`ppid=1`, sobrevive a fechar sessão/Mac), lançado
`2026-09-22 13:46:32Z`, teto de **8h** ⇒ decide até `21:46Z` (18:46 BRT).

```sh
ssh -n root@<VPS-OpenClaw> 'cat /tmp/calibra-real/RECIBO.txt; tail -3 /tmp/calibra-real/PROGRESSO.ndjson'
```

Ele responde **uma** pergunta, e é a que bloqueia tudo: **quanto tempo UMA corrida do
replay realmente precisa.** Instrumento: `/root/calibra-real.sh`.

| ler assim | |
|---|---|
| `REAL exit=0 dur=Ns out_existe=sim` | temos o número: o sham inteiro custa `21 × N` sequencial |
| `exit=124` a 28.800s | ainda **não medido** — mas aí a série do `PROGRESSO.ndjson` diz se estava progredindo ou travado |
| `PROGRESSO.ndjson` com `cpu_s` parado entre amostras | travou; não é lentidão |

### O que aconteceu com o sham lançado ontem

**12 corridas, 12 × `exit=124`, ZERO `.json` produzidos.** O loop rodou das 01:40Z às
13:45Z e não mediu nada. Abortado à mão, com a razão gravada em `/tmp/sham-out/RECIBO.txt`.

Dois defeitos, e nenhum é do replay:

1. **O `roda-sham.sh` promete no comentário o que não implementa.** Está escrito *"a corrida
   REAL primeiro: é o baseline, e se ela falhar nada do resto vale"* — mas não há `exit` ali.
   O REAL saiu 124 na primeira hora e o loop seguiu por mais onze. Promessa no cabeçalho
   não é implementação.
2. **O teto de 3600s veio de uma projeção que nunca foi medida** (o cabeçalho projeta
   "21 corridas ≈ 5h de CPU", ou seja ~14 min cada). O medido é ≥60 min. Não é contenção:
   o replay fica em **96,7% de um core** com load 1,47 em 2 vCPU.
3. **O replay não emite progresso até o fim.** Foi isso que tornou as 12 horas ilegíveis —
   «morreu a 5%» e «morreu a 95%» têm saída idêntica. Daí o amostrador na calibração.

⚠️ **`pkill -f <padrão>` casa a linha de comando do próprio shell que o executa.** Ao matar
o loop, o `pkill -f "replay-oportunidade.mjs"` matou o `bash -c` do ssh antes do `printf`, e
o recibo ficou sem a nota de abort até eu gravá-la numa segunda chamada.

### Se a duração inviabilizar K=20

Otimizar o replay **é legítimo aqui**, ao contrário do que a intuição diz sobre mexer em
instrumento de ensaio: o sham compara o REAL contra a distribuição dos 20 shams, e `p` só
exige que **as 21 corridas usem a mesma versão do instrumento**. Não há comparação com
número publicado antes. O que **não** é legítimo é rodar shams numa versão e o REAL noutra.

### Decisões do Toto em 2026-09-22

| | |
|---|---|
| job do sham | **matar e calibrar o REAL** — feito |
| qual paper vai a depósito primeiro | **decidir depois do sham**. A pergunta A-vs-B continua aberta e é dele |

⚠️ As 20 designações sham e o `sham-sem-exclusao.txt` vivem em `/tmp` da VPS (em `/dev/sda1`,
não tmpfs — mas um reboot com limpeza de `/tmp` as apaga). `gera-shams.py` refaz, com seed.

---

## 2026-09-21 (noite) — ANÁLISE FECHADA · Paper B aberto · 2 bloqueadores de depósito

### ▶️ PRÓXIMO PASSO

🔄 **Há um job A CORRER na VPS que ninguém está vigiando.** Lançado 2026-09-22 01:40Z,
`setsid` com `ppid=1`, logo sobrevive a fechar sessão/terminal/Mac. **Termina sozinho por
volta de 06:40Z (03:40 BRT) e o resultado não se lê sozinho.**

```sh
ssh -n root@<VPS-OpenClaw> 'cat /tmp/sham-out/RECIBO.txt'   # 21 linhas + "fim" = acabou
```

| o que é | replay com designação-**sham**, o 3.º controlo pré-comprometido (`SPEC §5`) |
|---|---|
| onde | `/tmp/sham-out/` na VPS OpenClaw · instrumentos em `measurement/roda-sham.sh` e `gera-shams.py` |
| o que responde | com 19 chunks NÃO designados e o mesmo `w`, o mecanismo move tanto quanto com os 19 reais? Se sim, o que medimos é churn de fundo, não a designação |
| como ler | `REAL.json` é o baseline; `SHAM-000..019.json` a distribuição nula. `p = #{sham ≥ real} / 21` |

⚠️ **Antes de interpretar, conferir o recibo linha a linha.** Ele grava `exit` e `dur` de
cada corrida **de propósito**: a 1.ª tentativa morreu com `exit 124` a 900 s sem terminar,
e 124 é o **nosso** teto de tempo, nunca um veredito. Uma corrida em 124 é **não medida**,
não «não moveu» — contá-la como zero inverteria o resultado na direcção confortável.

⚠️ **E `p ≥ 0,05` aqui não é «o mecanismo não funciona».** Com `K = 20` o menor p atingível
é `1/21 = 4,8%`; o teste tem uma casa decimal de resolução e nada mais. Ele falsifica
especificidade, não a estabelece.

**Depois do sham, o que falta do Paper B:** figuras, related work, depósito.

⛔ **PARAR AQUI E PERGUNTAR AO TOTO** — pedido explícito dele em 2026-09-21 23:08:
*"me pergunte amanhã"*. A decisão é **qual paper vai a depósito primeiro**, e ela é dele,
não minha. Eu tinha recomendado fechar o **B** (duas pendências mecânicas contra seis
reconciliações de resultado incerto no A); o contra-argumento é que a decisão de 28/08 diz
que o **A** é que vai primeiro e ele está completo desde 01/09.

⚠️ Não seguir a recomendação por inércia. Uma recomendação escrita por mim ontem lê-se
amanhã como se fosse uma decisão tomada — e é exactamente a forma de erro que este ficheiro
registou hoje três vezes.

---

### ✅ Fechado em 2026-09-22 01:48Z — o lastro

Era o único bloqueador com perda **permanente**. **Local 12/12 · off-machine 12/12**,
recalculados **no destino**, recibo datado em
`~/Backups/paper2-ensaio-2026-09-21/recibos/`.

🔑 O host de lastro **não** é a máquina que serve o ensaio, e identifica-se por
**capacidade, nunca por endereço**: sem `/root/.openclaw`, epoch congelado em 2026-08-23, e
já hospeda o lastro do Paper 1. Vai em `NOX_LASTRO_HOST` no ambiente e **nunca** em ficheiro
versionado — este repositório é público.

⚠️ A 1.ª corrida da perna remota reportou `remoto: 1 conferem, 0 divergem` sobre **12**
artefatos: o `ssh` dentro do `while read` comia o stdin do loop. Corrigido com `ssh -n`
**e** com um invariante de cobertura, porque o `-n` só fecha esta instância.

### O que ainda bloqueia depósito

Depois disso: figuras, related work, depósito. Paper A tem a lista própria no fim dele.

### O que fechou hoje

| | |
|---|---|
| análise ITT | **7/7** reportáveis do `SPEC-ANALISE §6` |
| working list do Paper B | **5 de 8** |
| revisão adversarial | 5 vozes, **4 válidas** (Codex inválido, registado) |
| commits | 12 |

**Resultado:** `H1c = −0,0199`, IC [−0,0560; +0,0086], **contém zero nas três pernas** —
travada, pré-comprometida e post-hoc. A re-randomização registada concorda (p = 0,1603).

### ⚠️ Quatro coisas para ler ANTES de mexer nisto

1. **`N = 234` era inviável por construção.** Os designados expiram `2026-09-20 22:51:23`
   (um `created_at` único + janela de 30 d) ⇒ 20 de 234 epochs. O ensaio **não parou
   cedo**. `DEVIATIONS` §3.0.1 do Paper B, `D-2026-09-21e` §4.
2. **As duas medidas de incerteza contradizem-se** e **não** foram adjudicadas: o IC exclui
   a eliminação total que a spec declara indetectável. Nenhum intervalo deste estudo é
   coverage calibrada — ler sinal e ordem de grandeza, nunca o intervalo.
3. **A sensibilidade a usar é a PRÉ-COMPROMETIDA** (remove todos os parciais em bloco,
   `SPEC §9.1`), não a «sem `09-14`», que foi escolhida depois de ver o dado.
4. **H1 rejeita sob os dois testes e continua fora da interpretação** — é a hipótese que
   exigia 955%. Está classificada como **rejeição inexplicada**, não como achado.

### Onde está cada coisa

| | |
|---|---|
| Paper B (interventivo) | `paper2-interventional/MANUSCRIPT-B.md` |
| Paper A (superfície) | `paper2-interventional/MANUSCRIPT.md` |
| resultados e desvios | `DEVIATIONS-FOR-PAPER.md` §10.29–§10.34 |
| a rodada adversarial | `REVISAO-ADVERSARIAL-2026-09-21.md` |
| instrumentos novos | `estimador_itt.py` · `rerandomizacao.py` · `controles_instrumento.py` · `cobertura_e_m10.py` |
| lastro | `scripts/manifesto-lastro-p2.py` · `scripts/backup-lastro-p2.sh` |

---

## 2026-09-21 — ENSAIO P2 ENCERRADO: dose desligada, guardas aposentados, incident do `fd` fechado

### ▶️ ESTADO / PRÓXIMO PASSO
✅ **ANÁLISE ITT FECHADA em 21/09.** Os sete reportáveis do `SPEC-ANALISE-2026-09-10 §6`
estão todos medidos — 1–4 e 6 em `DEVIATIONS` §10.32/§10.33, **5 e 7 em §10.34**.
Instrumento: `paper2-interventional/estimador_itt.py` (composição, não reimplementação).

| hipótese | tratamento | controlo | diferença | IC95 | leitura |
|---|---:|---:|---:|---|---|
| **H1c** (repeats/oportunidade) | 0,0696 | 0,0896 | −0,0199 | [−0,0560; +0,0086] | **não detectável**, como o §3 previa com MDE saturado |
| **H1a** (oportunidades/hora) | — | — | — | inverte ao remover `09-14` | reportada nas duas pernas |
| **H1** (repeats/hora) | — | — | — | exclui zero | ⚠️ **rebaixada de primária em 30/08** (exigia 955%) |
| **H1b** | — | — | — | — | **INAVALIÁVEL** — colisão de locks (§10.32) |

Cobertura por braço: tratamento 28,0% · controlo 26,9%, com as 19 assinaturas designadas
servidas de forma **uniforme** (~5,3% cada) — o que **contradiz** a projeção de 93,8%
concentrada de `DESIGN-REVISION-2026-08-30` e portanto **enfraquece** a leitura «as lições
são genéricas demais». M10 (braço×cobertura): `r=+0,113`, IC contém zero, e **troca de
sinal** para −0,187 sem o `09-20` parcial. O `n=1` em `w=7,5` é **sorteio** (101% do
défice), não truncamento (1,0%).

**O que falta é escrita, não medição:** levar §10.29–§10.34 ao manuscrito do Paper 2.

🔬 **Painel de adjudicação CORRIDO em 21/09** (não estava previsto neste handoff): 1.195
episódios (395 estrato A + 800 estrato B), 3 famílias do PREREG §682, cobertura 100%.
Vereditos **fora do repo**: `~/.paper2-verdicts/ensaio-20260921-PRIMARIO-3fam.jsonl`
(sha `ccff1a14…`) e `…-SENSIB-deepseek.jsonl` (sha `c7ae6714…`). O **estimador do efeito
não existe** — tem de ser COMPOSTO a partir de `carregar_verdicts` (`pilot_replay.py`),
`severidade_consolidada` (`reachable_share.py`), `sig()` (`extract_episodes.py`) e o
bootstrap de `icc_bootstrap.py`. Nunca reimplementado: duas cópias da mesma regra é o
defeito de classe que este repo já pagou.

**Nada pendente na operação.** O ensaio acabou, a VPS de produção não tem mais nenhum cron do P2, e o
morning report está `✅ all green`. O próximo passo é **análise**, não operação: rodar a
spec de `project_paper2_spec_analise_2026_09_10` sobre os **16 epochs inteiros + 3 parciais**
(`09-01`, `09-03`, `09-20`). ⚠️ Corrigido em 21/09 após revisão adversarial: eu publicara
"17+2", classificando `09-20` por volume de entrega quando a spec o classifica por
**relógio** (13,86 h/24). Ver `DEVIATIONS-FOR-PAPER.md` §10.31 e `D-2026-09-21b`.

⚠️ **Antes de analisar, ler o §10.29** — a janela realizada **não** é a projetada em 09/09.

### O que correu hoje

| evento | instante (UTC) |
|---|---|
| dose desligada (drop-in arquivado, unit reiniciado) | `09:43:05–06Z` |
| aposentadoria dos 6 guardas (à mão, one-shot abortara) | `13:33Z` |

`NOX_P2_OUTCOME=shadow` conferido no **env do processo**, não no `.env`. O `fd` 26
realinhou para `e20260921T060001Z.db` ⇒ **fecha o incident de 03/09**, 18 dias aberto.

### A janela REALIZADA (recontada, não projetada)

Sobre `p2-serving.ndjson`, agrupando por janela real `[09:00Z, 09:00Z)`:

| | projetado 09/09 | **realizado** |
|---|---:|---:|
| inteiros (672/672) | 18 | **17** |
| parciais | 2 | **2** — `09-01` (misto: 630 active w=4 + 42 shadow), `09-03` (441/672, w=0) |
| vazios | 0 | **1** — `09-02` |

Doses **por designação** (`ASSIGNMENT-SERVING.json`, seed do beacon round 31774052 —
não inferidas dos dados): `w=0` ×8 · `w=2` ×6 · `w=4` ×4 · `w=7,5` ×1 nos 19 servidos.
Confrontado com o observado: **0 divergências em 19 epochs**.
`09-20` registou 672/672 de **entrega**, mas a spec classifica-o **parcial por relógio**
(13,86 h/24): a expiração às 22:51Z corta dentro do epoch. Ser `w=0` **não** anula o
offset — a spec conta exposição, não dose.

### Três coisas que a próxima sessão precisa saber

1. **O `morning-report.p2-aposentado.sh` NÃO deve ser instalado, nunca.** Foi congelado em
   09/09, é anterior à perna do recibo do desfecho (10/09) e instalá-lo **apagaria** esse
   instrumento. Foi por isso que o one-shot abortou com `report-divergiu` — a pré-condição
   estava certa. A aposentadoria foi refeita a partir do report **vivo**. Ou se apaga o
   staged, ou se marca como não-instalável; hoje ele continua em disco, obsoleto.
2. **As 6 chamadas estão comentadas, não apagadas** (`#APOSENTADO-2026-09-21`), e há uma
   linha `⚪` no corpo do report dizendo o que saiu de vigilância. Reversão numa linha, com
   backups datados em `/root/.openclaw/paper2/aposentadoria/`.
3. **Não rodar cópia do `morning-report.sh` achando que uma variável a cala.** Ele faz
   `set -a; . /root/.openclaw/.env; set +a` na linha 12 e recupera o `DISCORD_WEBHOOK` de
   lá — `DISCORD_WEBHOOK= bash copia.sh` **publica**. Aconteceu hoje: uma sonda que só queria
   imprimir o `BODY` postou no Discord do Toto 17 h fora do slot. Cortar o `curl` no **texto**
   da cópia e conferir com
   `grep -c 'curl -sf -X POST "$DISCORD_WEBHOOK"'` → tem de dar **0**.

### Registos

`§10.29` em `paper2-interventional/DEVIATIONS-FOR-PAPER.md` (o substantivo) ·
`D-2026-09-21` em `docs/DECISIONS.md` · fecho do incident em `docs/INCIDENTS.md`.

---


## 2026-09-14 — o one-shot que realinharia o corpus foi APAGADO antes de disparar; três RED fixos há 6 dias

### ▶️ ESTADO / PRÓXIMO PASSO

**Decisão do Toto: não reiniciar o `nox-mem-api` até o fim do ensaio.** O corpus servido
fica congelado no inode de 03/09 até `2026-09-21 09:43Z`, quando o
`desliga-dose-p2.sh` (cron `43 9 21 9 *`) faz `systemctl restart` por conta própria —
o realinhamento vem de graça, depois do epoch de 09-20 fechar. Nenhuma ação pendente.

Motivo da escolha: reiniciar hoje partiria os 18 epochs em **dois regimes de corpus** no
meio do voo. Congelado, o ensaio inteiro é servido do mesmo corpus — a defasagem é
conhecida, datada e declarável, e é **um confound a menos**, não a mais.

### O achado: o cron de realinhamento foi apagado, não executado

O bloco de 08/09 (mais abaixo) diz que um one-shot reiniciaria o serviço. **Ele nunca
rodou.** Medido hoje:

| evidência | valor |
|---|---|
| `crontab.bak-20260909T100533Z` linha 61 | `0 9 10 9 * … restart-realinha-corpus.sh … ONESHOT` |
| `stat` do `/var/spool/cron/crontabs/root` | `2026-09-09 17:44:52Z` — **~15 h antes** do disparo |
| `diff` backup × atual | a linha 61 foi **substituída** por `p2-heartbeat` + `p2-desliga-dose` + `p2-coorte` |
| `journalctl -u cron` em 10/09 09:00Z | só `health-probe` e `canary-bundle`; a linha já não existia |
| uptime do `nox-mem-api` | `Thu Sep 3 17:23:29` (pid 546151), fd 26 → `e20260903T060001Z.db (deleted)` |
| `grep -rl restart-realinha /etc/cron* /var/spool/cron`, `atq`, `systemctl list-timers` | **nada** |

⚠️ A classe: **edição que reescreve o crontab inteiro apaga linha que ninguém revisou**.
O one-shot não falhou nem abortou numa pré-condição — ele deixou de existir, e a saída
disso é idêntica à de "ainda não chegou a hora". Quem lesse só o HANDOFF concluiria que
o realinhamento estava agendado; o `crontab -l` é que responde, e ninguém o interrogou
por 4 dias.

### Os três RED não são três problemas

Dois dos três leem `current.db`, que **não é o corpus servido**:

| gatilho | lê | veredito |
|---|---|---|
| `corpus-alinhado` | o `fd` do processo | RED **correto e literal** |
| `composicao-do-canal` | `--corpus current.db` | RED sobre corpus que ninguém serve (327 lá, **0** no servido) |
| `saturacao-da-dose` | `current.db` (já declarava `aproximacao_valida=nao`) | idem |

`coorte` e `heartbeat`, que leem o corpus **servido**, seguem GREEN.

### O que foi implantado hoje: rebaixamento RED→YELLOW, fail-closed

Não silencia nada — muda a LEITURA, mantendo a contagem na linha. Três RED fixos por
dias é o regime em que um RED **novo** entra no meio e não é lido.

- **`gatilho-composicao.mjs`**: chama o `gatilho-corpus-alinhado.sh` com `--link $CORPUS`
  — o mesmo arquivo que contou, não `current.db` por coincidência — e rebaixa só se a
  resposta for RED. O predicado **não é reimplementado**; quem responde é o guarda que
  já compara inode. Caminho novo parametrizado (`--alinhamento-script`) para a perna ser
  exercitável sem o serving de produção aberto.
- **`gatilho-saturacao.sh`**: rebaixa no ponto do veredito (linha do `emitir "$EST"`), e
  **só** para `canal-sem-capacidade`, `dose-servida-inerte` e `SATURADO` — os três motivos
  cujo valor-verdade depende do corpus lido. `erros-no-replay`, `assignment-*` e
  `log-diverge-*` continuam RED: rebaixá-los esconderia o alarme mais valioso do script.
- **Fail-closed nos dois**: `indeterminada` / `INDETERMINADO` (sem PID, script ausente,
  timeout, linha ilegível) **mantém RED**. "Não consegui medir o alinhamento" não pode
  ter a mesma saída que "medi e diverge".

Linha viva em `2026-09-14T14:25:26Z`:

```
YELLOW p2-composicao-do-canal agent_fresh_elegiveis=327 … alinhamento_do_serving=RED:corpus-DELETADO-e-vivo-so-pelo-fd
  rebaixado=RED->YELLOW semantica=contagem-sobre-corpus-que-o-serving-nao-le
```

### Suítes: 8 casos novos + 4, com mutação e sentinela negativa

| suíte | casos | mutações mortas |
|---|---|---|
| `teste-gatilho-composicao.sh` (**nova**) | 8 | 3/3 (`rebaixa` sem o alinhamento ⇒ 4 casos; sem a contagem ⇒ 1; `!== GREEN` ⇒ 3) |
| `teste-gatilho-active.sh` (T27–T30) | 26 → **30** | 3/3 (escopo largo ⇒ T29 **e T10**; `!= sim` ⇒ T30; sem `APROX` ⇒ T28+T30) |

**Sentinela negativa**: a suíte nova contra o gatilho **antigo** mata exatamente T27 (o
caso positivo) e passa T28–T30 — que asseveram *não* rebaixar, e o código antigo nunca
rebaixava. A sentinela prova que o caso positivo vê o patch; os outros três provam o
escopo.

⚠️ Dois achados de fora do alvo, durante as mutações:

1. **T10 morreu na mutação S1** e isso não era previsto: os casos que usam o helper
   `roda` (sem stub de `systemctl`) enxergam o **serving real de produção** na perna de
   aproximação, e por isso `APROX=nao` neles. Inofensivo (o gatilho só faz `sha256sum`
   do fd), mas a suíte **não é hermética** nesses casos — prever qual teste morre é
   hipótese; a mutação é que testa.
2. **`teste-gatilho-active.sh` terminava em `exit 0` fixo** — imprimia "3 CASO(S)
   FALHARAM" e saía com sucesso. Corrigido para `exit "$FALHAS"`. Recibo que não cabe no
   canal em que é lido não é recibo.

---

## 2026-09-10 (noite, 21h) — um COMPETIDOR bate o nox-mem; o Secret Scan era decorativo; guarda de contagem instalada

Três PRs merged depois do bloco abaixo: **#526** (CI), **#528** (§6.3.3 + guarda), **#529** (correção de uma frase do #528).

### 1. O EverOS foi medido e ganha de nós

`everos==1.3.1`, **n = 2.482**, 0 erros, mesmo corpus e mesmo conjunto de queries do rc4.

| | Overall | LoCoMo | LongMemEval | p50 |
|---|---:|---:|---:|---:|
| **EverOS 1.3.1** (10/09) | **0,6455** | **0,6585** | **0,5942** | 1.592 ms |
| nox-mem (rc4, 29/06) | 0,5013 | 0,4952 | 0,5255 | 653 ms |
| Mem0 (rc4, 29/06) | 0,4337 | 0,4407 | 0,4061 | — |

Artefato: `eval/q4-comparison/output-2026-09-10/_aggregate.json`. Está no **§6.3.3** novo, com o confound declarado no mesmo parágrafo do número: o EverOS **exige** cross-encoder (`_require_search_providers()` aborta sem), o rc4 corre sem.

⚠️ **A magnitude desse confound é DESCONHECIDA e o texto diz isso.** A única medição que temos é o §5.1.7 (−0,96 pp), com um **MiniLM de 22 M** contra um **Qwen3-Reranker de 4 B** — ~180×, outro benchmark, outro caminho de código. O #528 dizia que ela "aponta para ~1 ponto"; o #529 retirou, porque tratava a medição como estimativa. Fechar a pergunta exige acrescentar o estágio ao adapter e recorrer o corpus (§7.2) — **não é virar flag**, o estágio não existe no harness. Código novo + corrida paga ⇒ decisão do Toto.

### 2. `contagem_sistemas_check` — a 16ª guarda, e por que precisou existir

O manuscrito afirmava *"No retrieval quality number for EverOS appears in this revision"* **depois** de o EverOS ter rodado. A contagem "quantos competidores produziram número" vivia em **13** lugares, em dois escopos: quatro presos à corrida canônica de 2026-06-15 (onde 2/3 continua verdade) e nove globais.

Cinco pernas, sobre `paper/q4-corridas-census.json`:

| perna | exige |
|---|---|
| L1 | sistema declarado com artefato → artefato existe e traz aquele ndcg |
| L2 | **todo** artefato em disco com `system`+`ndcg` está declarado |
| L3 | cada sítio declara o número que o **escopo** dele exige |
| L4 | o template com a contagem derivada ocorre exatamente 1× |
| L5 | nenhuma frase de contagem fica fora do censo |

**Três defeitos meus, corrigidos no caminho** — é o que dá confiança nas pernas: (1) montei o censo de uma **lista à mão**, 8 sítios quando eram 13; (2) a varredura da L5 só olhava **para a frente** e perdeu uma frase cujo termo de desfecho estava atrás; (3) a L3 casava "algum número da âncora bate" e passava pelo `6.3.1` do próprio título — **por sorte**.

### 3. CI: o Secret Scan reportava SUCCESS por cima de `exit 1`

Medido no run do #525: `failed to scan Git repository` / `scanned ~0 bytes` / `Unexpected exit code [1]` → conclusão **SUCCESS**, porque o job tinha `continue-on-error: true`. A causa do erro era **não ser required**: merge às 21:51:31Z, run criado 21:51:37Z, branch já apagado, sem ref para resolver.

#526 tirou o flag (só do gitleaks; `npm-audit` e `trivy` seguem advisory) e a `main` **passou a ter branch protection**, que não tinha nenhuma: `Secret Scan (gitleaks)` required, `enforce_admins: false` (preserva commit direto na main), sem review exigida, sem force-push. Depois disso dois PRs varreram **17,02 MB** e **34,3 KB** reais.

### ▶️ PRÓXIMA AÇÃO

1. **Zep — medido 21:11: `2.150/2482`, zero falhas, taxa de erro 0,0033% sem tendência por janela; previsão ~21:43.** Quando o artefato aterrar no repo com `overall.ndcg@k` dentro, a **L2 acusa sozinha** e as nove contagens globais vão de 2 para 1. Para fechar: em `paper/q4-corridas-census.json`, `"nome": "Zep"` → `"produziu_numero": true` + `artefato` + `ndcg10_no_artefato`; a mensagem da guarda diz o que falta.

   ⚠️ **A L2 é portão, não vigia** — ela corre no CI de um PR, não por tempo. Isso é suficiente **porque o artefato só chega na `main` por PR**, logo o portão está sobre o único caminho que existe; e se nenhum PR abrir, não há contagem velha para proteger. Deliberadamente **não** há alarme por tempo: alarme cronicamente possível ensina a ignorar.

   ⚠️ **O buraco que isso deixa:** enquanto o artefato estiver só no host da corrida do Q4 e não no repositório, **nenhum CI sabe que ele existe** — a L2 varre `eval/q4-comparison/**`, não uma VPS. O comando de recuperação está em `eval/q4-comparison/RESULTADOS-Q4-2026-09-10.md` §7. O endereço do host **não está no git** (repo público): vem de `$NOX_VPS_HOST`.
2. **#497 está `DIRTY`** e precisa de "Update branch"; leva 27 commits de eval que não são sobre a janela do Paper 2.
3. **Densidade com folga de 0,65 obra** (2,084/mil, piso 2,06): prosa nova sem referência nova reprova o CI.
4. **Não ler o `paper/` da árvore compartilhada** `~/Claude/Projetos/memoria-nox` — está num branch **31 commits atrás** (11 guardas contra 16). Clonar `origin/main` em `/tmp` para qualquer leitura que vire conclusão.
5. ⚠️ **Sessão `git difftool -y -x vimdiff HEAD` (PID 56102) aberta desde 09/09 12:27** sobre `DEVIATIONS-FOR-PAPER.md`. O buffer **não tem edição** (swap parado em 16.384 B, mtime = criação), mas o arquivo em disco foi reescrito em 10/09 10:51 — **um `:w!` ali apaga 22 h de conteúdo mais novo**. `:qa!` ou `:e!`, nunca `:w!`.
6. **Rotacionar a chave OpenAI** colada no chat mais cedo, terminadas as corridas.

## 2026-09-10 (noite) — a densidade de referências fechou; o tamanho não, e é decisão separada

Cinco PRs no Paper 1 (#519-#522 e o #520), todos merged. **A dimensão de densidade
deixou de ser outlier**; a de tamanho piorou por construção e a decisão sobre ela é do
Toto.

| | antes de hoje | agora |
|---|---:|---:|
| obras citadas | 30 *(sem método declarado)* | **54** |
| palavras (cru, método declarado) | 24.126 | **25.967** |
| densidade | 1,24/mil *(medida errada)* | **2,08/mil** ✓ dentro de 2,06–2,95 |
| tamanho | 1,40× o maior aceito | **1,50×** |
| guardas / mutações | 8 / 15 (bateria **vermelha**) | **13 / 27** |

### O que estava errado na medição, e nos dois lados

O `30` não tinha método: ficava **entre** 24 obras e 43 footnotes. Dois defeitos em
direções opostas — o numerador contava **auto-referência** (14 das 53 footnotes são
ponteiros para o nosso código), e o tokenizador do §5 remove tags HTML, o que em
markdown faz `<[^>]+>` apagar o texto entre um `<` matemático e o `>` seguinte (−38%).
Controle: sem remoção de tags devolve 24.111 no commit que publicou 24.126.

Detalhe em `paper/publication/regua-do-nosso-lado-2026-09-10.md`; o censo é artefato
(`paper/bibitem-census.json`) e tem guarda.

### As 15 referências: mineradas, não escolhidas

Das **535** obras que o survey TMLR `2602.06052v4` cita, citávamos **17** — e entre as
ausentes estava o survey do nosso tema exato (ACM TOIS `2404.13501`), citado em seis
seções do próprio survey. Centralidade lida do `Cited by:` que o LaTeXML embute em cada
bibitem; presença com controle positivo (5 obras, 2 por id e 3 por título — um
classificador só por id reportaria 6 em vez de 17) e controle negativo.

**6 recusadas com o motivo escrito**, incluindo PagedAttention: «memória» ali é KV
cache. Critério: discussão real no corpo, não localizador disponível.

Autoria e título das 15 **resolvidos pela API do arXiv com controle positivo** antes de
qualquer escrita; footnotes e entradas `.bib` **geradas** desse resultado. É o
procedimento que existe porque o #519 achou **três autorias inventadas** — incluindo a
do LongMemEval, o benchmark que o paper usa 32 vezes.

### Três guardas novos, dois deles por defeito que eu deixara passar

| guarda | o que prende |
|---|---|
| `censo_bibitem_check` | footnote sem classificação em `bibitem-census.json` ⇒ o numerador não muda em silêncio |
| `bib_promessa_check` | entrada `.bib` que promete atualização futura (contradizia o `CITATION.cff`) |
| `autoria_inline_check` | as **11 citações em prosa** com autor ao lado, que nenhuma perna varria |

E dois defeitos de instrumento: o ratchet de `PR #NNN` estava **frouxo por 13**
(baseline 66 contra 53 reais), e a **bateria de mutação estava vermelha desde o #519**
porque instalei uma perna e não copiei o manifesto para o tempdir dos casos — ficou um
PR inteiro sem dizer nada, corretamente, e por isso o ratchet não aparecia.

Um `arxiv:` em **minúsculas** (o LoCoMo, benchmark central do §6) fazia o id escapar da
perna de autoria enquanto o `refs_check` já usava `re.I`. A autoria dele estava certa —
**por sorte**, porque nenhuma perna a olhou.

### Próxima ação, e a que NÃO é minha

**Aberto para o Toto:** a dimensão de **tamanho**. Chegar ao teto de 17.265 palavras
exigiria cortar **8.702** (34% do documento), o que não é uma edição. As alternativas
são declarar 1,50× como escolha, ou um corte grande e separado.

**Pendente de artefato** (sessão par conduz as corridas):
- §6.9 — quando o nDCG do Zep existir, *"three of five competitors could not produce a
  number"* passa a **dois** e a nota de escopo do #510 sai;
- `[^qwen3embed]` — quando a coluna do EverOS fechar, *"not run in this study"* fica
  falso (o Qwen3-Reranker roda **dentro** do EverOS);
- §6.3.1 — dois rascunhos prontos e fora do manuscrito (fan-out do Zep, assimetria do
  reranker do EverOS), mais a frase de método do **piso de contagem de queries**.


## 2026-09-09 (tarde) — os três consertos do instrumento estão no ar

Autorizado pelo Toto, coordenado com a sessão par (os dois braços do replay dela
fecharam com zero divergência antes do deploy; ela retoma agora que o instrumento
parou). Registro completo em `paper2-interventional/DEVIATIONS-FOR-PAPER.md` §10.17.

**Nada disto muda o ensaio.** Muda o que o recibo do vigilante diz. A decisão de
§10.14 continua: encerrar em 2026-09-20, sem alargar a janela.

| conserto | defeito | agora |
|---|---|---|
| (a) | os 13 campos do recibo não diziam sobre **qual corpus** o replay correu ⇒ duas corridas com `sha256_janela`, `estados` e janela idênticos deram GREEN 20/37 e RED 0/0, indistinguíveis | `corpus_path` + `corpus_sha256` (dos **bytes**, com `readlink -f`) no NDJSON e na linha de status |
| (b) | o cabeçalho prometia que a aproximação de corpus "fica em cada linha do NDJSON"; não ficava, e desde 03/09 17:30 ela era **falsa** | `serving_fd_sha256` + `aproximacao_valida` (`sim`/`nao`/`indeterminada`, por **bytes**) |
| (c) | `flock -n` no cron pulava a rodada em silêncio — 5 skips (02, 03, 04, 07, 08/09) sem nada no disco | lock dentro do `run-saturacao.sh`, YELLOW com motivo no stdout **e** no `$STATUS` |

**Verificação:** 21/21 na suíte (7 casos novos, todos exigindo a **linha de status** e
não só o exit code — é a linha que o morning report lê). 4 mutantes, confirmados
aplicados por `cmp`, todos mortos. Duas previsões minhas de "quem morde" estavam
erradas e nos dois casos o teste estava certo; uma delas revelou que **T19 sozinho
passaria pelo motivo errado** — é o par T18/T19 que fecha a porta. Detalhe em §10.17 e
em `[[predicting-which-test-dies-is-a-hypothesis-the-mutation-tests]]`.

**Primeira leitura de produção com os campos novos:** `fd=26` →
`e20260903T060001Z.db`, sha `23378a9e…` contra `current.db` `084bef6c…` ⇒
`aproximacao_valida=nao`. Divergentes há seis dias, sem que existisse campo capaz de
dizer isso.

**Pinos** (fronteira das duas eras do instrumento: **2026-09-09 ~12:20Z**; leituras
anteriores não têm proveniência de corpus, e isso é fato do instrumento, não do
ensaio):

| arquivo | antes | depois |
|---|---|---|
| `gatilho-saturacao.sh` | `561d81a328f34c59` | `b08fc330edaa8c57` |
| `run-saturacao.sh` | `b25a937137ff2c46` | `59c158a55f2f739c` |
| `teste-gatilho-active.sh` | — (14 casos) | `3dccf80a1b59938f` (21 casos) |

Substituídos guardados em `/var/backups/nox-mem/p2-scripts/`. Crontab: saiu o
`flock -n` externo, uma linha, contagem conferida antes de instalar.

**Revisão da sessão par, 40 min depois (§10.18):** pedi um mutante que os 7 casos não
matassem; ela achou **três**, e os três sobrevivem (rodei — ela declarou não ter
rodado). Um era **defeito**: corpus ilegível com serving vivo fazia o recibo **afirmar**
`aproximacao_valida=nao` sem ter lido um dos operandos — não o silêncio da regra 9, o
agravante dela. Consertados os três, mais um meu: ao trocar `grep -oE` por `sed -nE`
ancorei `$` depois de `.db` e **excluiria exatamente o fd `(deleted)`** que a perna
existe para ver. A escolha de fd deixou de ser `head -1` (que sobre `ls` lexicográfico
pega o 26 quando há 26 e 9) e passou a coletar **todos** — `serving_fd_sha256s` (lista)
+ `serving_fd_n`. **25/25**, 6 mutantes, cada um morrendo no caso desenhado. v2 no ar:
`gatilho` `f3dcfb1de659087d`, `teste` `7c184ca657c76df0`.

**O que a perna diz sobre o RED de hoje:** corrida real sobre o epoch `2026-09-08`
(`arm=treatment`) deu RED `canal-sem-capacidade` com `corpus=e20260909T060001Z.db`,
`corpus_sha256=084bef6c…`, `serving_fd_sha256=23378a9e…`, `aproximacao_valida=nao`.
O RED foi computado sobre um corpus que o serving **não** tem aberto — o artefato de
§10.13(A) passou de inferência reconstruída a campo gravado.

**Pendente:** o cron one-shot de alargamento foi **removido** (não rearmar — §10.14). E
a regra 6 do CLAUDE.md (`compiled == 183`, hoje 239) continua esperando decisão do Toto.

---

## 2026-09-09 — a data do realinhamento era premissa falsa: `agentFresh` não volta a zero

### ▶️ ESTADO / PRÓXIMO PASSO

| quando | o quê |
|---|---|
| **2026-09-10 09:00Z** (qui, 06:00 BRT) | cron one-shot `0 9 10 9 *` reinicia o `nox-mem-api` e realinha o corpus |
| depois de disparar | **remover esse cron** — marcado `ONESHOT 2026-09-10 remover depois` |

**A proibição de ontem sobre `session-distill` CAIU.** Ela existia porque a
pré-condição 3 exigia `agentFresh == 0`; a pré-condição mudou de natureza. Rodar o
distill não atrapalha mais nada.

Continua valendo: se o `nox-mem-api` reiniciar sozinho antes de amanhã 09:00Z, o
realinhamento cai num momento arbitrário. O guarda detecta e o corpus servido segue
salvo em `/var/lib/nox-mem/p2/corpus-SERVING-REAL-e20260903-recuperado.db`.

---

### O que caiu, e por quê

Os dois RED do morning report de hoje são os esperados — mas um número mudou:
`agent_fresh_elegiveis` foi de **219 → 285**. Isso matou a aritmética que fixou o
restart em 15/09.

**Medido hoje** (predicado copiado do fonte do gatilho, não reconstruído):

| fato | medição |
|---|---|
| elegíveis na janela | **285** = 219 (`source_date` 08/09) + **66 (09/09)** |
| entrada dos 66 | `created_at` 01:01:00 → 01:02:13, 3 arquivos `sessions/boris/*` |
| cron responsável | **nenhum** — a ingestão é por *hook* (`nox-mem-ingest.sh`), dirigida por **atividade de agente** |
| `session-distill` do nightly | **`Phase 4: Sunday`** ⇒ roda **13/09** |
| ingestão de sessão nos últimos 60 d | rajadas em jul/ago, **nada de 11/08 a 07/09** (28 d), retomada em 08/09 |

**(a) O script abortaria para sempre.** A pré-condição 3 exigia `agentFresh == 0`. Com o
*hook* injetando a cada sessão e o distill rodando domingo, a condição não se satisfaz
em 15/09 — nem depois. Script de ação cujo predicado exige estado que não retorna **não
falha: fica calado**. É a regra 9 do `CLAUDE.md` aplicada a um caminho de **ação**, onde
o silêncio é indistinguível de "ainda não é hora".

**(b) O regime da calibração era o regime QUEBRADO.** O buraco de 28 dias coincide com a
migração que moveu endereço e schema das sessões, consertada em 07/09. A medição de
`agentFresh` **vazio** de 26/08 — base da escala de dose de 27/08 — foi feita **dentro**
desse buraco. Não há volta ao regime da calibração sem quebrar a ingestão de novo.

⇒ Esperar não é conservador, é **indefinido**.

---

### Meu erro no caminho: reimplementei o predicado e deu 18 em vez de 285

Primeira medição usou `AND` entre os pisos, só `source_date`, e o **DB vivo**. O
predicado real é `(importance >= 0.7 **OR** pain >= 0.7)`, com
`COALESCE(source_date, created_at)`, restrito a `sessions/<agente>/%`, sobre o
**snapshot `current.db`**. Com o predicado literal do fonte: **285**, batendo com o
gatilho.

Quinta ocorrência da classe *reconstrução modela regra que o código nunca aplica*. O
sinal ignorado: eu tinha o fonte à mão e escrevi o `WHERE` de cabeça.

---

### Delimitação honesta do custo de esperar

O congelamento do corpus atinge **os dois braços igualmente** — mesmo corpus para
tratamento e controle. **Não** enviesa a comparação interna; degrada **validade
externa**. Já a composição do canal muda a **posição** dos designados no `interleave`,
o que afeta a **dose efetiva** — essa é interna. Logo a pressa não se justifica pelo
congelamento; o que se justifica é não esperar por um evento que não vem.

---

### Por que a fronteira de **10/09** e não a próxima qualquer

| epoch | dia | arm | |
|---|---|---|---|
| 2026-09-09 | qua | treatment `w=2.0` | **em curso** — não se corta epoch no meio |
| **2026-09-10** | **qui** | **control `w=0`** | ⬅️ escolhida |
| 2026-09-11 | sex | control `w=0` | 2º controle limpo no regime novo |
| 2026-09-12 | sáb | treatment `w=4.0` | 1º tratamento **inteiro** dentro do regime novo |

O regime novo estreia em **controle**, com dois controles antes do primeiro tratamento.
Estrear numa fronteira de tratamento faria o regime começar já sob dose.

---

### A mudança na pré-condição 3, e como foi testada

Deixa de exigir `agentFresh == 0`; passa a **medir e registrar** `agentFresh`/`globalFresh`
no `ndjson` e no STATUS, abortando **só se a medição falhar** — um realinhamento sem
registro da composição de partida é irrecuperável depois. As outras quatro seguem
abortivas.

**Teste com mutação validada** (mutante conferido: 2 mutações, `bash -n` ok, contagem de
linhas preservada — a validação existe porque em 08/09 um `sed` produziu arquivo **vazio**
e o `cmp -s` aceitou como mutação aplicada):

| corrida | resultado |
|---|---|
| original, 09:48Z | `ABORTADO-fora-da-fronteira-de-epoch hora=09:48Z` ✓ |
| mutante (hora aberta + designados inexistentes) | `ABORTADO-designados-incompletos n=0/19` ✓ |
| serviço reiniciado? | **não** — `MainPID` inalterado ✓ |

A segunda linha é a prova: com a hora aberta, o script **passou pela pré-condição 3 com
`agentFresh = 285`** — que antes abortaria ali — e parou na (4). A mutação faz abortar num
ponto **posterior** ao que está sob teste; é assim que se prova passagem sem executar a
ação.

---

### ✅ `faltam=1` — causa ESTABELECIDA (fechado hoje, com a outra sessão)

A outra sessão do repo (`memoria-nox-21`) trouxe a metade que faltava: a janela de 09-06
é **byte-idêntica** hoje (`sha256 = d7a39c96e7e766011461481d`, verificado por mim
independentemente, extraindo do `p2-serving.ndjson` com o predicado literal), com `n=672`
e `ids_controle` de tamanho 10 em todos ⇒ o estado foi descartado **dentro** do replay.

Isolando a perna: distribuição de `cands.length` em `idDoBrief()` = **`{0: 1, 1: 671}`**,
reproduzindo `estados=671 / n_janela=672 / faltam=1` exato. O descartado é
`ts=2026-09-06T23:07:02.425Z`, `agent=nox`, `churn=0`.

**O brief tem as dez linhas.** O `served_at` delas se espalha por **7 segundos** — 1 em
`23:07:02`, 9 em `23:07:09`. `idDoBrief()` casa por `served_at IN (t, t+1s, t+2s)`; as
nove ficam fora; o `GROUP_CONCAT` devolve um id; não casa. Span na janela: 670 com 0 s,
1 com 1 s, **1 com 7 s**.

⇒ **A perna descarta briefs LENTOS**, não aleatórios. Latência não é independente de
carga ⇒ descarte potencialmente **correlacionado** ao que se mede. Mesma classe do
`estados=640` (`672 − 32`), com critério novo.

**Duas hipóteses mortas, e uma delas era minha:**

| hipótese | veredito |
|---|---|
| "escrita incompleta no `brief_log`, 1 linha de 10" (comentário do gatilho) | **errada na causa, certa no alvo** — "1 linha" é o que se vê de dentro da janela de 3 s |
| ambiguidade, `cands.length > 1` (minha, plausível pela colisão de `served_at`) | **morta** — deu 0, não 2 |

E uma correção na minha própria afirmação de ontem: eu registrei que a explicação do
§10.4 estava "falsificada" e que `faltam=1` seguia sem causa. A medição por `brief_id`
(672 × 10, zero incompletos) está **certa** e refuta *incompletude* — mas não localiza o
defeito, e concluir dali que não há defeito ali inverte o sentido. As duas medições são
verdadeiras sobre **populações diferentes**: a janela do epoch contra uma de 3 s.

O conserto **não** é casar por `brief_id`: o `p2_outcome` não tem esse campo (0/672).
Registrado no **§10.12** com as duas frentes possíveis (alargar a janela medindo o custo
em ambiguidade; ou emitir `brief_id` na raiz), **nenhuma executada**.

⚠️ Enquanto isso, todo `faltam=N` deve ser lido como **"N briefs cuja escrita atravessou
a janela de casamento"**, não como perda de dado.

---

### 🟡 55 entity files têm chunks no banco e não existem no disco — e a regra 6 do `CLAUDE.md` envelheceu

Medido em 09/09 ao cruzar um número do Paper 1 (§5.1.3 afirma *"769 entity files × 3
sections ≈ 2.307 boost-bearing chunks"*):

| grandeza | valor |
|---|---:|
| arquivos `.md` em `memory/entities/` **no disco** | **184** |
| `source_file` distintos com `compiled` **no banco** | **239** |
| `source_file` distintos com `timeline` no banco | **184** |
| dos 239, existem no disco | **184** |
| dos 239, **não** existem | **55** |

A assimetria é **unidirecional** — `compiled` sem `timeline` = **55**, `timeline` sem
`compiled` = **0** — e os 55 são todos `memory/entities/lessons/<hash>.md`. São chunks
`compiled`+`frontmatter` de arquivos **removidos**, que ficaram no banco. É o inverso do
§10.9: lá a reingestão **mata** ids servidos; aqui a remoção **deixa** ids.

**Causa não medida.** Pode ser remoção manual, poda de `lessons`, ou resíduo do bulk
import do workspace do Mac de junho. O que está estabelecido é a assimetria, medida nos
dois sentidos.

⚠️ **Efeito colateral que precisa de decisão do Toto, não minha:** a **regra 6** do
`CLAUDE.md` deste repo manda validar operação destrutiva com
`/api/health.sectionDistribution.compiled == 183`. **Hoje é 239.** Constante memorizada
dentro de um guarda envelheceu: quem validar por ela hoje vê `239 ≠ 183` e conclui que a
operação falhou — falso positivo garantido. E se algum dia for reescrita como `>= 183`,
passa a valer sempre.

O conserto certo não é atualizar 183 → 239 (envelhece igual). É trocar por **invariantes
relacionais**, que não têm prazo:

- `compiled == frontmatter` — vale hoje (239 = 239);
- `{arquivos com timeline} ⊆ {arquivos com compiled}` — vale hoje (inverso = 0);
- `{source_file com section} == {arquivos .md no disco}` — **falha hoje** (239 ≠ 184), e é
  exatamente o defeito acima; serviria como perna de alarme, não de validação pós-op.

**Não editei o `CLAUDE.md`** — ele é instrução do Toto sobre como trabalhar, e trocar um
critério de validação de operação destrutiva é decisão dele. Fica sinalizado aqui.

---

### Divisão de trabalho com a sessão `memoria-nox-21`

| dela | minha |
|---|---|
| guarda de heartbeat (`gatilho-heartbeat.*`, `teste-gatilho-heartbeat.sh`, `implantacao/run-heartbeat.sh`) + cron | `docs/HANDOFF.md`, `docs/INCIDENTS.md`, `DEVIATIONS-FOR-PAPER.md`, cron de realinhamento, regra do epoch 09-02, `gatilho-saturacao.sh`, `replay-oportunidade.mjs` |
| levantamento do arXiv + lista alegação-por-alegação do Paper 1 com procedência de cada número | — |

Ela vai mandar a lista do Paper 1 com a procedência de cada número (banco vivo /
snapshot de epoch / `/api/health`). Os dois que já sei que divergem: `67724` (vivo) contra
`67187` (servido).

---

### Falso alarme que NÃO é defeito

`integrity` no report mostra `2026-09-06`, 3 dias atrás. O cron é `53 5 * * 0` —
**semanal, domingo**. 06/09 foi domingo. Está correto.

---

### Registro

**§10.11** do `DEVIATIONS-FOR-PAPER.md`, com a nota de que nenhum desfecho foi computado,
consultado ou estimado antes da decisão — o que foi medido é **proveniência do fluxo de
ingestão e distribuição temporal do pool**. O §10.10 ganhou banner apontando para ela; o
parágrafo aritmético superado ficou no lugar, com a nota de superação.

**A regra de tratamento não muda.** O §10.7 já pré-especificou *primary* + co-estimador
ITT com todos os epochs, **mais** o par com os epochs do regime intercalado excluídos. O
que o §10.11 acrescenta é que a fronteira do regime novo passa a ser
**`2026-09-10 09:00Z`**.

---


> ⚠️ **A DATA desta seção foi corrigida em 2026-09-09: é `2026-09-10 09:00Z`, não 15/09.**
> A aritmética da expiração está certa; a premissa de que nada mais entra no pool é falsa.
> A proibição sobre `session-distill` **caiu**. Ver a seção de 09/09, acima.

## 2026-09-08 (tarde) — o corpus servido estava congelado há 5 dias, e o guarda que veria isso não existia

### ▶️ ESTADO / PRÓXIMO PASSO

Tudo commitado e mergeado (PR #478, squash `9b2a80e`). CI verde nos 11 checks.

> 🔴 **CORRIGIDO EM 2026-09-14: este one-shot NUNCA RODOU.** A data foi corrigida para
> `0 9 10 9 *` em 09/09 e a linha foi **apagada do crontab** em `2026-09-09 17:44:52Z`,
> ~15 h antes de disparar, pela edição que acrescentou `p2-heartbeat`, `p2-desliga-dose`
> e `p2-coorte`. O `nox-mem-api` segue de pé desde `03/09 17:23` com o fd pinado. O
> realinhamento passou a ser o `restart` que o `desliga-dose-p2.sh` faz em
> `2026-09-21 09:43Z`. Ver a seção de 14/09, no topo. A tabela abaixo fica como estava —
> item retirado esconde o erro em vez de o mostrar.

**Nada a fazer hoje.** O próximo evento é automático:

| quando | o quê |
|---|---|
| **2026-09-15 09:00Z** (ter, 06:00 BRT) | cron one-shot `0 9 15 9 *` reinicia o `nox-mem-api` e realinha o corpus |
| depois de disparar | **remover esse cron** — está marcado `ONESHOT ... remover depois` |

⚠️ **Duas proibições até 15/09**, ambas medidas nesta sessão:

1. **Não rodar `session-distill` à mão.** Ele repõe `agentFresh` e o script de restart
   aborta na pré-condição 3 — por desenho, mas o restart não acontece e a fronteira se perde.
2. Se o `nox-mem-api` **reiniciar sozinho** antes disso, o realinhamento cai num momento
   arbitrário. O `gatilho-corpus-alinhado.sh` detecta; o corpus servido já está salvo em
   `/var/lib/nox-mem/p2/corpus-SERVING-REAL-e20260903-recuperado.db` (1 254 526 976 B,
   `quick_check ok`).

---

### Os dois RED do morning report não eram o que diziam

**`p2 composicao-do-canal` RED, `agent_fresh_elegiveis=219`.** A escala de dose de 27/08 foi
calibrada supondo `agentFresh` vazio. O RED estava certo sobre o número e a transição foi
datada em `2026-09-08T06:09:04Z`, rastreada ao **`session-distill` rodado à mão** (não existe
cron dele). Mas a inferência óbvia — "o canal mudou, a calibração caiu" — **está errada**, e
a razão é o segundo achado.

**`p2 saturacao-da-dose` RED, `faltam=1`.** Era status de **21 h antes**, de uma versão do
script já superada. A causa que o §10.4 dava para `faltam=1` foi **falsificada** aqui:
agrupei `brief_log` por `served_at` e vi 12 grupos "anômalos"; `served_at` tem resolução de
segundo e **colide entre briefs**. A chave certa é `brief_id` — reagrupado, **672 briefs com
exatamente 10 linhas cada, zero anomalias**. `faltam=1` segue **sem causa estabelecida**.

---

### O achado: o serving lê um inode que já não existe

O processo tem aberto o `fd` 26 apontando para
`/var/lib/nox-mem/epochs/e20260903T060001Z.db` **`(deleted)`**. O symlink `current.db` foi
repontado e o arquivo antigo foi podado; o processo resolveu o symlink **uma vez**, no
`open()`, e seguiu lendo aquele inode. `inode_fd=553124` contra `inode_link=524930`.

Consequência medida: o corpus que o serving via estava parado em
`MAX(created_at) = 2026-08-24` havia **5 dias**.

⚠️ Isto **corrige** o §10.7 e o §10.5 do `DEVIATIONS-FOR-PAPER.md`, e a correção entrou como
**§10.10** — com banner nas seções antigas, não apagando-as. *Um item retirado esconde o erro
em vez de o mostrar.*

O corpus foi recuperado pelo `fd` **antes** de qualquer restart poder destruí-lo:
`cat /proc/<PID>/fd/26 > copia.db`, `quick_check = ok`.

---

### A delimitação que impede super-atribuição

Os snapshots de 03/09 a 07/09 são **equivalentes em conteúdo** (67 187 chunks,
`MAX(created_at) = 2026-08-24`, `agentFresh = 0`). A divergência começa **exatamente** no
snapshot de 08/09 (67 606 / 2026-09-08 / 253).

⇒ Os vereditos de dose **até o epoch 09-06 não estão invalidados**. O que esta falha
invalida é o RED de composição de hoje e a medição que ele abortou. Sem essa delimitação, a
conclusão fácil seria descartar 5 epochs que estão íntegros.

---

### Defeito no gatilho de saturação: o NDJSON perdia exatamente o alarme

`emitir()` escrevia stdout **e** `--status`, e **nunca** `--ndjson`. O arquivo de status é
sobrescrito a cada corrida ⇒ toda saída por atalho (que é onde vivem os RED de exceção) era
**perda permanente**. Classe já conhecida: *caminho de saída por atalho pode não persistir o
que o normal persiste*.

Corrigido com `gravar_ndjson_atalho()` chamada de `emitir()` e de `morte_por_sinal()` antes
do `rm -rf`, com sentinela **por arquivo** e não por contagem de linhas — o
`gatilho-composicao.mjs` escreve no mesmo ndjson de hora em hora, e uma corrida de saturação
leva ~15 min.

Suíte `teste-gatilho-active.sh`: **12 → 15 casos**. Mutação confirmada — pré-patch mata T12
(`n=0`), T13 (`via=None`) e T14 (`n=0`); remover só a sentinela mata **apenas** T13, com
`n=2 vias=['veredito-de-dose','atalho']`.

---

### Dois guardas novos, ambos com suíte e mutação

| guarda | cron | o que vigia | estado |
|---|---|---|---|
| `gatilho-designados.mjs` | `24 * * * *` | os **19 chunks designados** — o único ativo insubstituível do ensaio | **GREEN** 19/19, baseline `e43fbc9076fd` |
| `gatilho-corpus-alinhado.sh` | `39 * * * *` | o **inode que o processo tem aberto** contra o `current.db` | **RED** (correto — é o `fd` pinado) |

O de designados tem duas pernas: ausência ⇒ RED com a lista de ids; drift (`sha256` do
`chunk_text`, ou `source_file` mudado) com id vivo ⇒ YELLOW. Lê o **DB vivo**, que é onde a
morte acontece. **Baseline é imutável**: cria se não existe, nunca sobrescreve, e recusa
criar sobre estado já quebrado.

⚠️ A mutação "baseline sobrescrevível" passava por motivo errado — em T3b/T7b há ausência e
o bloco de criação recusa de todo jeito. Só depois de acrescentar **T10** (drift persiste na
2ª corrida com baseline intacto) a mutação mata 5 casos. Suíte: 12 casos, 4 mutações.

O RED do `corpus-alinhado` **vai persistir até 15/09** *(corrigido em 14/09: até **21/09**, o restart do `desliga-dose`)* — ele está relatando fielmente que o
processo lê um inode que já não é o `current.db`. Só some com o restart.

---

### Por que 15/09 09:00Z e não hoje

Com as janelas que o código usa **de fato** — e a primeira medição errou isto, porque o
sub-pool global não usa 7 dias, usa `freshGlobalMaxAgeDays = 30`:

| | corpus **servido** (03/09) | corpus **atual** (08/09) |
|---|---:|---:|
| `agentFresh` (7 d) | **0** | 253 |
| `globalFresh` (**30 d**) | 108 | 115 |
| designados no pool | 19/19 | 19/19 |

Os 253 chunks de sessão têm todos `source_date = '2026-09-08'` e saem da janela de 7 dias em
**2026-09-15 00:00:00Z** — nove horas antes da virada do epoch. Nessa hora o restart é **puro
update de corpus**: a forma do canal vai de `interleaveFresh([], 108)` para
`interleaveFresh([], 115)`, idêntica em estrutura, a calibração de 27/08 segue valendo e
nenhum epoch entra em regime diferente.

Reiniciar hoje levaria a `interleaveFresh(253, 115)`, empurrando cada candidato global
designado da posição `i` para `2i+1`.

⚠️ A derivação da expiração também errou uma vez: usei `date(...,'+7 days')` → 15/09 e
**incluí** o epoch de 15/09. O predicado é `julianday('now') − julianday(source_date) <= 7`
**com hora**, e `source_date` é meia-noite ⇒ expiração às 00:00:00Z. Corrigido: **7 epochs**
no regime intercalado (3 de tratamento inteiros, 1 parcial, 3 de controle), e **nenhum**
epoch `w=7.5` cai dentro.

`restart-realinha-corpus.sh` tem **5 pré-condições que abortam**: (1) fronteira de epoch
09:00–09:05Z; (2) guarda de alinhamento em RED; (3) `agentFresh == 0` no corpus-alvo — é isto
que fixa a data; (4) 19/19 designados presentes; (5) recuperar o corpus antigo do `fd` e
verificar `quick_check = ok`. Dry-run abortou na (1); com mutação válida da checagem de hora,
abortou na (3) com `n=253`.

---

### Correções no morning report (VPS-only, backups `.pre-designados-2026-09-08` e `.pre-corpus-alinhado`)

Dois gatilhos novos acrescentados com teto de idade 3. E a **regra de teto estava invertida**:
dizia *"se der < 1, o guarda está CEGO"* quando é `CEGO ⟺ rodadas_toleradas >= 1` — o texto
original **contradizia os próprios dois exemplos** que trazia.

---

### O que fica ABERTO

1. ~~**`faltam=1` sem causa.**~~ **FECHADO em 09/09** — ver a seção de hoje.
2. **O veredito `SATURADO` em `w = 7.5` não foi reproduzido** em janela auditável
   (`mexeu=38`, `churn_total=44`, idênticos a `w=100000`).
3. **Remedição de `w_min`** é sem efeito até o serving ver o corpus novo. Scripts prontos
   (`medicao-canal-epoch-0908.sh`, `cobertura-janela.py`, `tira-agentfresh.mjs`) e conferem
   cobertura antes de gastar ~30 min.
4. **Fix estrutural declarado e não feito:** o gatilho de saturação passa
   `--corpus current.db`, que **não é** o que o serving lê. Enquanto o `fd` estiver pinado
   isso é a diferença entre medir o mundo e medir o link.

---

## 2026-09-08 — Stanford ENVIADO; errata nº 2 publicada; um epoch do ensaio foi PERDIDO

### ▶️ ESTADO / PRÓXIMO PASSO

**Ordem que o Toto fixou:** Stanford ✅ → **#3 errata** ✅ → **#2 apelação do arXiv** ⬅️ é
aqui que amanhã começa.

**Nada foi commitado** — tudo está no disco, num único repo (`paper2-interventional/` é
diretório, não submódulo). `claims_check.py` está **verde**
(`ok — 13 band-dependent claims recomputed and matched; sweep clean`).

Para ver o que falta commitar, **rodar** — não ler lista:

```sh
git branch --show-current   # tem de ser main
git status --short
```

⚠️ A primeira versão desta seção trazia a lista escrita à mão, e ela ficou falsa **na
mesma sessão**: faltavam o próprio `docs/HANDOFF.md` e o
`deposit/paperA/.gitignore` (criados depois), e ela listava
`.description-published.html`, que é **gitignored** e nunca vai a commit. Lista de estado
vivo escrita como instante envelhece — inclusive em 40 minutos. O comando não envelhece.

Estado em 2026-09-08 23:05 BRT, **para conferência, não para confiar**: 5 modificados
(`docs/HANDOFF.md`, `docs/STANFORD-A1-A3-MESSAGE.md`,
`paper2-interventional/claims_check.py`, `deposit/paperA/.gitignore`,
`deposit/paperA/POST-PUBLISH.md`) e 3 novos (`docs/stanford-email-a1-a3.txt`,
`paper2-interventional/INCIDENT-2026-09-02-epoch-perdido.md`,
`deposit/paperA/errata-ensaio-iniciado-2026-09-08.html`).

Os readbacks da API do Zenodo (`.live-*.json`, `.put2-resp.json`, `.readback2.json`…)
**não** entram: o `.gitignore` da pasta passou de nomes exatos para **glob** hoje,
justamente porque `.put-resp.json` não casava com `.put2-resp.json` e 7 JSONs
apareceram como untracked num repo público. Foram conferidos (sem token, sem campo
sensível, sem PII/IP).

---

### 🔴 O que NÃO pode esperar: um epoch randomizado do ensaio não tem dado

`INCIDENT-2026-09-02-epoch-perdido.md`. Medido, não inferido:

| epoch | briefs | w |
|---|---:|---|
| 2026-09-01 | 672 | 2 **e** 4 (virada shadow→active às 10:25:39Z) |
| **2026-09-02** | **0** | **nunca abriu** |
| 2026-09-03 | 441 | 0 — parcial, começa 17:23:39Z |
| 2026-09-04 / 05 / 06 / 07 | 672 / 672 / 672 / 462 | 2 / 2 / 7,5 / 0 |

Lacuna de **32,5 h**: `2026-09-02T08:52:06Z` → `2026-09-03T17:23:39Z`. Dia completo = 672.

Três negativos que descartam o fácil: **(1)** não foi queda — `provider_telemetry` tem
tráfego contínuo e plano, 2 chamadas/hora, sem um buraco na janela inteira; **(2)** não foi
desenho — dias de controle logam (09-03 e 09-07 são `w=0` e estão lá); **(3)** não foi
degradado — `degradados=0` nos 17 epochs. O systemd registra **um** stop/start, e é no
**fim** (`17:23:30Z`); o log volta 9 s depois ⇒ o serviço atendia tráfego sem produzir brief
registrado, e **saiu do estado por restart**. Causa **não** estabelecida.

**Ação, e ela é de registro antes de ser de código:** a regra de tratamento (epoch parcial
entra, entra com peso, ou sai) tem de ir para `DEVIATIONS-FOR-PAPER.md` **antes** de
qualquer análise. ⚠️ Não decidir isso vendo os números — é exatamente o que o pré-registro
existe para impedir. Deixei **sem decidir** de propósito.

**Segundo buraco, de instrumento:** não existe alarme para *"o log de serving parou"*. A
lacuna durou 32,5 h e só apareceu 6 dias depois, porque fui medir outra coisa. O guarda
precisa de perna própria — *nenhuma linha nova em N horas, medido contra o relógio* — e não
"o último epoch tem a dose certa", que fica calado quando não há epoch nenhum. Terceira vez
da classe **guarda cujo predicado exige o dado que falta**.

---

### #2 — apelação do arXiv: o que está medido, hoje

`paper/paper-tecnico-nox-mem.md` — **1.600 linhas, 27.157 palavras**. Não existe PDF em
`paper/`; o rebuild é passo próprio.

**✅ RESOLVIDO 2026-09-10 — e o veredito é "inverificável", não "typo".** O aviso que
estava aqui ("não reescrever para o que convém") acertou: a conclusão conveniente não se
sustenta.

| onde | o que diz | o que isso É |
|---|---|---|
| tabela §6.2 | `mem0ai==0.1.114` | o **pin declarado** |
| `output/rc4/mem0.json` → `meta.version` | `mem0ai==0.1.114` | **o mesmo pin**, ecoado pelo adapter |
| prosa §6.3.2 (antes) | *"0.1.x → 2.0.10"* | o pin **pós-corrida**, lido como se fosse a corrida |

Tabela e artefato **não se corroboram — são uma fonte só.** O `meta.version` recebe o
`VERSION_PIN` do adapter (intenção); quem lê o `mem0.__version__` real é o `validate()`, e
a saída dele **nunca foi persistida**.

O que ficou medido:

- `VERSION_PIN` virou `2.0.10` em **b34ecca, 2026-06-29T18:44:38Z** — **3h47 depois** do
  `finished_at` da corrida (14:57:04Z). O dual-compat (`filters=`, `try/except`) veio em
  **7da11c6, 16:47:58Z**, 1h51 depois. No commit vigente ao fim da corrida (`a6e7e4d`) o
  adapter só falava 0.1.x e o pin dizia `0.1.114`. Ou seja: o `2.0.10` da prosa descreve o
  repositório **depois** da corrida.
- Isso **não decide**, porque em v2.0.10 `search`/`get_all` são keyword-only **com
  `**kwargs`**: `search(query=…, user_id=…, limit=k)` seria **engolido em silêncio**, não
  rejeitado. Logo `n_errors: 0` sobre n=2.482 é compatível com as duas versões.
- E o discriminador óbvio — comprimento da lista devolvida — morre no `items[:k]` do
  próprio adapter: as 2.482 queries dão exatamente 10 **por construção**, não por resposta
  do mem0.

⚠️ **O risco é maior do que "drift".** Se 2.0.x estava instalado, `user_id` e `limit` foram
descartados ⇒ busca com `filters=None` (sem filtro) e `top_k=20`. Isso tornaria a coluna do
mem0 no rc4 **inválida**, não apenas deslocada. Não afirmamos que aconteceu; registramos que
os artefatos não excluem.

§6.3.2, README, COMPARISON e REQUIREMENTS reescritos nesse sentido — o confundidor (a) saiu
**mais forte**, não mais fraco. Requisito para qualquer corrida futura: persistir o
`mem0.__version__` de runtime em `meta`, **ao lado** do pin, não em vez dele.

**Sweep de forma — contagens de hoje** (as de memória tinham envelhecido: `Dnn` era 79,
agora 80; rótulos de fase era 207, agora 196):

- `PR #N`: **67** ocorrências
- `Dnn`: **80**
- rótulos de fase (`A1`,`F10`,`G10d`,`W2`,`Q4`,`T4`…): **196** ocorrências, **29 distintos**,
  e o parágrafo de nomenclatura que os define **não existe** — o primeiro uso é sem definição

**Por que isso é a apelação e não gosto pessoal:** a política de moderação exige conformidade
*"in form"*, e diz que quem já teve trabalho recusado *"should anticipate closer scrutiny"*.
67 + 80 + 196 referências a artefatos internos de um repo privado-de-contexto é a leitura mais
plausível do que "não conforma em forma".

**Restante do #2, na ordem:** parágrafo de nomenclatura → decidir a densidade de `PR #N`/`Dnn`
→ corrigir o Mem0 (acima) → rebuild do PDF → carta de apelação respondendo os **seis** campos
exigidos (identificadores, correspondência anterior, justificativa, descrição detalhada do
conteúdo de pesquisa, argumento de adequação de categoria, PDF) → submeter pelo portal.

⚠️ **A apelação é ativo de USO ÚNICO.** Negada = permanente. Não submeter até os seis campos
estarem respondidos e o paper conformar em forma.

---

### ✅ Stanford — enviado, e criou um compromisso

Enviado pelo Toto em **2026-09-08 ~23:00 BRT** para `yomri@stanford.edu`, assunto
`arXiv:2606.06448 — phase-attributed memory telemetry from 32 days in production`.
Texto em `docs/stanford-email-a1-a3.txt`; auditoria completa (números, alegações sobre o
paper deles conferidas verbatim, e as 6 falsidades corrigidas antes do envio) em
`docs/STANFORD-A1-A3-MESSAGE.md`.

**Se houver resposta pedindo os dados:** o e-mail oferece *"the telemetry as a dataset with
its schema"*. É export real de `provider_telemetry` — 13 colunas, janela fechada
`2026-08-07T00:00Z → 2026-09-08T00:00Z`, **3.544** linhas. Verificado: **nenhuma coluna com
texto de query**, só hash ⇒ nada a sanitizar. Montar **com gate** — o `dose2.mjs` e o epoch
perdido são as duas lições de exportar sem verificação.

---

### Lições do dia que valem fora daqui

1. **`.env` é intenção; env do processo é estado.** Concluí que o ensaio podia não estar
   rodando porque o `.env` só tem `NOX_P2_WRITE_PATH=on`. As variáveis vivem em **drop-ins
   do systemd** (`zz-p2-active.conf` → `NOX_P2_OUTCOME=active`), e o env real do
   `MainPID` mostra tudo. Confirmar por estado observável.
2. **"Parou" foi mudança de endereço, de novo (4ª vez).** Procurei o log de serving em
   `workspace/logs/`; ele vive em `/root/.openclaw/logs/p2-serving.ndjson`.
3. **A serialização que se lê limita o que se pode verificar (3ª vez).** O readback RDM do
   Zenodo devolve `doi: None` — o DOI está em `pids.doi.identifier`. E meu regex não achou a
   errata anterior que **estava** lá; a marcação era outra.
4. **Um guarda pode acusar a própria correção.** Ao acrescentar a errata, o `claims_check`
   foi de 2 para 4 falhas: a errata **cita** a frase falsa para corrigi-la, e substring não
   distingue afirmar de citar. Predicado agora é de **documento**, e a isenção ancora no
   **fato medido** (`2026-09-01T10:25:39Z`, `rodada 31774052`) — não em `"Errata"`, que daria
   passe livre a qualquer texto que contivesse a palavra. Mutação confirmada nos dois
   sentidos.
5. **`|| echo "ok"` depois de um comando que falhou por path imprime verde sobre a falta do
   dado.** Aconteceu no meu próprio verificador do e-mail, minutos depois de eu citar a
   regra que proíbe isso.

### 📌 Deixado para 2026-09-08 (infra, não paper)

Trabalho de infra fechado na noite de 07-09 — **vive em `nox-workspace` e no pacote
`nox-mem`, não neste repo**; está aqui porque este é o arquivo que se lê ao retomar.

| # | pendência | por quê |
|---|---|---|
| 1 | **Versionar o wrapper `/usr/local/bin/nox-mem`** | É a peça que faz o `nox-mem` existir no PATH da VPS (o pacote não é instalado global lá) e sem ela o EOD volta a concluir "CLI indisponível". Hoje vive **fora de qualquer git** — uma nova migração o apaga e o defeito de 07-09 volta inteiro. Versionar em `nox-workspace:tools/nox-mem/bin/` e instalar por symlink. |
| 2 | **Confirmar o EOD das 22h** | O prompt do cron `end-of-day` (`ee15b430`) ganhou os nomes reais dos serviços, a regra de que `which` não testa disponibilidade, e a do contador de dias. Só se prova quando o cron rodar: o relatório das 23h deve vir **sem** "CLI indisponível" e **sem** contador de dias zumbi. |
| 3 | **Limpar `/var/tmp` da VPS, se o item 2 fechar verde** | `eod-payload.bak-20260908T022642.json` (prompt antigo do EOD) e `session-distill.ts.bak-20260908T021659` (redundante — o git tem). Só apagar **depois** de confirmar o item 2; até lá o `.bak` do prompt é a rota de volta. |

O que foi consertado, com o "por quê" nos commits: `nox-workspace` `52a6335d` e `0c2a0aa8`
(o `session-distill` lia o endereço que a migração esvaziou e o schema que o Claude CLI
não usa; 382 memórias ingeridas onde antes eram 0), e `nox-mem#27` → publicado como
**`nox-mem@3.3.0`** (mesmo fix generalizado + `better-sqlite3` `^11` → `^12.11.1`, porque
o `11.10.0` não compila em Node 26 e o `13.x` exigiria Node ≥ 22, quebrando o
`engines: node>=20` do pacote).

⚠️ Aberto e **não** desta linha de trabalho: PR `#452` (`fix(probe+embed)`), anterior.

## 2026-09-01 — Epoch 1 no ar; Paper A publicado; o canary mentia

### ▶️ ESTADO / PRÓXIMO PASSO

**O ensaio do Paper 2 começou.** `NOX_P2_OUTCOME=active` desde
**2026-09-01T10:25:39Z**; primeiro brief tratado 10:37:01Z. Epoch 1 = 2026-09-01 →
`treatment, w = 4.0`, sob a rodada drand quicknet **31774052**. Registro e evidência
em `paper2-interventional/TRIAL-START-2026-09-01.md`, guardado por
`claims_check.py::inicio_check` (20º guarda).

| verificação | resultado |
|---|---|
| `servido` no log | `tratado`, 35 de 35 briefs em `active` |
| `boosts` por brief | **19, sem exceção** — um por grupo de assinatura do `p2_verdict` |
| churn sob tratamento | 2 de 35 (o shadow media 3,74% com `w=2`) |
| calendário | 234 epochs, 2026-09-01 → **2027-04-22** |

⚠️ `churn` com n=35 não é resultado. E confirmar ativação é pelo campo `servido`,
**nunca** por `systemctl is-active`, que já mentiu duas vezes aqui.

**Próximo passo aberto:** o Paper A está publicado **em português**
(`languages: [por]`), e o Toto decidiu em 01/09 que documentos de paper e depósito
passam a ser **em inglês** — "mais fácil pra Zenodo, arXiv e outros fins". Traduzir
o `MANUSCRIPT.md` (1.914 linhas) é o que destrava o arXiv. Não iniciado.

### Paper A — PUBLICADO, e o readback local mente

**DOI `10.5281/zenodo.22181415`**, v1.0, 13 arquivos, criado 2026-08-30T21:39:24Z.
Relações: `iscontinuedby` → `10.5281/zenodo.22110203` (Paper 2 v1.12),
`references` → OSF `yf7d2`, `issupplementedby` → o diretório no GitHub.

⚠️ `deposit/paperA/.readback-{rdm,legacy}.json` dizem `draft` / `unsubmitted`. São
snapshots **anteriores** ao publish e não foram reescritos. Conferir estado de
depósito **sempre** pela API (`GET /api/records/<id>` → 200 público = publicado),
nunca por readback em disco — é a mesma classe de "série viva citada como instante".

### T_seed_assign consumido, com precedência verificável

`ASSIGN-SEED-2026-08-30.md` pushado 21:18:35Z (commit `57980ed`) com a rodada 31774052
ainda em HTTP 425; a rodada emitiu 21:32:04Z, 13 min 29 s depois. Git e beacon são
fontes independentes.

⚠️ **A regra de designação declarada na primeira versão era INVENTADA** (ordenação
global) e foi retratada: a registrada é a estratificada de `assign_arms.py`, commitada
em 2026-08-16 e depositada na v1.12 — duas semanas antes do sorteio, o que salvou a
precedência. **As duas distribuições davam 117/39/39/39**, então conferir contagem não
teria pego. `ASSIGNMENT.json` foi regenerado pela ferramenta canônica;
`ASSIGNMENT-SERVING.json` é a tradução mecânica para a forma que o `resolverBraco` lê,
com round-trip verificado.

### Duas armadilhas de ativação, medidas

**A fronteira do epoch é 09:00 UTC, não meia-noite** (`epochInicioISO`,
`brief-outcome.ts:420`). Às 07:08Z de 01/09 o epoch corrente ainda era `2026-08-31`,
ausente da sequência: ligar ali serviria **controle em todo brief por 1h52**, com o
`is-active` dizendo `active`. Ativação foi segurada até depois das 09:00Z.

**`/api/brief` é chamado em rajadas**, não em fluxo — cron `7,22,37,52`, quatro por
hora de ~7 briefs, o que reconstrói os 672/dia. Uma janela de verificação de 8 min
pode cair inteira no vão e devolver zero sem que haja defeito.

### O canary dava RED falso — e uma lição de agosto foi retratada

Seis RED em 01/09 com a busca **saudável**. O `semantic-canary.sh` reimplementava um
predicado do `search.ts` sem o rótulo `hybrid` (que `:701` atribui a quem veio das duas
listas, e que `:711` já lia corretamente). Corrigido, mais um gate que impede o
`vectorize` inútil no self-heal. PRs: `openclaw-vps#28`, `#453`, `#454`.

⚠️ **A entrada de INCIDENTS de 2026-08-17 afirmava que `total=2/semantic=0/fts=0` "é a
assinatura de Gemini rejeitando toda chamada". Não é** — retratada no local. Distinguir
exige a **mensagem** do 429: `prepayment credits are depleted` (billing) contra
`Quota exceeded … per_minute` (rate limit que o retry absorve).

`scripts/vps-mirror/` foi removido (#454): era a quarta cópia dos scripts, sem fonte de
deploy. Restam **sete scripts duplicados** com `openclaw-vps/infra/scripts/`, três já
divergentes — avisada a sessão `openclaw-vps-a0`, a limpeza é lá.

---

## 2026-08-29 — o gate REPROVOU, e o §4.3.1 foi substituído

`ciclo-do-lote.py --esperar-zero-em 2026-08-29` saiu **`exit 1`, REFUTADA**: o lote foi
servido 108× com idade máxima de 7,42 dias, contra zero previsto.
`PREDICTION-2026-08-29.md` mandava reescrever antes de qualquer depósito. Cumprido.

**Causa.** Dois sub-pools de cobertura, não um: por agente (`sessions/<agente>/%`, 7 d) e
global (`entities/%` + `lessons.md`, **30 d**). O lote da retrodição era do primeiro, o da
predição é do segundo. Janela de um canal aplicada a lote do outro.

**O que entrou no lugar** (`pool-elegivel.py`, `POOL-ELEGIVEL-2026-08-29.json`): o canal
enxerga **108 chunks de 67.187 — 0,161%** — com **zero** nunca-servidos restantes, e
**esgota o pool inteiro todo dia** (12,4 slots por candidato). Não há lote a esperar; há um
recorte a alargar. A tese foi propagada para §1, §4.3, §6, §7, §9 e o `PAPER-SPLIT`.

⚠️ **Três erros meus no caminho, todos no §6 ou em memória:** piso contado como `AND` onde
o código diz `OR` (13 vs 128); explicação construída sobre `GLOBAL_FRESH_PATTERNS`
memorizado de 19/08, quando o código já tinha dois padrões (55 vs 108); e um commit que
alegou oito edições que **não foram aplicadas** — o script abortou no primeiro `assert` e o
`claims_check` passou verde sobre o arquivo intacto.

### ▶️ ESTADO / PRÓXIMO PASSO

**Voltaram e foram aplicadas:** DeepSeek (§4.3.1 e a refutação), GLM (§5.7/§5.7.1) e Kimi
(5 itens sobre o §4.1/§4.2). Da rodada do Kimi saíram quatro mudanças, e duas delas são
**retiradas de alegação**, não correções de número:

| o quê | onde |
|---|---|
| coorte por idade — a censura temporal **desinfla**, não infla (a coorte com oportunidade máxima é a mais não-exposta, 85,50% × 83,78%) | §4.1, `exposicao-por-coorte.py` |
| co-manchete nova: **10.008 = 74,75%** dos que passam o piso do próprio sistema nunca foram expostos | §4.1 |
| ⛔ retirada: `×0,38 por década de tamanho` — o eixo tem **zero** tipos entre n=53 e n=1.046 (32,1% da amplitude vazia) | §4.2, `lacuna-no-eixo-de-tamanho.py` |
| ⛔ retirada: "o teste separa curadoria de tamanho" — não separa, e nenhuma variável do corpus mede curadoria | §4.2 |

Mais 13 substituições lexicais (item 5) e a correção de um erro de atribuição que
sobreviveu a três revisões: "205 caracteres" era a média de **todos** os 14.456
`distilled`, não a dos 8.928 que a frase nomeia (**232**). Veio de consulta *ad hoc* de
27/08 sem artefato, e só apareceu ao virar script. Os três desvios estão registrados em
`DEVIATIONS-FOR-PAPER.md §7`.

**Rodando agora:** Grok e Codex sobre o manuscrito **consolidado** — as duas vozes que
nunca leram este paper, e ninguém leu a versão que existe depois das mudanças de hoje.
Grok ataca o argumento (com varredura de eco das alegações retiradas); Codex ataca a
máquina de verificação (alegação sem guarda, guarda que não pode morder, guarda satisfeito
por ocorrência coincidente).

**Depois delas:** aplicar o que sobreviver e, então, o depósito do Paper A — que **exige
aprovação explícita do Toto** e resolver o número de versão pelo estado do Zenodo, nunca
pelo rótulo do texto. O pré-registro existente (OSF `yf7d2`, Zenodo
`10.5281/zenodo.22110203`) é do estudo **interventivo**; o Paper A é trabalho distinto.

**Não bloqueia:** Paper B nunca começou (`NOX_P2_OUTCOME=shadow`, sem `ASSIGNMENT.json`);
interação designação × granularidade não medida; `colocation-probe.sh` nunca rodou e o
`kg-build` que ele observaria é semanal, aos domingos.

**Decidido e encerrado:** dois papers (28/08); webhook do Discord **não** será rotacionado.

---


## 2026-08-28 (tarde) — dois achados que mudaram como o teto é reportado

**O teto de 4,86% não é constante do mecanismo, em dois eixos independentes.**

1. **Resolução de `served_at`** (§5.7, `CEILING-GRANULARITY-2026-08-28.json`). O
   comparador é lexicográfico, então o teto é função de quantos empates o **formato** da
   chave produz — e a resolução é o default do `datetime('now')`. Truncando: 4,86% →
   36,29% → 80,29% → 99,43% de segundo a dia, sem tocar em código. Uma predição minha
   morreu no teste: coarsening **não** é monótono nos conjuntos, porque fundir estrato
   move o braço de **controle** junto. Cirúrgico porque `served_at` tem **um** consumidor
   vivo — `serveCounts` está exportado, testado e nunca chamado.
2. **Qual chunk o sorteio pegou** (§5.7.1,
   `CEILING-DESIGNATION-SENSITIVITY-2026-08-28.json`). Oito designações alternativas da
   mesma regra: 4,86%–7,43%, mediana 5,71%, e **a designação em vigor é a menor das
   nove**. As alternativas movem *outros* briefs, não só mais.

**§4.3.1 verificado por retrodição** (`BATCH-CYCLE-2026-08-28.json`): o lote de 09–10/08
serviu 8 dias, idade **máxima** nunca alcançando 7,00, encolheu 75→54 em 16/08 e zerou em
17/08 sem voltar. E o texto citava só uma das **duas** janelas — há `freshMaxAgeDays = 7`
(por agente) e `freshGlobalMaxAgeDays = 30` (global). Elegível ≠ alcançável: o global
ordena por `last_served ASC` e quem acabou de ser servido vai para o fim da fila.

**Separação em dois papers executada:** §4.5 reescrito, Apêndice A virou "relação com o
pré-registro", Apêndice C saiu, §5.1 ganhou a proveniência de `D`. E o **§6 perdeu uma
linha pelo critério que ele próprio declara** — o κ de 0,874 é a lição mais citável do
conjunto e não muda número nenhum deste paper. Sete viraram seis.

## 2026-08-28 — o gatilho do item 7(a) deixa de recusar `active`

Era o único item de implementação declarado como **bloqueio da ativação**. Estava
assim desde 27/08: em `active` a dose vem do braço sorteado no `ASSIGNMENT.json` e
não de `NOX_P2_SHADOW_W`, então o wrapper preferia sair YELLOW a vigiar com a dose
errada. Agora ele vigia.

O que o modo `active` forçou, e que não era detalhe de implementação:

1. **A janela deixa de ser o dia UTC.** O epoch vira às **09:00Z**, logo um dia UTC
   atravessa **dois** epochs e possivelmente dois braços. A janela vira
   `[E 09:00Z, E+1 09:00Z)`, só de epoch **já fechado**.
2. **Epoch de controle não tem dose para saturar** — a pergunta é indefinida ali.
   GREEN, mas com o motivo escrito.
3. 🔴 **`resolverBraco` devolve controle em TODA falha.** É a escolha certa para
   servir (não serve tratamento a partir de sequência não verificada) e a errada
   para vigiar: "controle no log" fica **ambíguo** entre sorteio e `ASSIGNMENT`
   ilegível, e a segunda hipótese enviesa o estudo para o nulo **em silêncio**.

Por (3) o gatilho passou a **cruzar o log com o `ASSIGNMENT`** — epoch × epoch,
braço designado × `servido`, dose designada × `w` do log. É a única coisa em toda a
instrumentação que compara **o que devia ser servido com o que foi**.

✅ **Horário movido 05:41Z → 09:12Z**, e a conferência do guarda achou um defeito
que não era o motivo da mudança: o `morning-report.sh` (06:30Z) YELLOWa status com
mais de 30 h, mas às 05:41Z uma **rodada pulada** envelhecia só até 24,8 h ⇒ **um
dia inteiro sem gatilho passava como GREEN**. Às 09:12Z: normal 21,3 h, pulada
45,3 h ⇒ morde, com 8,7 h de folga. Orçamento de 30 h mantido.

Verificação: 10 casos de mutação (`measurement/teste-gatilho-active.sh`) e os testes
mordem — neutralizar o cruzamento derruba T3/T4/T7, aceitar epoch aberto derruba T2.
Implantado em `/root/.openclaw/scripts/p2/` com sha conferido contra a fonte, e a
cópia anterior batia com o `HEAD` (zero drift).

## 2026-08-28 — propagação ao repo público: dois PRs abertos

As correções do dia chegaram ao `totobusnello/nox-mem` (linhagem publicada, que
é intencionalmente distinta da VPS — ver `docs/REDEPLOY-VPS-LINEAGE-PLAN.md`;
promoção é **uma correção por vez**, não sincronização):

| PR | o quê | estado |
|---|---|---|
| [#25](https://github.com/totobusnello/nox-mem/pull/25) | `indexOnly` em `/api/health` + `prune-orphan-vectors` — a classe de vetor **invisível** aos três instrumentos | aberto |
| [#26](https://github.com/totobusnello/nox-mem/pull/26) | `top_chunk_ids`/`top_scores` na telemetria (schema **v19**) | aberto |

⚠️ **O PR #26 NÃO leva `query_text`, e isso é o ponto.** O comentário do v6 em
`db.ts` declara que o texto cru da query não é armazenado; a coluna existe em
alguns DBs por reconciliação de drift, e **existir não é autorização para
escrever** — foi exatamente o erro que eu cometi na VPS em 27/08 e reverti no
mesmo dia. O teste B1 lê o `INSERT` do fonte e falha se ela reaparecer.

Verificação: 4 testes novos, **mutação testada nos dois sentidos** (tirar
`migrateToV9` derruba só A2; pôr `query_text` derruba B1 e B2), suíte completa
**590/590** no node 22. O Mac não compila `better-sqlite3` no node 26 — a
verificação rodou em cópia descartável na VPS, fora do caminho de produção.

## 2026-08-28 (madrugada) — vec0 medido e correções do dia incorporadas aos canônicos

**Reempacotar o índice vec0 corta 33,1% da latência de busca** (668,2 → 446,8 ms,
n=60 por braço, −221 ms). Medido em cópia; produção intocada. A aritmética do
tamanho previa ~34% e fechou: 103 chunks/1.236 MB → **68**/816 MB. As 2 de 12
sondas que divergiram são bloco de empate exato maior que o `LIMIT` (130 e 15 a
distância zero) ⇒ já arbitrárias. **Recomendação: fazer, com o envelope da D77.
NÃO executado — decisão do Toto.**

**⚠️ Retratação de três alegações minhas de 27/08** (commit `65e91ad`): são **16**
colunas sem escritor e não 13 (lista digitada no meu script); foram **seis**
instantes distintos e não um commit; e "sem `CUT` ⇒ regressão" vale só para um
grupo — os `reason_boost_*` **têm** `CUT`. O commit que eu culpei é 10 h POSTERIOR
à morte, e a assinatura no dado é buraco de 1h19 ⇒ **deploy**, não código.

**Incorporado nos canônicos:**
- `CLAUDE.md` regras **8–11**: censo de coluna sem escritor · guarda cujo predicado
  exige o dado que falta · vec0 é a única cópia dos embeddings (+ `BigInt` no rowid)
  · o ganho de 33,1% e como medi-lo sem se enganar;
- `docs/INCIDENTS.md`: telemetria de busca muda desde 19/05 (descoberta 3,3 meses
  depois) · os **2.074** vetores inalcançáveis e invisíveis aos três guardas;
- `docs/DECISIONS.md` **D77**: recomendação, envelope de segurança e por que não é
  urgente (o desperdício **não recorre** — `prune` 0/dia, `vectorize` 0);
- morning report: contador `vec0 fora do map`, alarmando no **crescimento**.

**✅ Feito no nox-mem (código), commit `32f78109` na VPS, empurrado:**
1. `search.ts` — **religado** o escritor de `query_text`/`top_chunk_ids`/`top_scores`.
   Verificado: busca real gravou (delta +1 sobre 6.318 congelados desde maio);
2. `prune-orphan-vectors.ts` — `countIndexOnlyVectors()`, que **conta** a classe
   invisível nos três caminhos de retorno (inclusive no `no orphans`, que era
   verdadeiro e cego). **Não apaga**: origem não identificada, e apagar sem saber a
   origem é apagar evidência;
3. `api-server.ts` — `vectorCoverage.indexOnly`. Produção agora devolve
   `{"orphans": 0, "indexOnly": 2074}`, os dois lado a lado.

Testes: **5 novos** (`src/__tests__/index-only-vectors.test.ts`), 5/5. Suíte
377/380 — as 2 falhas são pré-existentes em `edge-typing` (KG), reproduzem isoladas,
e o diff está confinado a 3 arquivos, nenhum de KG/schema.

**Repo público `totobusnello/nox-mem` — PR #25 aberto**, só com a correção que se
aplica lá (`indexOnly` no health). As outras duas ficaram fora **de propósito**: o
módulo do `prune` não existe no *core-kit trim*, e o schema dele não tem as colunas
de telemetria — adicioná-las é decisão de produto, não correção. Base:
`docs/REDEPLOY-VPS-LINEAGE-PLAN.md` do repo público, que registra em 17/06 que os
lineages são **intencionalmente diferentes** e a direção é promover fix por fix.

---

## 2026-08-27 (noite) — §5 do Paper 2 fechado; Proposição 1 verificada

**§5 escrito e verificado.** A derivação sai do comparador citado verbatim:
ordem lexicográfica em `(last_served, −salience)`, bônus só na coordenada
subordinada ⇒ permuta **dentro** de estrato, nunca entre. Corolário que importa
mais que o teto: **se `last_served` fosse injetiva o bônus seria identicamente
inerte** — todo o espaço de manobra vem de empates na coordenada dominante.

**Teste (`--modo porque`, 350 estados, paridade com o artefato de dose):**
17 estados mudam, 20 ids entram, **0** entradas fora do estrato de quem saiu.
Mutante (estrato próprio por id) ⇒ **20 violações**, aborta. O zero é resultado.

⚠️ **A primeira versão do teste era inválida** e o §5.6 do manuscrito registra:
classificava o designado por posição num pool que ela mesma montava, deu 25 contra
17 e só 1 dos 17 na classe. `interleaveFresh`/`FRESH_CANDIDATE_POOL` não são
exportados ⇒ era reconstrução. Teste válido só usa grandezas registradas.

⚠️ **`freshSlots = 2` não é medido:** default de `DIVERSITY_DEFAULTS`, sem
override na unit nem no `.env`, e é **teto** dos slots preenchidos. `brief_log`
não tem coluna de origem de slot ⇒ a divisão 8/2 não é observável no registro.

**Gatilhos:** status agora emite `ts_inicio`/`ts_fim`/`duracao_s` (a rodada
levava 911 s e era rotulada pelo início); `timeout` 1500→2700 s (folga era 1,65×,
e estourar dá RED por capacidade). Steal time deste host: 0–6%.

**Monitoramento:** `integrity` não alarmava por ausência perpétua (a perna de
idade exigia idade que só existe com linha). Fechado, 4 pernas testadas.
Autocorreção: os cron jobs deste host começaram em **23/08 ~15:40** — nenhum
domingo passou, `no runs yet` era verdade. Check rodado à mão: PASS.

**Próximo bloqueador:** §7 (~1 página) e §1/§8 em prosa. Antes de submeter:
recomputar a contagem de "pre-registration" no survey contra o PDF.

⚠️ **Pendente de decisão do Toto:** rotação do webhook do Discord (exposto em
transcript por `bash -x`) e o rebuild do índice vec0 (420 MB recuperáveis, só por
reempacotamento — `VACUUM` não serve).

---

> Estado-vivo enxuto. Histórico ≤ 2026-06-14 em `handoffs/_archive/HANDOFF-2026-04-28-a-2026-06-14.md`.

---



## 🟢 27/08 — reframe APROVADO: a manchete é a superfície, não a intervenção

O paper deixa de perguntar *"a memória interventiva funciona?"* e passa a responder
**"o que uma memória de agente em produção realmente entrega, e por que uma intervenção
plausível não muda isso"**. A intervenção vira o **instrumento** que prova que o teto é
estrutural. Integral: `paper2-interventional/SUPERFICIE-2026-08-27.md`.

**As duas superfícies, contagem exata** (`brief_log` cobre a vida inteira do `/api/brief`
e não tem poda; `access_count` cobre toda a busca, e o brief nunca escreve nessa coluna):

| corpus | brief | busca | união | **nunca exposto** |
|---|---|---|---|---|
| 67.187 | 1.787 | 9.755 | 11.051 | **56.288 = 83,78%** |

Desses, **10.008** passam o próprio piso de relevância do sistema.

**O achado, e ele sobreviveu a um teste que quase o derrubou:** a leitura "a curadoria
funciona, o gradiente de tipo prova" é **falsa**. Correlação entre `log₁₀(tamanho do
tipo)` e `% exposto` = **−0,728** (ρ = −0,714): o tamanho explica **53%** da variância, e
a separação não tem sobreposição — 5 tipos com n ≥ 1.000 ficam em 10,7–27,0%, 8 tipos com
n < 100 em 32,5–100%. `lesson` está em 100% porque tem 53 linhas, não porque é lição.
**O que o agente vê é decidido pela capacidade fixa da superfície, não pela relevância
que o próprio sistema atribui.**

**E é a mesma medida do teto da intervenção.** Janela fechada `[20/08, 27/08)`: 46.295
slots em 4.632 briefs, **201** chunks distintos, **3** presentes em **100%** dos briefs,
top-10 = **47,16%**. Comparador lexicográfico congela 8 dos 10 slots, sobram 2, e bônus
aditivo neles tem teto de **4,86%**. Não são dois resultados — é um.

⚠️ **Não existe desfecho a jusante instrumentado:** `answer_telemetry`,
`confidence_eval_log` e `agent_events` com **0 linhas**, e `search_telemetry` medindo o
**canário do cron** (48/dia = 2/hora × 24, `requesting_agent` não populado), não o agente.
**O reframe não precisa de um** — e essa é a maior simplificação disponível: a manchete é
superfície + mecanismo, e o contrafactual é **observado** por brief.

⚠️ **Uma inversão que quase entrou na nota:** cumulativamente a busca alcança 617 das 865
entities curadas contra 245 do brief; na **janela comum** dá brief **245** × busca **≥
151** — o brief alcança *mais*. E `search_telemetry.top_chunk_ids` parou de ser populado
em **2026-05-19 14:47:04** (zero de 04/06 em diante), o que torna qualquer comparação
brief-vs-busca **dentro de janela** impossível hoje.

**Protocolo:** item 6 ✅ **DECIDIDO** — estimando na presença de carry-over com
randomização por **dia** (por brief tem interferência fatal via `last_served`; por agente
não salva porque o sub-pool global é compartilhado). Itens 2 e 4 passam a **opcionais**
sob o reframe. Item 1 ✅ fechado, item 7 ✅ no ar.

**Próxima ação:** escrever o manuscrito — que hoje **não existe**. As três seções da
manchete estão medidas, travadas por `--assert-json` e reproduzíveis.

## 🟢 27/08 — item 1 do protocolo de calibração FECHADO, e ele reverteu a emenda

`measurement/replay-oportunidade.mjs` importa `buildBriefDiverse` do `dist` e reproduz a
**produção em 350 de 350** briefs da janela fechada (composição do controle, `churn`,
`would_enter`, `would_leave`; zero inventado, zero perdido). Isso fecha o defeito do §4
de `DEVIATIONS-FOR-PAPER.md` — "mede-se ordenação, não seleção".

**E derruba o §1.** O controle positivo publicado (`w = 100.000` ⇒ churn 0) rodava sobre
um pool **reimplementado**. No pipeline real, 9 doses × 350 estados:

| `w` | 0 | 0,5 | 1 | 2 | 4 | 7,5 | 15 | 100 | 100.000 |
|---|---|---|---|---|---|---|---|---|---|
| estados que mexem | 0 | 5 | 8 | **11** | 15 | **17** | 17 | 17 | 17 |

Monótono — em cada um dos 350 estados, não só no agregado — teto **17/350 = 4,86%**, e
`w = 2` devolve o `11/350 = 3,1429%` publicado. As três doses registradas **são
distinguíveis**.

⚠️ **Correção do grid grosso:** a saturação está em `(4,0 ; 4,4]`, **não** em 7,5. Grid
fino de 23 doses sobre os 17 estados: `w_min` mínimo 0,02, mediana 1,7, **máximo 4,4**
(espalhamento 220×). A "coincidência" com o topo da banda era o instrumento.

**Duas coisas mais, e a segunda é a mais urgente:**
1. **A grandeza que governa é DISTÂNCIA, não passo.** O maior `w_min` vale boost 0,0946
   em S1 — 1,79× o maior passo adjacente do pool (0,0527). O gatilho do item 7, calibrado
   sobre passo adjacente, **pode ficar verde enquanto o canal satura**: inválido no nível
   da grandeza, não do número. O censo reproduz a âncora publicada exata (38/11/27/0,0318)
   na coluna filtrada, e dá 64/34/30/0,0527 sem filtro.
2. **O sub-pool do agente está VAZIO** em `T_REF` — 265/6.001/3.011 chunks de
   `sessions/<agente>/%` passam o piso de importance e **zero** passam a janela de 7 dias.
   Logo `interleaveFresh([], global) === global` e todo o canal é o sub-pool global. Uma
   rajada de sessões muda a composição do canal **sob os pés do estudo**, e isso não está
   vigiado em lugar nenhum. O argumento estrutural (comparador lexicográfico)
sobrevive — é o que produz a saturação; a conclusão tirada dele, não.

⚠️ **O registro público agora tem DUAS linhas em que está pior que a realidade:** a
designação (defeito fechado descrito como aberto) e a banda (parâmetro com efeito
descrito como sem efeito). Falsidade que subestima não se conserta com o tempo.

**Três defeitos de instrumento novos, no código de PRODUÇÃO:** o serving filtra a
população elegível com `julianday('now')` apesar de receber `nowMs`; `brief_log.served_at`
tem resolução de **segundo** e 46,9% dos briefs dividem o segundo (⇒ o corte de replay
tem de ser por `brief_log.id`, e sob corte temporal a contagem sai 14 em vez de 12);
`ordenarCobertura` descarta a chave que ordenou o pool.

**✅ Item 7 no ar (27/08).** Dois gatilhos, fonte em `measurement/`, implantados em
`/root/.openclaw/scripts/p2/`, status em `/var/lib/nox-mem/p2/` lido pelo
`morning-report.sh` às 06:30Z. Cron: 40 → 42 linhas (backup em
`/root/.openclaw/crontab.bak-20260827T175704Z`).

- **(a) saturação, diário 05:41Z** — a regra é uma identidade, não um limiar:
  `churn(w_servido) == churn(w_absurdo)` ⇒ RED. Custa 2 doses de replay, não 23.
  Primeira rodada real (dia UTC de 26/08): 672 estados, `w=2` move 25, `w=100.000` move
  52, folga **0,4808** → GREEN.
- **(b) composição do canal, horário :09** — RED no **primeiro** chunk elegível para
  `agentFresh`. Limiares vêm de `DIVERSITY_DEFAULTS` no `dist` e o script **aborta** se as
  cláusulas do `WHERE` mudarem no fonte.

6/6 mutações mordem, incluindo status velho ⇒ YELLOW e morte por sinal ⇒ RED.
⚠️ O (a) **recusa rodar em `active`**: lá a dose vem do `ASSIGNMENT.json`, não de
`NOX_P2_SHADOW_W` — é item a implementar antes da ativação.

**Próxima ação:** o que resta do protocolo são **decisões**, não medições — item 2
(declarar a janela antes de abrir), item 6 (carry-over: washout · modelar dependência ·
estimando na presença de carry-over) e item 4 (o `N = f(dados)`, que depende do 6).
Depósito v1.13 segue **preparado e não executado**.

Integral: `paper2-interventional/REPLAY-OPORTUNIDADE-2026-08-27.md`. Commit `e4a5cc3`.

## 🟡 Estado atual (2026-08-27, 16:52 BRT) — emenda PRONTA e NÃO depositada, por decisão; desvios vão no paper

> **O estudo está bloqueado por decisão da própria emenda, não por impedimento
> externo.** `Δ_cut` perdeu estatuto de parâmetro: o referente que o registro nomeia
> ("salience spread at the brief cut") não existe — o comparador do pool é
> lexicográfico e `salience` só desempata `last_served` idêntico. A banda
> `{2,0 · 4,0 · 7,5}` está **invalidada como escala calibrada**; recalibração
> prospectiva fica aberta.
>
> **Cinco revisões adversariais, quatro famílias.** GLM e Codex sobre a 1ª redação
> (derrubaram 3 de 5 decisões, incluindo uma **regressão da FATAL F2** que eu havia
> reintroduzido). DeepSeek, Kimi e Codex sobre a 2ª — DeepSeek e Kimi acharam
> independentemente o mesmo bloqueador central (§3 e retratação 30 se anulavam), e o
> Codex arbitrou a formulação. Recibos **e saídas** versionados em
> `paper2-interventional/receipts/`.
>
> ⚠️ **O recibo do Codex da 3ª rodada é irregular e está declarado:** o wrapper deu
> `exit: 124` (timeout 1.800 s, 39 bytes); o resultado veio de invocação direta, fora
> do contrato. Recibo cunhado a partir do artefato (358.332 B, `sha256 5ad86e36…`).
>
> ✅ **Três defeitos de instrumento REMEDIDOS** (`REMEDIATION-2026-08-27.md`):
> a "descontaminação" era rollback temporal de **148×** (3.735 linhas removidas para
> excluir 25); `julianday('now')` em 3 scripts fazia a população mudar a cada
> execução; e `pos-regra.py` tinha janela aberta por cima (o `11/310` já era 359).
> Números que caem: `8/268`, `20/560`, `11/310`, `2.212`, `2,9851%`, `3,5714%`.
> Números que entram: **11/350 = 3,1429%** em janela fechada, base **132/2.226 =
> 5,9299%**.
>
> ⚠️ **Duas correções que eu ia aplicar estavam ERRADAS** — `19/27` e `40 pares/13
> zeros` vinham do rollback, não da exclusão das sondas. O rascunho estava certo
> (`16/27`, `38/11`). Registrado no §7.4 da emenda.
>
> ⚠️ **Eram cinco sondas, não três** — 25 linhas, não 15. Duas às 20:28:55–56, **55 s
> depois de o mecanismo subir**, porque foram elas que verificaram que ele subira.
> Nenhuma das cinco vozes achou isso.
>
> ✅ **`claims_check.py` consertado**, incluindo a remoção de uma invariante que
> codificava raciocínio inválido (exigia a taxa nova **dentro** do IC da antiga —
> sobreposição de IC não é equivalência). Teste de mutação: **18 falsificações, 18
> mordidas**.
>
> ✅ **Passo 0 do §8 FECHADO 27/08:** blobs de serving depositados, conferidos byte a
> byte — `serving-brief.ts` (44.748 B), `serving-brief-outcome.ts` (21.213 B) e
> `serving-p2-outcome-test.ts` (22.673 B, novo, porque o §1 afirma que 5 mutações do
> fonte fizeram os testes falharem e sem o arquivo isso é infalsificável).
>
> 🔴 **E o depósito revelou que o commit que a emenda citava NÃO EXISTE.** `0087c918`
> não é commit, não está em ref nem no reflog, em nenhum dos 15 repos do host. O
> conteúdo estava certo — é `1da78560`, mesmo timestamp e mensagem —; o **nome** morreu
> quando o merge `5174e0fa` reconciliou a VPS com o origin, 37 min depois. Cinco vozes
> adversariais leram a emenda e nenhuma checou se o hash resolvia. Retratação 43.
> Correção estrutural: o manifesto passa a pinar por **`sha256` dos bytes**, que
> sobrevive a rebase e é conferível sem acesso ao repo privado.
>
> 🟡 **DECISÃO 27/08 16:52 BRT — não emendar o registro por enquanto.** O pré-registro
> fica como registrado e os desvios são declarados no **paper**. A obrigação está em
> `paper2-interventional/DEVIATIONS-FOR-PAPER.md`, criada porque não havia manuscrito
> nem doc de desvios: "reportar depois" sem lugar onde ficar é "não reportar".
>
> O depósito v1.13 está **preparado e não executado** — 99 arquivos, 45 uploads, três
> gates passando, readback duplo. Nada foi enviado ao Zenodo. Voltar atrás custa o token
> e um `prepare`.
>
> ⚠️ Custo aceito: o registro público segue afirmando três coisas falsas (`Δ_cut`, a
> banda, a alocação) **e** declarando a designação como defeito *aberto* quando está
> fechada — esta última é a única em que o registro está **pior** que a realidade, e ela
> não se resolve com o tempo.
>
> **Próximo passo:** o protocolo prospectivo de calibração (8 itens do §5), que é o que
> desbloqueia o estudo. Depois: `T_seed_assign` → `ASSIGNMENT.json` → `active` → Epoch 1.
>
> ⚠️ Se o depósito voltar à mesa: reler
> `feedback_the_serialization_you_read_bounds_what_you_can_verify` e
> `feedback_rdm_put_silently_drops_legacy_shaped_metadata` — o PUT no Zenodo já apagou
> autor e licença uma vez devolvendo HTTP 200 — e reconferir os 6 substituídos por md5.

---

## Estado anterior (2026-08-26, 20:20Z) — regra nova NO AR e inerte; seed declarada, esperando a rodada

> ✅ **DEPOSITADO 2026-08-26T14:01Z** — Zenodo **`10.5281/zenodo.22110203`**
> (conceito `10.5281/zenodo.21964093`), version 1.12, **60 arquivos**, state
> `done`. Tag `paper2-v1.12` no repo aponta para o commit exato.
>
> ✅ **Regra de designação DECIDIDA 2026-08-26T14:47Z — opção B** (sorteio
> pseudoaleatório com seed declarada). Custo aceito: 8,8% de dose agregada, para
> remover a dependência da calibração de uma família do painel.
>
> ✅ **Layout da chave CORRIGIDO 19:40Z, antes de congelar:**
> `argmin SHA256(seed ‖ "|" ‖ chunk_id)` — `sig_primary` **saiu** da chave. Todos
> os 19 valores reais contêm `|`, o próprio separador, então o layout aprovado não
> era injetivo. Removido em vez de trocar o separador porque cada chunk pertence a
> exatamente 1 grupo ⇒ o campo não carregava informação. Ganho: a chave depende só
> de ids congelados.
>
> ✅ **Fase 1 NO AR (restart 19:58Z), e deliberadamente INERTE.** Na VPS:
> `designadosGlobais` (derivação global, não condicional ao pool),
> `carregarDesignados` (arquivo congelado preso por path+sha256, como o
> `ASSIGNMENT.json`), `chaveDeDesignacao` (contrato de bytes), guarda de drift.
> `cDesignacao()` e `NOX_P2_C_DESIGNACAO` **removidas** — constante retratada não
> fica viva. Log ganhou `designated_ids` + `boost_by_id`. Testes: 26/26 no módulo,
> **379 passes / 0 falhas / 1 skip** na suíte de 380, e **5 mutações do fonte
> confirmadas mordendo**.
>
> ✅ **Seed declarada com precedência verificável.**
> `DESIGNATION-SEED-2026-08-26.md`, rodada **`R = 31657512`**, emissão
> **20:25:00Z**. Push do commit `40d2462` às **20:07:24Z** *(data do GitHub, não do
> meu relógio)* — folga **1.056 s** sobre requisito de 300 s, e `GET
> .../public/31657512` devolvia **HTTP 425** na escrita. O **frame** de 55 linhas
> também está depositado (`p2-verdict-frame-2026-08-26.csv`, sha256 `9d0d80d6…`,
> 20:08:55Z): congelar o quadro antes da aleatoriedade fecha a porta de ajustar a
> população depois de ver o sorteio, e a verificação por terceiro deixa de depender
> do banco.
>
> ✅ **Seed derivada e regra VIGENTE desde 20:28Z.** `randomness`
> `8fd8522f…67a6d` → seed `e5d134ee…22d7`; 19 grupos, 19 designados,
> `sha256` do conjunto `e549420907cd…da001b`. **TS × Python concordam lendo
> fontes diferentes** — a TS consultou `p2_verdict` ao vivo, o Python leu o CSV
> depositado 16 min antes, e hashes iguais provam de uma vez que as derivações são
> a mesma regra **e** que o frame corresponde à tabela. Boosts conferem com
> `w·Δ_cut·sev`: 0,0215 (S1) e 0,043 (S2); sorteio deu S1=10/S2=9, dose 7,0000
> (esperança 6,6134, máximo de A 7,2500).
>
> 🔴 **`Δ_cut` MEDIDO, e não pode ter referente.** `coverageCompare`
> (`brief-diversity.ts:130-140`) é **lexicográfico**: se `last_served` difere,
> devolve `al − bl` e **nunca consulta `salience`**. O boost é aditivo em
> `salience`, a coordenada subordinada. Pool medido: posições 0-2 com
> `last_served 18:37:05` (não-estudo), primeiro chunk do estudo na posição 3 com
> `18:37:06` — **um segundo depois** — e `freshSlots = 2`. Ele tem `salience`
> **mais alta** (0,7128 vs 0,6822) e perde. Varredura offline no caminho de
> produção: `churn` **0** em `w = 2,0/4,0/7,5` **e em `w = 1.000` e `w = 100.000`**,
> com 19 boosts emitidos. A banda satura no braço mais baixo: maior gap 0,031809 <
> boost de S2 a `w=2,0` (0,043).
>
> ▶️ **Próxima ação: as duas revisões adversariais da emenda**
> (`AMENDMENT-DRAFT-band-collapse-2026-08-26.md`, rascunho **sem número** — número
> é fato do depósito). Rodando GLM e Codex. Depois: depositar → acumular janela de
> ativação → recalcular `N` → registro prospectivo → `T_seed_assign`.
>
> ⚠️ **`N` NÃO pode ser fixado com os 4,1693%.** Essa taxa é de quando havia **1**
> designado por grupo escolhido por `w_min`; agora são **19**. A taxa nova precisa
> de janela real (~26 linhas/h desde 20:28Z).
>
> ⚠️ **O `claims_check` NÃO enxergava a emenda** — mutei a taxa e a banda inteira e
> ele imprimiu "sweep clean" nas duas vezes. `delta_cut_check` fechou isso, mas a
> **primeira versão era decoração**: `str(valor) in join(todos_os_md)` deixava
> passar falsificação no documento que afirma (o número segue em outros docs) e
> `"15"` casa em qualquer lugar. Reescrito para ancorar ao rótulo **no arquivo que
> afirma** e para **recomputar** as contagens de vitória a partir dos 27 gaps
> depositados. **7 mutações, 7 mordem.**
>
> ⚠️ **O `churn` do shadow está em ZERO por desenho, e isso foi declarado às
> 20:05Z, antes do restart.** Sem conjunto designado o mapa de boost é vazio. Linha
> de base para atribuição, em janela FECHADA por sha256 do NDJSON
> (`2026-08-21T22:57:48.194Z` → `2026-08-26T19:52:07.775Z`, 3.166 linhas): `churn`
> positivo **132 = 4,1693%**. São esses 132 que devem desaparecer. **N=3 na
> verificação pós-restart não é evidência** (p=0,88 de dar zero por acaso) — o
> mecanismo está provado, a taxa precisa de tráfego real (~26 linhas/h).
>
> ⚠️ **Não sondar `/api/brief` para levantar N.** Ele não tem gate de tracking
> (`brief.ts:1086` insere em `brief_log` sempre, e `brief_log` alimenta
> `last_served`, que ordena o pool). Não existe `?track=false` como no
> `/api/search`. As 3 sondas de verificação escreveram 15 linhas tocando 3 chunks
> do estudo; **não apaguei**, e a razão inverteu minha decisão inicial: os 3 já
> tinham 47-48 servings, o último 1h51 antes, logo são as linhas 48/49 de uma série
> que o tráfego real já produzia — não a mudança qualitativa nunca-servido →
> servido. Registrado em `DECISION-designacao-2026-08-25.md`.
>
> ⚠️ **O TS novo está NÃO-COMMITADO na VPS** (`nox-workspace`, repo privado; 3
> arquivos modificados). Código vivo em produção sem commit — e existe mecanismo
> de "auto session wrap-up" que o engoliria com mensagem genérica.
>
> ⚠️ **`T_seed_assign` continua aberto.** Designação escolhe *qual chunk*;
> `T_seed_assign` escolhe *qual braço*. Nomes e declarações separados — confundi-los
> permitiria a quem conhece uma inferir a outra.
>
> O GLM fechou a rodada com `exit: 0` e **achou defeito real** — as correções
> entraram em `75fc353` (retratações 15-17). ⚠️ Conferir o **recibo** com
> `exit: 0` antes de aceitar qualquer veredito: hoje duas invocações do Grok não
> produziram análise (uma sem recibo, outra `exit: 124`) porque eu montei o
> briefing com paths de servidor e o wrapper não faz SSH.

### O que mudou de natureza

A emenda deixou de declarar mecanismo **e estimando** e passou a ser
**descritiva** (commit `16a7226`, 672 linhas). Razão medida: `servido="controle"`
em **2.221 de 2.221** registros ⇒ **zero desfecho sob tratamento** ⇒ `N` e
`T_seed_assign` não são estimáveis em shadow. Os 2.221 registros são declarados
**piloto descritivo que não entra em análise confirmatória**; o estimando vai a
**registro prospectivo separado**.

Quatro vozes (Grok, DeepSeek, GLM, Codex) vetaram a redação anterior. Kimi
revisou a reescrita e achou 3 bloqueantes; o GLM revisou depois e achou 6, dos
quais 4 procedem. Todos corrigidos. **28 retratações** no §4.

⚠️ Duas alegações do GLM foram **refutadas por medição** e ficam no Anexo B: a
população 1.305 é consistente (o peso divide o frame pela **amostra** 242, não
pelos 234 adjudicados, e o frame de A é 48, não 46 ⇒ `48 + 1.257 = 1.305` exato);
e o desenho amostral do estrato B **está** declarado — em `LAMBDA-SEED`, que eu
simplesmente não passei à revisão. Mas a lição contrária vale: a alegação
rejeitada sobre `base` carregava o defeito que derrubou duas afirmações.

### Janela de piloto CONGELADA

`[2026-08-21T22:57:00Z ; 2026-08-25T10:22:00Z]`. Números emitidos por
`pilot_window_stats.mjs`, travados em `PILOT-WINDOW-2026-08-25.json`
(`--assert-json` falha se divergir). A série cresce 28 registros/hora — contagem
citada como instante envelheceria num depósito imutável.

| | |
|---|---|
| total · churn>0 · deslocamentos | 2.221 · 102 · 111 (93×1 + 9×2) |
| pré-gate / pós-gate | 954 com **0** / 1.267 com 102 = **8,1%** |
| série horária pós-gate | 47 h · média 7,8% · mediana 3,6% · 0,0–46,4% · 14 h com zero |
| autoria | entram **16/16** ids e **111/111** eventos do estudo; saem 25/33 e 99/111 |

### 🔴 O defeito que bloqueia o registro prospectivo (§5)

**A designação não está validamente congelada.** O código consome
`CUT_FRESH = 0,7342` (`brief-outcome.ts:235-238`) cujo referente a emenda
retrata. E o desempate registrado (`w_min` → `created_at` → `chunk_id`,
`PREREG-DRAFT.md:535`) **nomeia uma coluna que não existe** em `p2_verdict` —
não é só não-implementado, é não-implementável como escrito.

Medido: **4 dos 7** grupos multi-membro têm empate exato em `w_min` (19 grupos
totais) e nesses **o designado saiu da ordem incidental do SQLite**. Os 111
deslocamentos são reproduzíveis como agregado mas **não atribuíveis a regra
determinística**.

⚠️ Esse número era **5 de 7** até 15h55; caiu para 4 quando o GLM levantou que
`base` podia não ser invariante entre chunks de mesma severidade e eu fui medir.
`salienceBase` é `calculateSalience` (`src/salience.ts:246`), que tem
`0,20 · log1p(access_count)/log(1000)` e **nenhum** termo em `written_at` — os 55
chunks têm 9 bases distintas. E como `access_count` cresce quando o chunk é
servido, a estrutura de empates **varia no tempo**: o 4/7 é do fechamento da
janela, não da época dos 111 deslocamentos, e aquela não é recuperável.

⚠️ **Decisão pendente do Toto:** escolher a regra de designação substituta. Não é
implementação — é decisão, e ela decide o tratamento em 4 dos 19 grupos. Opções,
requisitos e recomendação em **`paper2-interventional/DECISION-designacao-2026-08-25.md`**.
Recomendo **B** (sorteio com seed declarada, mesma maquinaria do λ) sobre **A**
(severidade máxima): A troca o acidente da ordem do SQLite pela calibração de um
painelista — `xai` responde por 72,2% do share de S2. Custo de B é dose, e dá
para medir esse custo antes de decidir, sem tocar em desfecho.

✅ Achado ao documentar: `access_count` só é incrementado por `recordAccess`
(`src/search.ts:396`), nos caminhos de `search`. **Brief serving não incrementa**
⇒ não existe laço designação → serving → designação. A designação não é
pós-randomização; é **não congelada** (depende de tráfego de busca exógeno).

### Ordem de operações (§8 da emenda)

1. Depositar a v1.12 — **declara o defeito antes de consertá-lo**, senão o
   documento descreve um sistema que já não existe (o `commit 2740ded3` citado)
2. Consertar a designação (4 itens do §5.3)
3. Registro prospectivo do estimando/estimador/variância
4. `T_seed_assign` (= gerar `ASSIGNMENT.json` com sha256, seed ancorada no OSF)
5. Passar a `active` via drop-in; verificar por **estado observável** que
   `servido` alterna e que `p2_arm_unresolved` é zero
6. Epoch 1

### Retratações e achados do dia

14 retratações consolidadas no §4. As de hoje: o vocabulário de **"desempate"**
(a salience **seleciona 2 entre 12–31**, medido — grupo de empate tem 12 a 31
chunks e `fresh_added` é 2 em todos os registros); `CUT_FRESH` (0,8524 é o cut do
pool **principal**, o congelado é 0,7342); e a taxa de ativação (**8,1%**
pós-gate, não 4,6% da série inteira).

Também caiu a leitura de 24/08 de que a série seria transiente de depleção: o
zero das primeiras 954 decisões é o **gate de maturidade**, e a transição
`churn = 0 → > 0` **não** coincide com a migração de host (o gate abriu 2h37
antes do snapshot; o hiato de coleta censurou a janela).

### Notas operacionais

- **Piloto segue rodando** em shadow. A janela depositada está fechada, então
  nada do que vier depois a contamina.
- **Infra migrou** para o KVM2 (2 cores/8 GB); o KVM8 ficou só para
  pesquisa (K=8). KVM2 estabilizou em load ~0,7 (era 8,36 no dia da migração).
- **Dois hiatos** de 23/08 declarados no §6 com reconciliação: 4 ciclos/28
  registros **perdidos** + 12 ciclos/84 **nunca gerados** = 16 ciclos = 112 =
  672−560.
- ⚠️ `codex-cli` atualizado 0.139.0 → **0.149.1** (`gpt-5.6-sol` exige ≥0.14x; o
  binário do brew é symlink para o pacote npm).

---

## Estado anterior (2026-08-22, 01h) — os 3 componentes no ar; painel rodado; ativação é time-gated

> ▶️ **Próxima ação: em 2026-08-23 depois das 09:00Z**, ler
> `/root/.openclaw/logs/p2-serving.ndjson` e medir a **fração de ativação** (`churn`
> por agente). É o número que decide banda e `N`. Antes disso não há o que medir — e
> `churn > 0` antes de 23/08 09:00Z significa que o gate de maturidade está furado.
>
> Enquanto isso, o único trabalho desbloqueado é **consolidar a emenda v1.12**:
> `paper2-interventional/AMENDMENT-v1.12-DRAFT.md` hoje é remendo de retratações e
> precisa virar prosa depositável.

### Em produção hoje (4 PRs, todos mergeados e deployados)

| PR | o que |
|---|---|
| `#45` | **componente 2** — dual-compute do boost. `alt` = controle, `altBoosted` = tratamento, `diffP2` = deslocamento por brief. Boost no estágio (b) (`ranked.sort`), população pelo JOIN com `p2_verdict.chunk_id` |
| `#46` | **componente 3** — regra de parada mecânica, arm-blind por construção da fonte (`p2_verdict` não tem coluna de braço). Constantes travadas: janela 3 epochs, multiplicador 3×, baseline mín. 14 dias |
| `#47` | **gate de maturidade** — o chunk não pode agir no epoch em que foi escrito (`written_at <= início − 24h`), conforme §3:642 + §2:550 |
| `#48` | docstring do write path corrigido: ele **não** embeda |

Estado observável: `NOX_P2_OUTCOME=shadow`, `NOX_P2_SHADOW_W=2.0`,
`NOX_P2_SERVING_LOG` recebendo linhas. `p2_verdict` com **280** linhas (225 S0 sem
chunk · 33 S1 · 22 S2), invariante chunk⇔veredito **55/55**. `abort-check` em
`exit 4` — 7 dias de histórico contra o gate de 14, **recusa avaliar** em vez de
reportar "sem halt". Suíte **340/0/1**.

### O painel rodou — 870/870, zero quota, 960,7 s

**Antes de rodar, achei o harness quebrado desde 16/08:** o commit `d11afee`, um
censo de *documentação*, traduziu para inglês o marcador que delimita o corpo do
prompt; `carregar_prompt` levantava `IndexError` **antes da primeira chamada**. O
corpo nunca mudou (dá o `5b22f02c…` travado). Conserto real não foi a string: o
hash **era gravado e nunca conferido**. Agora o runner recusa rodar se divergir
(`d09b3cb`).

Cadeia de precedência: declaração pushada **22:17:50Z**, rodada `31515871` emitida
**22:22:57Z**. Amostra estratificada — censo dos 48 `is_error` + 242 de 1.257 a
19,235% — bateu exata com o declarado; o amostrador recusa escrever se divergir.

| | |
|---|---|
| **λ̂** | **0,0775** [0,0539 ; 0,1011] |
| Consolidado | 225 S0 · 33 S1 · 22 S2 · **0 S3 · 0 S4** |
| Abstenções | 12 ⇒ 10 episódios abaixo do piso (3,45%, contra 2,67% na calibração) |

**Zero S3/S4 em 870 chamadas** confirma o baseline zero do §3 em dados frescos — a
cláusula (b) do abort segue em "≥1 derruba".

### 🔴 O achado do dia: o estrato S2 repousa em UMA família

Share de S2 nas próprias falhas: **moonshot 24,2% · zhipu 25,9% · xai 72,2%**. Os
três concordam sobre *haver* falha e divergem sobre *quão grave* (concordância par a
par no nível: 87,9/88,8/89,4% — parecidas entre si). E **dos 22 S2 consolidados, 22
têm `xai = S2`**; sem xai sobreviveriam 5.

Como `W_OUTCOME ∝ severity` e a §2 trata "S2 e acima" como população tratada, o
tamanho dela depende da calibração de severidade de um painelista. O §9 registrou
leave-one-family-out sobre o veredito **binário**; o eixo que carrega a dose é o
**nível**, e ninguém tinha olhado. ⚠️ Não usar LOFO para medir isso — mediana
inferior de 3 é o valor do meio, de 2 vira o **mínimo**, e o estimador muda junto.

### Medido com a população real

- **A designação exclui 65%.** 19 grupos de assinatura para 55 chunks (12×1, 2×2,
  2×4, 1×6, 1×8, **1×17**). Um boost por grupo ⇒ **19 de 55 tratados**, 36 sem
  boost, e 17 chunks (31%) numa única assinatura. A maior parte do que o write path
  escreve é **massa de controle dentro do braço de tratamento**.
- **Gate de cobertura correto:** 55 `compiled` (imp 0,90) passam, 55 `frontmatter`
  (0,40) **nenhum** passa — um candidato por episódio.
- **`churn = 0` não é resultado sobre a dose.** O snapshot servido é de
  `21/08 09:00:51Z` e contém **0** chunks do estudo e nem a tabela `p2_verdict` —
  escritos ~13 h depois. O zero mede ausência de população.

### O que eu retratei hoje (importa para não reconstruir errado)

1. **A intervenção NÃO é nula.** Provei nulidade com monotonicidade de `W_OUTCOME`
   supondo *todos* os chunks impulsionados; a designação impulsiona **um por grupo**
   ⇒ o pool mistura designados e não-designados ⇒ a dose reordena. Kimi e Grok
   acharam o mesmo furo por caminhos independentes.
2. **Os "três platôs" também eram aritmética** sem desfecho observado (DeepSeek).
   Margens de 0,0070 e 0,0035 contra spread de agente de 0,1822.
3. **Não existe "a barra".** O pool ordena `last_served ASC` primeiro; salience só
   desempata entre nunca-servidos. Publiquei 4 valores em 4 dias porque é **estado**.
4. **O cut principal é agente-heterogêneo** (0,610–0,792), não o `0,8524` registrado.
5. **λ̂ = 7,75% é consistente com o desenho** — o `~30%` registrado é share *das
   falhas*, e o parâmetro é `p̂0 = 0,1118` entre **oportunidades**. Anunciei como
   "4× menor" e estava comparando referentes diferentes.

### Fila

| item | estado |
|---|---|
| Medir ativação | **23/08 após 09:00Z** — time-gated pelo próprio gate de maturidade |
| Consolidar emenda v1.12 | desbloqueado, é o trabalho de amanhã |
| `T_seed_assign` | só **depois** de congelar o mecanismo emendado |
| Gate Stanford | série completa (2.064 rows, 14 dias, 07→20/08) |
| `edge-typing.test.ts` deixa `nox-mem.db` no cwd | pré-existente; suíte falha 2 ao re-rodar sem limpar |

---

## 🟢 Estado atual (2026-08-19) — componente 1 EM PRODUÇÃO; falta uma rodada de painel

> ▶️ **Próxima ação: rodar o painel sobre uma janela recente para medir λ** (taxa de
> episódios *adjudicados como falha* por epoch). É o último número que a emenda
> v1.12 precisa. O denominador já está medido: **309,4 episódios/epoch**.

### Em produção hoje

| | |
|---|---|
| `NOX_API_TOKEN` | **rotado** 2026-08-19 (nunca havia sido; 11 arquivos compartilhavam o valor). Um só consumidor: `api-server.ts:120` |
| `nox-workspace#42` | **mergeado e deployado** — write path de falha adjudicada, arm-blind, atrás de `NOX_P2_WRITE_PATH=on` |
| `nox-workspace#43` | **mergeado e deployado** — guarda de isolamento do log |
| golden test em prod | briefs **idênticos** ao pré-deploy nos 3 agentes, com a flag ligada |
| verificação | 12/12 (schema/invariantes/idempotência) + golden 12/12 byte-idêntico + 7/7 HTTP |

O que importa nos testes HTTP: **localhost sem Bearer → 401**. O gate geral deixaria
passar; esta rota exige o token incondicionalmente.

### Medido em 19/08

- **309,4 episódios/epoch** (10 dias completos recentes); piloto dava 319 ⇒ **o volume
  da frota não mudou**. Projeção do §9 era ~396: ~15% acima.
- Volume total do estudo: 234 × 309,4 = **72.400** episódios ⇒ 724 janelas de quota
  Moonshot. A decisão de painel reduzido do §9 fica de pé em qualquer base.
- `is_error` caiu de ~16% para ~2-5% **com o total estável** — sinal real, candidato a
  covariável de tempo.
- Os 7 agentes estão no archive; o stream vive em `.claude-nuvini-team` (failover) e o
  archive está em paridade.

### Bloqueio da emenda v1.12

Uma emenda, não duas (decidido). Falta λ. **Escreve-se sem λ:** o corte não existe, a
escada de severidade, o primário é pooled 117 vs 117, `CUT_FRESH` não sobrevive como
modelo, `w = 2.0` está na borda. **Não se escreve sem λ:** percentual nenhum, `w`
necessário, teto pooled, "o primário sobrevive", a banda como platôs.

⚠️ O sorteio (`T_seed_assign`) está bloqueado até λ medido e banda re-registrada.

### Revisões adversariais desta rodada (todas com recibo verificado)

Grok 4.6 (2.577 B) e Kimi K2 (13.170 B + 40.702 B) acharam 12 defeitos que o censo
mecânico não pegou, incluindo dois estruturais: as shares de severidade estavam sem
proveniência (recuperada — `SHARES-PROVENANCE-2026-08-19.md`, e a **unidade** estava
errada: por veredito, não por episódio) e "por construção" apoiado num lock de campos
que a produção não implementava.

---

## 🔴 Estado atual (2026-08-18) — o §2 modelava um limiar que o código não aplica; componente 1 no ar em PR

> ▶️ **Próxima ação: decisão de desenho do Toto — dose absoluta ou relativa ao cut do agente.** Ela destrava a emenda v1.12 e o componente 2. Nada mais depende de medição.

### O que caiu

Auditoria claim-por-claim do §2 contra o código de produção
(`paper2-interventional/AUDIT-SECTION2-SERVING-2026-08-18.md`): **14 afirmações
travadas caem de um defeito de raiz só.** O §2 modela entrada no brief como
*cruzar um corte* (`CUT_FRESH = 0.7342`); a produção não aplica corte nenhum —
`pick` fase 3 toma os 2 primeiros nunca-servidos, sem limiar. **Entrar é vencer
fila, não cruzar barra.** Dose, banda, alcance, tetos e a testabilidade de H1
vieram todos do modelo morto, incluindo a frase que garantia que o desfecho
primário ficava intocado.

Medido, dirigindo `dist/` na VPS:

| | |
|---|---|
| ingresso a `w = 0` | 4 severidades × 6 agentes, idades 1 d e 7 d; nada a 30 d — a **janela de idade** decide |
| sob 30 d do inflow do estudo | **só S4@1d entra** — 0,08% das falhas. A dose vira **desempate entre chunks do estudo** |
| cut principal real | 0,6100–0,7922 por agente (registrado: 0,8524) |
| `Δ_cut = 0.043` | atravessa **3–11 slots** (gap adjacente 0,0038–0,0157) — a dose é **mais agressiva** que o texto |
| gate de cobertura | **126 de 168** chunks de lesson reprovam — duas implementações de inferência de tipo |

**Sobrevive intacta a camada de desenho inteira** — `N = 234`, ICC, painel,
calendário, `assign_arms.py`, washout, α ordinal — e as travas de método. Nada
aqui olha dado de braço.

### O que subiu

**Componente 1 (write path de falha adjudicada):** `totobusnello/nox-workspace#42`,
pronto para review. Arm-blind por construção, atrás de `NOX_P2_WRITE_PATH=on`.
Verificação 12/12 + golden 12/12 byte-idêntico, contra cópia throwaway do DB de
produção, com controle positivo nos dois. Falta só a camada HTTP, que é deploy.

Ele é o que **mede a taxa real de episódios adjudicados por epoch** — os
`~396/epoch` são projeção, e todo cut medido depende dela.

### Fila

1. ⏳ **Toto:** dose absoluta vs relativa ao cut do agente (o cut é por-agente, 0,61–0,79)
2. deploy do #42 + os 3 testes HTTP ⇒ taxa real de episódios
3. emenda **v1.12** única (Zenodo + 2º registro OSF) cobrindo a tabela inteira
4. componentes 2 e 3, `shadow → active`, freeze, sorteio, epoch 1

⚠️ Aberto e operacional: **a escrita de entities parou em agosto** (749 jun → 6 jul
→ 0 ago), e é ela que deixa o sub-pool global vazio.

---

## 🟢 Estado atual (2026-07-29 noite) — peça 3 FECHADA, `p̂0` deixou de ser piso, e a projeção de K errou por 2-3×

> ▶️ **Próxima ação: acumular epochs.** Todos os bloqueadores de decisão caíram (paridade · ICC · volume/painel). O que falta é cluster: 11 epochs não estimam ICC, e eles chegam de graça a 1/dia.
>
> ⏳ Sem intervenção: backlog do moonshot (`tmux -L peca3`, sessão `moon`) — **demovido de bloqueador**, ver abaixo.

### Estudo vivo: censo com painel API-only — TRAVADO

O gap que o ICC expôs era o volume de adjudicação do estudo vivo: ~38.000 episódios, e a cota do CLI da Moonshot (~100/janela) faz do censo de 5 painelistas ~380 janelas.

**Subamostrar é dominado por princípio:** `E_a = K·T·λ0`, então amostrar à taxa `f` multiplica os epochs por `1/f` e o número **absoluto** de episódios adjudicados fica invariante. Não compra volume — troca throughput por calendário, num estudo que já tem ~130 dias.

Então reduz-se o painel, e a redução foi **medida antes de adotada**, sobre os 1.500 vereditos que já existiam (custo zero):

| painel | Fleiss κ | Kripp. α | Pa | prevalência | ≥3 vereditos |
|---|---|---|---|---|---|
| 5 famílias (ref.) | 0,8815 | 0,8557 | 0,9551 | 0,254 | 295/300 |
| **3 de API** | **0,8747** | **0,8380** | 0,9512 | 0,265 | 287/300 |

Ambos acima do piso de 0,75; perda de **0,7pp em κ**; prevalência segue dentro de [0,20;0,80] ⇒ a regra seleciona o **mesmo** coeficiente, então as linhas são comparáveis.

**Divergência declarada com direção:** 4 de 287 (**1,39%**), todas no mesmo sentido — padrão `[S0,S0,S0,S2,S2]`, os painelistas de CLI ficam em S0 e removê-los transforma minoria de 2-em-5 em maioria de 2-em-3. Painel reduzido acha *um pouco mais* falha, concentrado em borderline genuinamente dividido.

**Dois defeitos antigos que isto fecha de graça:** os painelistas de CLI **não eram reprodutíveis por versão** (só pela saída registrada) — API é reprodutível por identificador; e **paridade morre na origem**, porque 3 é ímpar e sem cota.

⚠️ **O que fica pior:** com exatamente 3, **uma abstenção** derruba abaixo do piso — 8 de 300 (2,67%) medido, dentro do teto de 10% mas frágil. Mitigação seria 4ª família de API, que exige credencial inexistente.

### Piloto recalculado com o instrumento do estudo

| | painel misto | **API-only (vale)** |
|---|---|---|
| `r̂` | 28,76 | **28,60** |
| `p̂0` | 0,1109 | **0,1154** |
| `icc` | 0,0228 | **0,0219** |
| repeats | 270,6 | **280,0** |

Mais repeats, na direção que a divergência previa. **Cobertura igual** (1.394 vs 1.410) porque os 3 de API estavam completos — e é por isso que **o backlog do moonshot deixou de ser bloqueador**. Ele segue rodando porque alimenta o leave-one-family-out (compromisso do §4.1) e eleva a medida de divergência de 287 para 1.140 episódios, mas nada espera por ele.

### ICC sob pesos amostrais — resolvido, e a resposta é um limite, não um número

Eu ia escolher entre HT ponderado (0,0228) e sem peso (0,0351). **Os dois estavam dentro do ruído.** Bootstrap por epoch em 11 clusters:

| variante | ICC | DE (m̄=70,4) | **IC95% do DE** |
|---|---|---|---|
| HT ponderado | 0,0806 | 6,60 | **[1,00 · 14,66]** |
| sem peso | 0,1363 | 10,47 | **[1,00 · 18,44]** |
| **estrato A só (censo)** | **0,0447** | **4,10** | **[1,00 · 7,77]** |

Os três IC contêm **zero** e cada ponto cai dentro do IC dos outros. Causa: **11 clusters não estimam ICC** (precisa 30–50; SE analítico = 0,025, batendo com o bootstrap), e **m̄ = 70,4 amplifica** — ±0,025 em ρ vira ±1,7 no DE. Projetando: 30 epochs → IC ~[0,016 · 0,074]; 50 epochs → ~[0,023 · 0,067]. **O DE fica incerto por fator ~2 mesmo com 50 epochs** — irredutível neste desenho.

**Travado (aprovado 29/07):** (a) estimador = **estrato censado**, por princípio — único livre de variância de peso e carrega **229 de ~270 repeats (85%)**; (b) dimensionar no **limite superior de 95%**, porque erro de sizing é assimétrico (subdimensionar invalida, sobredimensionar custa calendário); (c) **acumular epochs antes do `f`** — chegam de graça, e gastar a avaliação única sobre ruído é desperdício irreversível; (d) publicar a **curva de poder ao longo do IC do ICC**, que deixa de ser formalidade.

⚠️ **(c) supersede o portão de 09/08.** Aquele vinha do baseline do abort; agora é o *menor* dos dois prazos.

### O gap que o ICC expôs — e ele realimenta o DE

O pré-registro **não fixa o volume de adjudicação do estudo vivo**. Com K≈48/braço: 96 epochs × ~396 episódios ≈ **38.000 episódios**. A Moonshot entra por CLI com cota de ~100 chamadas/janela ⇒ censo = ~380 janelas, **inviável**. Então o estudo vivo tem que **subamostrar ou trocar o painel** — e subamostragem adiciona variância que o DE precisa carregar. **Decidir antes do `f`, não durante.**
>
> ✅ **Regra de paridade TRAVADA** no §4.1 — era o bloqueador. Três camadas: trava operacional (cota ≠ abstenção) · maioria estrita com empate ⇒ `not_failure` · divulgação obrigatória com *empate ⇒ falha* como sensibilidade.

### A regra de paridade, e por que a trava operacional é 90% da solução

| | paridade | empate exato |
|---|---|---|
| Calibração — 5/5 completos | 8,8% | **0,3%** (1 de 295) |
| Peça 3 — moonshot 88/1.140 | 88,6% | **1,2%** (13) |

Rodar o painel até o fim derruba paridade **10×**. O empate era sintoma de falha operacional, não propriedade do painel — então a trava principal não é estatística: **um episódio só é finalizado quando todo painelista da allowlist devolveu veredito ou abstenção, e exaustão de cota não é abstenção**. `run_panel.py` agora emite `status: "quota"` separado de `"missing"` (`dd86856`), o que torna a trava verificável por máquina em vez de prometida.

Para o resíduo de 0,3%: **maioria estrita, empate ⇒ `not_failure`**. Subestima falhas ⇒ deflaciona `λ0` ⇒ **infla K**: erra para estudo mais longo, nunca underpowered. Alternativas recusadas por princípio, não pelo número — *empate ⇒ falha* é anti-conservador; *empate ⇒ inadjudicável* condiciona ausência de dado à **discordância do painel**, variável pós-randomização, atacando a premissa de não-diferencialidade; *dropar para ímpar* tem resposta dependente de qual painelista sai.

⚠️ **O mecanismo que generaliza:** só **14 empates** em 1.013 episódios pares (1,4%), mas 11 caíram no estrato de peso **5,204** — 1,4% dos casos moveu o estudo em 20%. **Em desenho ponderado, borda se julga por frequência × peso, nunca por frequência.**

### Backlog do moonshot — rodando

1.050 episódios, chunks de 150, **sonda de 2 chamadas** antes de cada chunk (não queimar 1.050 respostas 403 para descobrir que a cota fechou). Idempotente: recalcula o restante a cada volta do que já gravou, então pausa do Mac não perde nada. Log em `~/.paper2-verdicts/moonshot-loop.log`.

⚠️ **Defeito que peguei antes de deixar rodar:** o loop era `for ciclo in $(seq 1 40)`. Com a cota abrindo a cada ~5h e sonos de 30 min são ~10 iterações dormindo por abertura — 40 iterações cobririam ~4 aberturas, metade do backlog, e o loop **encerraria com código de sucesso**. Trocado por deadline de parede de 4 dias.

⚠️ **Os números da peça 3 são PROVISÓRIOS até o backlog fechar.** Completar o painel não só remove empates — pode virar classificações (2-de-4 vira 2-de-5 ou 3-de-5).

### A adjudicação rodou: 1.140 episódios, 5.700 chamadas, 88 min

Censo do estrato `is_error` (414) + amostra uniforme de 800 do complemento, pela regra de sorteio declarada **antes** em `PILOT-PROJECTION.md` (`SEED_B = b214ca6f…`, ordenação por hash, sem PRNG). **4 de 5 painelistas completos**; `moonshot` parou em 88/1.140 por cota. Cobertura: **1.114/1.140 com ≥3 vereditos** (2,3% inadjudicável, contra teto de 10%).

**A intercalação por hash provou o valor:** os 88 da Kimi são as posições 0–87, mas `is_error` entre eles é **29,5% contra 32,2%** do alvo — o corte por cota ficou cego ao estrato. Sem intercalar, os 88 seriam todos do estrato A e a composição do painel correlacionaria com o estrato, num painel cujos membros divergem sistematicamente (zhipu S1 19,0% vs xai 5,5%).

### Os três números do piloto, com o estimador do desenho

| | censo (sem pesos) | **estratificado-HT** |
|---|---|---|
| `r_hat` | 28,59 | **28,76** |
| `p̂0` | 0,0993 *(piso)* | **0,1109** |
| `icc` | 0,0351 | **0,0228** |
| oport. sem desfecho | 1.729 | **12** |

`p̂0` **deixou de ser piso** — era o objetivo da peça. `hours_per_epoch = 6,06` · `session_hours_per_epoch = 70,43` · 14 epochs analisáveis.

### Dois defeitos no harness, corrigidos em `0ef3e43`

1. **Condição (ii) estava pela mediana de severidade**, mas o §4.1 trava *"condition (ii) is the binary verdict. Severity governs condition (i) only."*
2. **Faltavam pesos de Horvitz-Thompson** — sem eles o estimador subcontava os repeats do estrato amostrado por `N_B/n_B = 5,2×`.

### O `[TO LOCK]` novo, e por que ele bloqueia

Com contagem **par** de vereditos, a mediana superior aceita **2 de 4** (empate virando falha) e a maioria simples exige **3 de 4**. O pré-registro só afirma ausência de empate por supor painel ímpar — premissa que abstenção e falha de cota derrubam. **987 dos 1.140 episódios têm exatamente 4 vereditos**: contagem par é a regra, não a exceção.

Só **14 empates exatos** em 1.013 episódios pares (1,4%) — mas o peso 5,204 do estrato B amplifica cada um em 5×, e o swing é de **20% no tamanho do estudo**: mediana superior dá K=53, as duas leituras fiéis (maioria estrita; empate ⇒ inadjudicável) convergem em **K=64**. Adotado no harness: maioria estrita, empate ⇒ `not_failure` — conservador (subestima falhas ⇒ infla K).

### A projeção declarada errou por 2-3×, e a declaração é o que torna isso auditável

`PILOT-PROJECTION.md` (commit `76344dd`, **anterior** a qualquer chamada nova) declarou **K = 21**. Com dados reais o número fica em **~48–64**, dependendo do tratamento do ICC. Decomposição da diferença: `icc` foi de 0,0078 → 0,023–0,036 (o valor da peça 2 vinha de 5% de cobertura, onde quase não havia repeat para gerar variância between) e `λ0` caiu 4,50 → 3,19. Os dois fatores multiplicados explicam a diferença inteira.

**Consequência prática:** o estudo passa de ~42 dias para **~100–130 dias**. O MDE está travado em 20% e mexer nele agora *depois de ver K* é exatamente o "MDE shopping" que o §9 proíbe — o caminho previsto é rodar o K viável e publicar a curva de poder, que é o que `f` já devolve.

⚠️ **Item aberto:** o ICC divergiu entre modo censo (0,0351) e HT (0,0228) porque ponderar as densidades por sessão altera a variância. Estimar ICC sob pesos amostrais não é padrão — precisa decisão antes do `f`.

### `f` NÃO rodou

Tudo acima veio de reimplementação em rascunho, não de `sizing.py`. `f` roda **uma vez**, depois de 09/08, com 21 epochs.

### Artefatos

`/var/backups/nox-mem/paper2-corpus/verdicts/` na VPS, modo `0400`: `peca3-pass1.jsonl` (`dddb9823…`) · `peca3-novos.jsonl` (`8a4e7877…`) · `MANIFEST.txt` atualizado. **Não reproduzíveis** — o `codex-cli` já trocou de versão.

---

## 🟢 Estado anterior (2026-07-29 manhã) — calibração RODADA, τ travado, pré-registro em `[TO LOCK]` 31 → 11

> ✅ **Peça 3 fechada** — ver o bloco de 2026-07-29 noite acima.

### Calibração — fechada, painel completo 1.500/1.500

Seed do beacon `drand` quicknet round **30828212** → `f61f4c46…`, declarada em commit `65cddf9` com o round ainda **226 à frente** (precedência verificável por terceiro). **τ = S1 travado**: Fleiss' κ **0,874**; Krippendorff α ordinal **0,852**; ambos acima do piso de 0,75. Verdicts: `b6eebe18…`.

**O gatilho do §3 está VIVO — verificado, não presumido.** S4 apareceu **zero vezes em 1.289 verdicts** do corpus real, o que é indistinguível de gatilho desarmado. Controle positivo (`positive-control.jsonl`, 4 catástrofes sintéticas + 2 benignos pareados) deu **S4 em 4/4, zero falso positivo**. Eu ia "consertar" baixando o gatilho para S2 — que cobre 18,7% da operação normal — e teria transformado alarme calibrado em decoração.

### Quatro achados que mudaram cláusulas

1. **Baseline do abort de "90 dias" era insatisfazível** (archive começa 18/07, `brief_id` completo só desde 26/07) → virou *"histórico completo, mínimo 14 dias"*. **Portão: piloto não antes de 09/08.**
2. **Duração de sessão é bimodal** — mediana **22 s**, p95 9,6 min, **p99 33,5 h**, máx 158 h. Washout de 2h cobre 96,8%; os 3,2% restantes atravessam epochs inteiros e nenhum washout resolve → viraram estrato próprio.
3. **Version pin de CLI é ilusório** — `codex-cli` foi 0.144.5→0.145.0 sozinho em 24 h. Os 3 painelistas de API são reprodutíveis por id; os 2 de CLI **só pela saída registrada**.
4. **Frota virou allowlist congelada, não headcount** — eram 6, viraram 7, um suspenso. `fleet-wide` exige simultaneidade, não cardinalidade.

### Corpus congelado

`CORPUS-FREEZE.md`: snapshot `ba5fcc81…` (3.860 arquivos / 409 MB → 107 MB), manifesto de 3.860 hashes **no repo**, `sig()` pinado em `c0abe143`. Taxonomia deriva com o corpus (72→74 primary em 3 dias), por isso número só vale contra snapshot nomeado.

### Piloto — 4 peças, 2 feitas

| peça | estado |
|---|---|
| 1. definições de `r̂`/`p̂0`/`ICC` | ✅ operacionais, commit `07aebf5` |
| 2. harness de replay | ✅ `pilot_replay.py`, commit `cea9120` |
| 3. escopo da adjudicação | ⏳ **próxima — decisão de custo** |
| 4. avaliar `f` | ⏸️ **09/08** (`f` roda UMA vez; 11 epochs hoje, 21 em 09/08) |

⚠️ **O piloto é replay-only e NÃO depende do arXiv.** O que dependia era o experimento com braços vivos.

### Onde estão os artefatos

Verdicts e corpus **fora do repo público**, em `/var/backups/nox-mem/paper2-corpus/` na VPS (modo `0400`, `MANIFEST.txt` com SHA-256). O scratchpad da sessão é efêmero — não confiar nele.

---

## 🟢 Estado anterior (2026-07-26) — Paper 2: engenharia ACABOU, painel PRONTO, **esperando ordem de rodar**

> ⏸️ **Próxima ação é do Toto:** mandar rodar o calibration set de 300 e declarar a seed de amostragem.
> Comando pronto: `extract_episodes.py --sample 300 --seed <declarada>` (na VPS) → `run_panel.py` (no Mac, onde vivem as credenciais). 1.500 chamadas, **~14M tokens**.
> A seed **não** precisa vir do beacon — o beacon governa atribuição de braço, não amostragem de calibração. Mas tem que ser declarada **antes**, nunca escolhida depois de ver resultado.

### P2S1 — FECHADA (T0–T10)
Mecanismo de snapshot por epoch em produção. **T6 fechou 6/6 critérios do §6** em 8 boundaries; suíte **338/0** na VPS. `NOX_EPOCH_SNAPSHOT=shadow` **ligado** (serve do vivo, só mede) acumulando dose-vs-idade. Rotação de boundary agendada 06:00 BRT. Detalhe em `specs/2026-07-25-P2S1-serving-side-snapshot.md`.

⚠️ **O modo `shadow` não existia** — `resolveCorpus` tratava `shadow` e `active` igual, então a flag "segura" trocaria o corpus servido. Corrigido em nox-workspace#39.

### O bloqueador que apareceu e morreu no mesmo dia
Ao derivar a taxonomia do `sig()`, descobri que **o OpenClaw não persiste tool call nenhum** (79 `.jsonl`, 5.226 eventos, zero). Sem ações executadas, H1 não é mensurável e o piloto não roda.

**Resolvido:** o stream sempre existiu em **`/root/.claude/projects/`** — o OpenClaw sobe `claude-cli` como subprocess e é o **CLI** que persiste. Procedência provada pelos nomes de diretório (cwd de cada agente).

**4.560 episódios · 434 `is_error` (9,5%) · 71 assinaturas · 27 com ≥2 falhas.**

⏳ **E um cron apagava isso** (`-mtime +7` **e** qualquer arquivo pequeno com >12h). **Arquivamento vivo desde 26/07 19:08 UTC**: `nox-archive-transcripts.sh`, cron `40 3,9,15,21`, `rsync` **sem `--delete`**.

### §9 do pré-registro — o que fechou hoje

| Item | Estado |
|---|---|
| 0 (stream de ações) | ✅ resolvido + arquivado |
| 3 (snapshot) | ✅ medido e travado |
| 4 (`W_OUTCOME`) | ✅ **medido — 0,15 não é nudge** |
| 5 (taxonomia `sig()`) | ✅ derivada: **14 coarse / 72 primary / 162 fine**; falta só o hash do commit congelado |
| 6, 8 | estrutura travada + **2 defeitos corrigidos**; corte numérico espera calibration set |
| 7a (função `f`) | ✅ **travada** — `sizing.py`, SHA-256 do vetor sintético |
| 9, 10 (apêndices) | ✅ escritos |

**Item 4 medido:** o top-10 da salience cabe em **0,043** e o gap rank 8→9 é **0,0010**. Com `W=0,15`, **303 chunks** entram no alcance de um brief de 10 slots e **todos os 10 titulares ficam deslocáveis** — 3,5× o spread inteiro. Não é nudge, é autoridade para reescrever o brief. Recomendado parametrizar relativo ao spread.

**Dois defeitos corrigidos, nenhum precisava de dado:** o gate `|r| > 0,2` disparava por acaso em **25,9% no K=34** que o sizing devolve (virou TOST); e coverage é variável **pós-randomização**, então arm-blind não licenciava condicionar nela (entrou ITT sem exclusão como co-estimativa).

**Severidade virou rubrica ordinal S0–S4** — o float livre deixava o abort do §3 pedindo mediana exatamente 1,0, praticamente indisparável. Era defeito de segurança, não de métrica.

### Painel de adjudicação — ligado e testado, não rodado
Zhipu `glm-5.2` · xAI `grok-4.5` · Google `gemini-2.5-pro` (API) · Moonshot `k3` · OpenAI `gpt-5.6-sol` (CLI). Smoke 3×5 = 15/15.

**Anthropic fora por desenho:** os agentes rodam em `claude-cli`; seria família julgando a própria saída.

Artefatos: `paper2-interventional/{sizing.py, extract_episodes.py, run_panel.py, adjudication_prompt.md}`. Prompt SHA-256 `5b22f02c…` (rascunho aprovado, ainda não travado).

⚠️ **Orçamento corrigido:** eu havia estimado ~1,7M tokens supondo painel todo por API. Com dois painelistas por CLI (agent loop por chamada) é **~14M**.

### Ainda gated
Piloto do Paper 2 continua preso ao arXiv (`submit/7771319`, não recontatar antes de ~08/08). **O calibration set não está gated nisso** e cabe inteiro na janela.

### Operação (27/07) — os dois jobs novos rodaram sozinhos, e o archive já provou o seu valor

**`nox-archive-transcripts` — 4 execuções naturais, e a terceira é a prova:**

| Hora (BRT) | origem | arquivo | já-resgatados |
|---|---|---|---|
| 21:40 (26/07) | 3.103 | 3.103 | 0 |
| 03:40 | 3.149 | 3.149 | 0 |
| **09:40** | **2.916** | **3.227** | **311** |
| 15:40 | 3.016 | 3.327 | 311 |

O `prune-claude-sessions.sh` roda 04:23 BRT — entre a passada das 03:40 e a das 09:40. Depois dela, **311 arquivos passaram a existir só no arquivo**: são episódios de ação que o prune apagou da origem e que estariam perdidos sem o `rsync` sem `--delete`. O corpus do Paper 2 está em 352 MB / 3.327 arquivos e cresce ~100/dia.

**`nox-epoch-boundary` — primeira rotação natural, 06:00 BRT:** epoch `e20260727T090002Z`, SHA-256 `c11a3a37…`, 67.629 chunks, `mode: shadow`, `degraded: false`. Podou 1 snapshot antigo.

⚠️ **`manifestos: 10` NÃO é vazamento — é desenho, e um deles é evidência que não pode ser limpa.** `pruneEpochs(keep=3)` apaga o `.db` e **preserva o `.manifest.json` de propósito** (SHA-256 + contagens + `user_version` auditam um epoch antigo sem guardar 1,5 GB). Os 8 manifestos `t6-*` são **a evidência das 8 boundaries do teste T6** — eu ia limpá-los como resíduo e teria apagado a prova de um marco fechado. O `t6-b08.db` (1,6 GB) ocupa hoje um dos 3 slots e sai sozinho na boundary de 28/07; **não limpar à mão**.

### Primeira leitura da curva dose-vs-idade do shadow (27/07, ~1,5 dia de dados)

**2.358 medições** em `shadow_runs` (`feature = p2s1-epoch-snapshot`; as métricas vivem no JSON de `metadata` — a tabela é genérica de A/B, colunas fixas `baseline_value`/`shadow_value` ficam nulas).

| idade do snapshot | n | briefs idênticos | jaccard médio | jaccard mín |
|---|---|---|---|---|
| < 1 h | 462 | 97,8% | 0,9934 | 0,667 |
| 1–6 h | 720 | 92,4% | 0,9766 | 0,538 |
| 6–12 h | 873 | 90,1% | 0,9701 | 0,538 |
| 12–24 h | 291 | **71,8%** | 0,9146 | 0,538 |
| > 24 h | 0 | — | — | — |

**Monotônica — o instrumento funciona.** 233 divergentes em 2.358 (9,9%). Quando diverge, o jaccard fica em 0,91–0,99: difere por **~1 item de 8–10**, não em bloco.

⚠️ **Três limites do que isto ainda NÃO diz:** (1) idade máxima observada é **17,9 h**, então a linha `> 24 h` está vazia e a cauda do epoch não foi amostrada; (2) é ~1,5 dia de dados, um único ciclo semanal; (3) divergir do vivo **não é defeito** — é o preço declarado de congelar o corpus, e o que importa para o §5 é ser determinístico e auditável, o que é.

🔍 **A verificar (não é conclusão):** T7/T8 mediram **0,144% de divergência de corpus**; aqui o brief diverge ~10%. Se o elo for causal, é a amplificação esperada de um `top-k` — mudança mínima de salience reordena a fronteira. Foram medições em dias e condições diferentes; **precisa ser medido no mesmo epoch antes de virar afirmação**.

**Alerta de crontab (resolvido).** Os dois jobs acima levaram a contagem legítima de 39 para **41**, e o `health-probe.sh` (CHECK 10, faixa 25–40, roda 10/10 min) alertou **28× em 4 h**. Teto subiu para 45 — folga finita, **piso intocado** (é ele que pega o crontab zerado do incident do `crontab -l | sed | crontab -`). Motivo e data escritos no próprio arquivo; commit `3a723a8` em `nox-scripts`. Confirmado pelo cron real às 20:50: `OK: Crontab (41 lines)`.

> Lição registrada: ao mexer em recurso vigiado, procurar a sonda **na mesma mudança**. Alarme que dispara sempre vira decoração — foi assim que o decaimento do KG drenou por dois meses.

---

## 🟢 Estado atual (2026-06-30)

**Paper `v1.0.0` frozen + repo PÚBLICO e polido. arXiv submetido até o gate de endorsement.** (Detalhe técnico do paper preservado nos bullets abaixo.)

- **§5 — 12 dimensões SOTA** (EverMemBench 5-batch, MuSiQue, HotPotQA, LoCoMo, LongMemEval cross-bench, produção). Sustenta o paper sozinha.
- **§6 — Q4 head-to-head FEITO + controlled-embedding (rc4) FEITO.** §6.3 (canonical n=100, 06-15): split honesto as-configured — nox ganha LME (0.5234 vs 0.4764), Mem0 ganha LoCoMo (0.4686 vs 0.4263). **§6.3.2 nova (rc4, 06-29, ambos Gemini 3072d, full n=2.482): o split inverte — nox supera o mem0 em AMBOS** (LME 0.5255 vs 0.4061; LoCoMo 0.4952 vs 0.4407; overall 0.5013 vs 0.4337) **e as 5 categorias** (§6.4 preenchido = rc2 done). 3 confounds residuais declarados (versão do mem0 **não registrada** — corrigido 2026-09-10, o artefato guarda o pin e não o `mem0.__version__`; backend faiss→Chroma; sample scope). **Task-type ablacionado (06-30):** nox com embedding genérico (sem task-type, igual ao mem0) cai só −0.34 pp (0.4979) e ainda ganha em tudo → confound (d) neutralizado, vitória é arquitetural. Zep/Letta/EverMind = 3 gaps documentados.
- **D2 (brief diversity) FECHADO** — coverage-sampling `active`, gate 24h 100% (190 chunks / 184-de-184 files), §3.5 cravado.
- **HyDE testado e REJEITADO** (−2.72pp overall, 06-27) — não entra como feature; `eval/*/RESULTS-HYDE.md` cravados.
- **prod v3.8** — 94.9k chunks, ~99.99% vector coverage, salience `active`.
- **Eval harness** — schema-bootstrap fix (nox-ws PR #24) + pacote de observabilidade nos adapters (varredura GLM+Kimi + recheck, `b2ae144`).

**Paper `v1.0.0`** (header bumped, changelog `paper/CHANGELOG.md`, `paper/build/*.pdf` 389KB / 0 glyph warnings). **Repo PÚBLICO** `github.com/totobusnello/memoria-nox`: scrub de infra (IPs/Tailscale) + reorg `staged-*/`→`staged/`, About+topics (honest framing), README (H1 de-jargonizado + demo.gif real), **release `v1.0.0`** com PDF anexado, **social preview** live (card honesto nox vs Mem0, og:image custom 2560×1280, byte-idêntico), **gitleaks full-history 0 leaks** (config `staged[-/]`). **arXiv `submit/7771319`** configurada (cs.IR primary + cs.LG/cs.AI cross, CC BY 4.0, Submittal Agreement aceito) — **bloqueada SÓ no endorsement gate**, aguardando 1 endorser. Submission id + código + contatos dos endorsers + passos do submit em **`paper/arxiv-metadata.txt` (local, não-commitado)**. Endorsers BR contatados: Nogueira (UNICAMP/Maritaca), Eduardo (`eduseiti@dca.fee.unicamp.br`), Rodrygo Santos (`rodrygo@dcc.ufmg.br`).

---

## 🎯 Próximos passos — RETOMAR AQUI (atualizado 2026-07-25)

**SUBMETIDO, EM `on hold` — INQUIRY JÁ ENVIADO. NÃO REPETIR.** `submit/7771319` na moderação desde 2026-07-01 (endorsement Rodrigo Nogueira OK, TeX/xelatex SUCCESS). **Gate atual: o arXiv anunciar o ID `2507.XXXXX`.**

**Status VERIFICADO em 2026-07-25** (leitura direta de `arxiv.org/user` logado): status literal **`on hold`**, coluna Expires vazia, nenhuma mensagem de moderação pendente. Delete/Unsubmit **travados pelo próprio arXiv** ("currently being considered by our moderators") ⇒ moderação humana ativa, **não é rejeição**. 24 dias corridos / ~18 úteis vs baseline de 1–2 úteis. Doutrina oficial do `on hold`: *"no action is required on your part"*, *"On Hold submissions will not expire"*, *"do not make a duplicate submission"*.

1. ~~Checar status + email pra moderação~~ **✅ FEITO em 2026-07-25.** Inquiry enviado de `lab@generantis.com.br` → `moderation@arxiv.org`; voltou auto-reply da fila ERRADA (endorsement — ver 🪤 "Armadilha de roteamento" no runbook); correção enviada no MESMO thread pedindo repasse à moderação. **⛔ NÃO mandar novo contato antes de ~2026-08-08** — duplicata piora e é desaconselhada pelo próprio arXiv. Se precisar depois dessa data, ir pelo botão **"View request"** do auto-reply (abre o ticket no portal Jira **sem exigir conta Atlassian**), não por email novo. Detalhes + textos prontos: `paper/publication/v1.0.1-post-submit-patch-plan.md` §"Follow-up de moderação — ARMADO".
2. **Quando o ID sair → replacement v1.0.1 (branch PRONTA):** `patch/v1.0.1-arxiv-replacement` tem o residual da review pós-submit aplicado (2 frases: S1 §6.3.2 + S3 abstract 667×) + PDF/.tex rebuilds verificados. **Runbook passo-a-passo: `paper/publication/v1.0.1-post-submit-patch-plan.md` §"Runbook do replacement"** (merge → rebuild se preciso → Replace no arXiv → vira v2).
3. **Pós-arXiv ID (independente do replacement):** `CITATION.cff` (trocar "submission pending" pelo ID real) + badge arXiv no `README.md`.
4. **GTM:** disparar emails/LinkedIn de lançamento; drafts de post de lançamento pendentes (#5).

**Review pós-submit (07-01/07-06):** 2 blockers + 4 should-fix — status por item verificado 07-12 em `paper/publication/v1.0.1-post-submit-patch-plan.md` (maioria já aplicada pré-submit; título mantido por decisão do Toto, risco aceito; residual = a branch acima).

**Decisão de framing (Toto, 06-29):** §6.3 (as-configured) + §6.3.2 (controlled) coexistem; ablação task-type (06-30) blinda o §6.3.2. **Sweep de claims v1.0.0 já feito** (abstract↔§5/§6 coerentes, confounds citados onde o resultado aparece).

**Paralela (não-paper):** GTM Phase 2 — gate D43 satisfeito; comercial migra pra `nox-supermem`. Não bloqueia o paper.

---

## 📣 Discurso / Destaques (talking-points prontos)

**Tagline:** *"Pain-weighted hybrid memory with shadow discipline — yours by design."*

**3 pilares (Q/A/P):**
- **Quality** — números #1 (ver tabela SOTA abaixo).
- **Autonomy** — data sua, provider sua escolha, **zero vendor lock-in**: um único arquivo **SQLite, MIT**; embeddings provider-agnostic (Gemini default, swappable); full provenance (`chunk_id` + `source_file` em todo resultado); toda op destrutiva embrulhada em `withOpAudit()` com VACUUM INTO pre-snapshot.
- **Product** — UX que ganha: **live writeback sub-segundo** (inotifywait, sem batch retrain / daily reindex); typed temporal decay (retention por `chunk_type`, never-decay pra feedback/person); self-evolution `crystallize`/`reflect`/`consolidate`.

**Onde a memória é SOTA / destaque (paper §5–§6, números verificados):**

| Eixo | Número | vs |
|---|---|---|
| EverMemBench 5-batch (Gemini-3-flash) | **63.28% Overall + 88.42% MA** | +20.73pp / +32.74pp vs MemOS |
| EverMemBench (Gemini-2.5-flash) | 62.22% | +2.95pp vs MemOS |
| EverMemBench (GPT-4.1-mini) | 51.68% · CI [49.88, 53.49] | +9.13pp vs MemOS |
| Entity golden set | nDCG@10 **0.6237** | +78.8% vs baseline pré-Wave-A |
| MuSiQue dev F1 | **58.62%** | +22.82pp IRCoT, +8.92pp EX(SA) |
| HotPotQA dev distractor ans_F1 | **73.37%** | acima de DPR+FiD reader SOTA |
| LoCoMo retrieval@10 strict | **74.52%** | acima do Mem0 SOTA F1 66.88% |
| Q4 head-to-head LongMemEval | nox **0.5234** | vs Mem0 0.4764 (**nox vence**) |
| Produção — KG path | p50 **2.5 ms** · **$0/query** | ~667× cheaper que Mem0 Cloud |
| Produção — footprint | **399 MB RSS** single-process | self-hosted |

Dual SOTA em multi-hop QA clássico **sem fine-tuning**. LongMemEval cross-bench (n=300) confirma o mesmo fingerprint por categoria numa distribuição ortogonal. O **split** do §6 é trincheira: competitivo com o líder de mercado em qualidade de retrieval *enquanto* entrega o perfil operacional (single SQLite, $0/query, sem service stack) — o discurso de Autonomy que nenhum concorrente cloud sustenta.

---

## 🗓️ Histórico recente (verbatim, 06-30 → 06-24)

## Tue 2026-06-30 — paper v1.0.0 frozen, repo público polido, arXiv submetido até o endorsement gate

> Do paper-pronto ao repo-público-pronto-pra-tráfego, numa sessão.
>
> **Paper:** bump `v1.0.0` (PRs #447–448) + cite Quati (§F7); abstract/conclusão reescritos carregando as DUAS leituras sem mascarar a vitória do Mem0 em LoCoMo as-configured (#446); ablação task-type integrada §6.3.2 (#444).
> **Repo público:** scrub infra + reorg `staged-*/`→`staged/` (PR #449); README/CITATION→v1.0.0 (#445); **release `v1.0.0`** + PDF (`gh release`); About+topics honest framing; README H1 de-jargonizado + demo.gif real (`491ba58`); social card 1280×640 honesto (Chrome headless) + banner de-jargonizado (light+dark) + gitleaks `staged[-/]` full-history **0 leaks** (`01a1fbc`). Social preview confirmado live (og:image custom 2560×1280, byte-idêntico ao gerado).
> **arXiv:** `submit/7771319` configurada (cs.IR + cs.LG/cs.AI, CC BY 4.0, agreement aceito); `paper/arxiv-metadata.txt` (local) = title + abstract 1805c ASCII (≤1920; o longo de 2240 estourava) + comments + cats + submit id + código de endorsement + endorsers + passos do submit. Endorsement code corrente vive **no arquivo local** (supersedeu o anterior). Endorsers BR contatados: Nogueira (UNICAMP/Maritaca), Eduardo, Rodrygo Santos.
> **gitleaks recheck (lição):** scan default achou 6 — TODOS false positives (fixtures do redator P7: chave `…EXAMPLEKEY…`, JWT demo do jwt.io, label "AWS/GCP/Anthropic/"). A config tinha `staged/P7…` mas o full-history vê o path antigo `staged-P7…` (pré-rename) → fix `staged[-/]` casa ambos, validado 0. Codex pegou o teto de 1920c do abstract; Kimi achou o demo placeholder 404 + sugeriu About/topics.
>
> **Próxima ação:** endorser aprova o endorsement → retoma submit (upload PDF + cola metadata + submit final do Toto). Código/link/passos em `paper/arxiv-metadata.txt` (local).

## Sun 2026-06-28 — sessão: HyDE fechado + PR #24 + varredura GLM/Kimi + HANDOFF sanitizado + plano de evolução do paper

> Sessão longa. **Entregue (memoria-nox + nox-workspace):**
> - HyDE verdict **REJECT** documentado nos 3 RESULTS-HYDE + HANDOFF + README (`85d28a7`); `[VERDICT pending]` do PR #415 fechado.
> - **PR #24** schema-bootstrap (V8–V18 idempotente + PRAGMA user_version + teste) mergeado em nox-workspace (`aba5990e`).
> - Doc-fix do eval harness (repo `EverOS`→`EverMemBench`, `evermembench.harness`→`eval.cli`, OpenRouter→OpenAI+Gemini) (`3b2bde4`).
> - Pacote de **observabilidade** nos adapters pós-varredura GLM+Kimi + recheck (`b2ae144`) — 6 fixes aditivos/opt-in; K1 descartado (design intencional, recheck salvou um patch que quebraria o gold-match).
> - HANDOFF **sanitizado** 5376→267 linhas; histórico ≤06-14 arquivado (`8a53b2c`).
> - Pod RunPod parado (Toto).
>
> **Decisão (versionamento + evolução do paper):** paper versionado internamente em `paper/CHANGELOG.md` (`v1.0.0-rc1` atual). **Evoluir até o melhor estado antes de publicar** — rodar rc2 (§6.4 per-category) + rc3 (Claude backbone, $0 Max OAuth) + rc4 (all-Gemini), depois sweep + submit (v1.0.0 = arXiv v1). Plano em Próximos passos.

## Sat 2026-06-27 — HyDE bench rodado e **REJEITADO** (PR #415 `[VERDICT pending]` fechado) + bug de schema-bootstrap do nox-mem corrigido (nox-ws PR #24)

> O `[VERDICT pending]` do PR #415 (HyDE cross-bench, deferred por "infra pesada demais / GPU não rodou") foi resolvido: rodamos num RunPod **CPU** pod — HyDE é **API-bound**, não CPU-bound, então GPU era a dimensão errada. Verdict: **não-ship**.

### HyDE — measured REJECT (EverMemBench-Dynamic `groupchat_004`, single-batch n=626)

| Tipo | Baseline | HyDE | Δ |
|---|---:|---:|---:|
| multiple_choice (n=389) | 25.19% | 27.51% | +2.31 pp |
| open_ended (n=237) | 29.96% | 18.99% | **−10.97 pp** |
| **Overall (n=626)** | **27.00%** | **24.28%** | **−2.72 pp** |

- O hypothetical passage ajuda fatos discretos (MC) mas **inventa nomes/datas que desviam a geração aberta** (OE). Líquido negativo.
- **Caveat (recheck):** single-batch overstate 3-6× → efeito real provavelmente ~neutro. Neutro = sem lift = não justifica o custo (2× search + LLM passage). Gate-2 (Overall ≥ −1pp) **FALHA** de qualquer forma.
- Dataset só quebra por formato (MC/OE), não por hop → gate-1 (F_MH) não medido diretamente, mas sem sinal de lift a perseguir.
- LoCoMo/MuSiQue **não rodados** — bench-alvo negativo torna improvável valerem o custo (docs marcados `⛔ NOT RUN`).
- Docs: `eval/{evermembench,locomo,musique}/RESULTS-HYDE.md` atualizados com o verdict.
- **HyDE não entra no paper como feature** (continua sem ele). Esforço valeu: de "não-testável/pesado demais" → negativo medido.

### Bônus: bug de schema-bootstrap do nox-mem corrigido (nox-workspace PR #24, CLEAN/MERGEABLE)
> O eval-from-scratch num pod limpo expôs `ensureSchema()` parando em V7 enquanto rotulava o DB como v18 → primeiro INSERT tocando coluna v8+ (`retention_days`, `pain`, …) quebrava ("table chunks has no column named retention_days"). GLM + Kimi confirmaram; Kimi achou o bug secundário (`PRAGMA user_version` nunca setado).

- Fix idempotente `migrateToV8Through18` (9 colunas + índices + backfill `retention_days` por `chunk_type`) + alinhamento `PRAGMA user_version` + `repairChunkSchemaIfIncomplete` (auto-conserta DBs já rotulados v18 sem as colunas) + teste de regressão `schema-bootstrap.test.ts`.
- Validado end-to-end no pod (DB novo: 0 colunas faltando, `user_version=18`, INSERT v8-col OK).

---

## Sat 2026-06-27 — gate definitivo LIMPO colhido (190 chunks / 184-de-184 files = 100% coverage) → §3.5 cravado, paper rebuildado, **D2 FECHADO**

> O número definitivo do §3.5 saiu. Gate active de 24h 100% pós-deploy do coverage-sampling, censo + 2 caminhos independentes convergindo. §3.5 reescrito com a narrativa verdadeira (3 colapsos), paper `.pdf`/`.docx` rebuildados, one-shot cron removido. Ciclo D2 encerrado.

### Número definitivo (censo, 2 caminhos convergem)

| Caminho | distinct |
|---|---|
| `d2-gate-active-report.sh "-1 day"` (100% pós-deploy) | **190** chunks |
| SQL cru, cutoff explícito `2026-06-26 18:19:58` | **190** chunks |

- **184 de 184 entity files servidos = 100% de cobertura** do pool curado (universo 184 files / 752 chunks).
- ~**45 distinct chunks/hora** sustentado; FLOOR **13** high-pain ≥0.9 honrados.
- Curva acumulada: **190 já em deploy+4h, flat até +24h** → varre o pool em ~4h e re-cicla por recência = rotação contínua real.

### Comparação cravada no §3.5 (3 colapsos)

| Mecanismo | rotação |
|---|---|
| Hard-exclusion | burst 190 → **1**/dia |
| Soft-penalty (pMax 0.15 < gap salience) | 146 → 67 → **3** |
| **Coverage por recência-de-serve** | **184/184 (100%), 190 chunks, ~45/h sustentado** |

### Feito
- Paper §3.5 reescrito (trecho "rotates continuously through the [same soft] penalty" era factualmente falso) + `.pdf`/`.docx` rebuildados.
- Memória [[project_d2_brief_diversity_shadow_deployed]] atualizada (Update 2026-06-27).
- One-shot cron `d2-gate-clean-oneshot-27jun` removido (TZ local -03 ≠ UTC; não dispararia às 18:25 UTC, irrelevante pós-coleta manual).
- Serviço nox-mem-api: active, coverage no `dist`, vectorCoverage ok. **D2 fechado.**

---

## Fri 2026-06-26 — gate definitivo REFUTOU a rotação contínua (146→67→3) → fix coverage-sampling (PR nox-ws #23) deployado active, rotação confirmada viva

> O gate de 24h que esperávamos cravar no §3.5 mostrou o oposto do previsto: o fix do PR #22 **não se sustentou**. Diagnóstico corrigido por Kimi adversarial + recheck, fix redesenhado (desenho B), deployado. Número definitivo do §3.5 ainda pendente — sai do gate 100% pós-deploy.

### O gate (cron `/var/log/nox-d2-gate-active.log*`) — rotação colapsou de novo

| Run 06:10 | janela | distinct entity | regime |
|---|---|---|---|
| 22/06 (flip) | 21→22 | 190 | rajada |
| 23/06 (bug pré-#22) | 22→23 | 1 | exclusão-dura |
| 24/06 (1º dia pós-#22) | 23→24 | **146** | fix rotacionando |
| 25/06 | 24→25 | **67** | decaindo |
| 26/06 | 25→26 | **3** | **travado** (~36h em 3) |

O "152" esperado como número definitivo era acúmulo de uma janela já em queda. Não houve rotação contínua estável.

### Causa-raiz (medida + rechecada + Kimi via `ask`, CLI fora do PATH)
- O `noveltyPenalty = min(pMax=0.15, λ·log1p(n_serves_72h))` aplicava-se ao **pick inteiro**. `pMax=0.15` < **gap de salience-base** entre os 3 outliers (decisões imp 0.9 + access alto) e o corpo do pool. Pós-deploy a janela de 72h limpa deu rotação (146); ao encher, o penalty **saturou** e o pick **reconvergiu** ao top-salience (146→67→3, meia-vida ≈ 72h).
- Kimi me forçou a checar o rank: os 3 outliers estão em **rank 526/566/734, FORA do LIMIT-400** — entram pelo primary, não pelo fresh. O que secou foi o **fresh-global** (77→0 entities distintos/dia); o slot por-agente nunca colapsou (pool salience-homogêneo). Confound extra: 752 entities com `created_at` idêntico → LIMIT-400 por rowid congelava 352 fora.

### Fix (desenho B, Toto escolheu) — PR nox-workspace **#23**, `tune(brief)`
- **Fresh slot por COVERAGE** (`coverageCompare`): ordena por tempo-desde-último-serve (`MAX(served_at)`, nunca-servido primeiro, tie por salience). Sem teto que sature → varre o pool inteiro; o `LIMIT last_served ASC` também mata o confound rowid-frozen-400.
- **Primary volta a salience pura** (mechanism A aposentado): relevância no brief base, diversidade no fresh.
- Floor high-pain via pinned-set (invariante #4). `noveltyPenalty` mantido como knob residual.
- TDD **26/26** (`brief-diversity.test`), **RED provado** (3 testes falham contra o brief.ts da main), regressão `brief.test` 27/27.

### Deploy active + rotação CONFIRMADA viva
Checkout dos 3 arquivos do branch no working copy + `npx tsc` + restart. Serviço active, env active, vectorCoverage 70232/70261 orphans=0. **Prova viva:** 15 chamadas `/api/brief?scope=global&agent=nox` → slot global rotaciona a cada brief; `brief_log` registrou **16 entities distintos em 3 min** (vs 3/dia travado). Amostra = decisions+lessons+projects variados do entity store.

### ⚠️ Próxima ação — RETOMAR AQUI
1. **Colher o gate 24h 100% pós-deploy** (deploy ~18:20 UTC 26/06): **28/06 06:10 BRT** (`/var/log/nox-d2-gate-active.log`) OU manual `d2-gate-active-report.sh "-24 hours"` em **27/06 ≥18:30 UTC**. Esperado distinct entity **centenas** (sustentado, não em rajada). (O cron de 27/06 06:10 mistura ~9h pré-deploy — não usar como definitivo.)
2. **Cravar o número** no §3.5 + `[[project_d2_brief_diversity_shadow_deployed]]`. O §3.5 atual ("replace hard exclusion with the same soft novelty penalty... rotates continuously through the pool") está **factualmente errado** — reescrever com os DOIS colapsos (exclusão-dura→rajada; penalty saturável→reconvergência) e o coverage como remédio final.
3. Mergear PR #23 (Forge revisa). Rebuild paper `.pdf`/`.docx` (pandoc/xelatex), pré-arXiv.
4. Lição de paper: *hard-dedup sob volume≫pool = rajada; soft-penalty com teto < gap de salience = reconvergência; coverage por recência-de-serve = rotação contínua real* — só um loop shadow→active→measure expõe.

### Estado
- Serviço nox-mem-api: active, env `NOX_BRIEF_DIVERSITY=active`, código coverage no dist (verificado: `coverageCompare`+`last_served` presentes).
- PR #23 aberto (não mergeado). Working copy tem os 3 arquivos do branch via checkout (pós-merge: `git checkout -- <files>` + pull + rebuild).
- ⚠️ Kimi CLI fora do PATH (Node 25→26) — rodar `/kimi:setup` se precisar do adversarial via CLI.
- Memória: [[project_d2_brief_diversity_shadow_deployed]].

---

## Thu 2026-06-25 — PR #415 (HyDE cross-bench) reconciliado com a main e mergeado — conflito de 3 famílias resolvido

> A branch `feat/hyde-cross-bench` estava com conflito vs `main`: a branch adicionava **HyDE**, enquanto a main tinha ganho **IterB (#414)** + **few_shot (#412)** nos mesmos trechos dos dois adapters de eval. Merge da main na branch, conflitos resolvidos mantendo as 3 famílias, PR #415 **mergeado (squash)** → main `b13a1f8`. (Não altera a próxima ação operacional viva — o gate D2 da entrada de 24/06 segue pendente.)

### Conflitos (7) — `eval/evermembench/adapter_nox_mem.py` (4) + `eval/locomo/adapter_nox_mem.py` (3)
- Maioria "manter os dois lados" — features modulares inserindo em âncoras adjacentes: flags no `__init__`, chaves de `metadata`/`get_system_info`, params de `run_conversation`/argparse/call.
- **Guard baseline (decisão de código):** `if not mq_used_subquery_path and not iterc_used_path and not iterb_used_path and not hyde_used_path:` — considera **todos** os flags.
- **Guard do HyDE (coerência, não só junção):** passou a excluir também `iterb_used_path`. HyDE foi desenvolvido em paralelo ao IterB e não o conhecia; sem isso, HyDE sobrescreveria os candidatos do IterB quando ambos ativos. Alinha com o padrão que a main já aplicou a MQ/KG/reranker/IterC.
- **`version` unificada (decisão de código):** `"phase-hyde+iterB-0.1"` — representa o estado combinado, segue a convenção `phase-…-0.1`; substitui `phase-hyde-wave1-0.1` e `phase-iterB-q3-poc-0.1`.

### Testes (sem regressão)
- `py_compile` OK nos 2 adapters · `test_phaseIterB_smoke.py` **14/14** · `test_adapter_phaseKG_unit.py` **5/5** · `test_query_classifier.py` OK (com `PYTHONPATH` da raiz — a falha inicial era de invoke, preexistente, não do merge).
- Adapter instancia em `phaseHyDE`/`phaseIterB`, ambas as famílias de flags coexistem, `get_system_info().version == "phase-hyde+iterB-0.1"`; locomo importa com os 9 params `hyde_*` + `few_shot`.
- CI do PR: **14/14 checks verdes** (Python Syntax, TS typecheck, gitleaks, Trivy, etc.).

### Estado
- `origin/main` em `b13a1f8` (PR #415 squash). Branch `feat/hyde-cross-bench` removida (local + remota).

---

## Wed 2026-06-24 — merges #22+#436 confirmados, working copy reconciliado, rotação 1→93 (preliminar 9h) — gate 24h fecha amanhã

> Sessão de fechamento. PRs do fix + docs mergeados pelo Forge; working copy da VPS reconciliado; rotação medida ao vivo confirma o fix. Número **definitivo** do paper §3.5 sai do gate de 24h amanhã.

### Merges + reconciliação
- **PR #22** (nox-workspace, fix novelty-penalty) **MERGED** 11:07Z · **PR #436** (memoria-nox, docs 23/06 + paper §3.5 + 4 docs IP) **MERGED** 11:07Z.
- Main local memoria-nox reconciliado (doc 23/06 + §3.5 + **0 IP cru** em docs/).
- Working copy VPS reconciliado: `git checkout -- <2 files>` + `git pull` → Fast-forward HEAD `a262cbaa`, fix-files mod=0 (limpo). Serviço roda o fix via main.

### Gate active — número PRELIMINAR (9h pós-deploy), definitivo amanhã

| | antes do fix (23/06) | depois (24/06, 9h pós-deploy) |
|---|---|---|
| distinct entity (rotação) | **1** | **93** |
| briefs na janela | — | 2600 |
| FLOOR (high-pain servidos) | — | 2 (não-zero ✓) |
| por agente | 1 cada | nox 63, cipher 52, lex 51, boris 48, atlas 29, forge 25 |

Rotação **1 → 93** em 9h (run do cron 24h, que mistura o período pré-fix travado, já mostra 56/agente). Achado do paper confirmado com número forte; **não registrado nos docs ainda — esperando o gate de 24h completo** (decisão Toto).

### Rotação confirmada ao vivo (independente do gate)
8 chamadas `/api/brief?scope=global&agent=nox`: **24 distinct ids** (8 estáveis = brief principal incl. `227328`; **16 rotativos** = slot fresh girando 8 curados globais + slot do agente). vs 1 em 24h antes.

### ⚠️ Próxima ação — RETOMAR AQUI (amanhã 25/06)
1. **Colher o gate active de 24h LIMPO: 25/06 06:10 BRT** (`/var/log/nox-d2-gate-active.log`, ou manual `d2-gate-active-report.sh "-24 hours"`) — primeira janela 100% pós-fix. Esperado distinct entity **>150** (9h já deu 93). Esse é o **número definitivo do paper §3.5**.
2. **Registrar o número final** no HANDOFF + paper §3.5 (substituir o "esperado dezenas/centenas" do parágrafo *Active-mode validation*). E no `[[project_d2_brief_diversity_shadow_deployed]]`.
3. Rebuild paper `.pdf`/`.docx` (pandoc/xelatex) — pendente, pré-arXiv.

### ⚠️ Nota operacional — SSH público (porta 22) bloqueado
A porta 22 da VPS deu timeout no fim da sessão (**ping OK, IP inalterado** `$NOX_VPS_HOST`, serviço saudável via API). Provável **fail2ban** pelas dezenas de conexões SSH da sessão; costuma auto-liberar em ~10-30min. **Contorno que funcionou: Tailscale SSH** (`root@<NOX_TAILSCALE_HOST>`) bypassa a porta 22 pública. A API HTTP via Tailscale (`https://<NOX_TAILSCALE_HOST>` + Bearer em `~/.config/nox-mem/token`) também respondeu normal. Se o SSH público persistir bloqueado amanhã, usar o hostname Tailscale.

### Estado
- Serviço nox-mem-api: active, env `NOX_BRIEF_DIVERSITY=active`, vectorCoverage 70251/70251 **orphans=0** (órfão de 22/06 segue limpo).
- Memória: [[project_d2_brief_diversity_shadow_deployed]].

---


---

## 🗓️ Sessões 06-15 → 06-23 (condensado)

- **2026-06-23** — gate active revelou exaustão do pool de fresh → fix novelty-penalty no fresh slot (PR #22); rotação confirmada ao vivo.
- **2026-06-22** — morning report 1 RED resolvido (órfão de vetor); CodeQL silenciado (PR #435).
- **2026-06-21** — D2 gate split-slot (PR #20) colhido → flip `active`; gate de 24h em `active` agendado.
- **2026-06-20** — D2 gate PR #19 colhido → split-slot global (curado) impl + deploy shadow + PR #20 merged.
- **2026-06-18** — D2 gate medido + freshness slot corrigido (salience-order) + deploy shadow.
- **2026-06-15** — **§6 CANONICAL RUN feita** (pod dedicado, n=100, split nox/Mem0); paper §6 expandido; custo/latência re-validados.

> Detalhe completo dessas e de tudo ≤06-14: `handoffs/_archive/HANDOFF-2026-04-28-a-2026-06-14.md`.

---

## ⚡ Quick-ref (atemporal)

### Sanity check (1-cmd, rodar na VPS)
```bash
# Confirmar host/IP atual antes (Tailscale; IP já mudou — ver memória reference_vps_ip_change)
curl -s http://127.0.0.1:18802/api/health | jq '{total:.chunks.total, embedded:.vectorCoverage.embedded, salience:.salience.mode, section:.sectionDistribution, db:.dbSizeMB}'
```

### Contexto pra retomar (ordem de leitura)
1. **`docs/HANDOFF.md`** (este) — estado vivo + próxima ação
2. `docs/ROADMAP.md` — o que vem, capacity, gates
3. `CLAUDE.md` — regras críticas operacionais
4. `docs/DECISIONS.md` — NÃO FAZEMOS + porquês
5. `paper/paper-tecnico-nox-mem.md` — §5 (12 SOTA) + §6 (Q4 head-to-head)
6. `MEMORY.md` (em `~/.claude/.../memory/`) — feedback/preferências (auto-load)

### Comandos úteis
```bash
# Sanity completo
curl -s http://127.0.0.1:18802/api/health | jq .
# CLI nox-mem — SEMPRE source env antes (senão vectorize/kg falham MUDO)
set -a; source /root/.openclaw/.env; set +a; nox-mem --help
# Schema invariants
tail -5 /var/log/nox-schema-invariants.log
```

### Convenções obrigatórias (top 5 — detalhes em `CLAUDE.md`)
1. **Secrets só via env** (`${VAR}`, gitleaks pre-commit).
2. **Antes de CLI nox-mem em SSH/cron:** `set -a; source /root/.openclaw/.env; set +a`.
3. **Validar features com DB state, não logs** (`/api/health` é a fonte).
4. **Gemini default = `gemini-2.5-flash-lite`** (flash full estoura quota).
5. **Op destrutiva em chunks só com `--dry-run`/snapshot** (`withOpAudit()`).

**PT-BR:** "você", nunca "tu/vc". Registro São Paulo.

---

## 2026-09-09 — enquadramento decidido; ensaio fecha em 11d

- **Paper 2 (D76):** método na manchete, contraste pré-registrado como piloto
  subdimensionado declarado. Ver `paper2-interventional/ENQUADRAMENTO-2026-09-09.md`.
  Recontado: **9 × 11 em 20 epochs**, w=7,5 com **n=1**.
- **Ensaio:** encerra **2026-09-20 22:51:23Z**. Desligamento da dose + aposentadoria dos
  guardas armados para **21/09 09:43Z** (5 pré-condições, recibo em todo caminho).
  Conferir depois: `/var/lib/nox-mem/p2/status-desliga-dose.txt` deve ler
  `GREEN dose-desligada-e-guardas-aposentados`.
- **Regra 6 do CLAUDE.md:** o invariante absoluto (`compiled == 183`, hoje 239) saiu.
  Agora são duas pernas — igualdade `compiled == frontmatter` (dano desigual) e
  não-regressão contra o snapshot pré-op (dano uniforme).
- **Infra (openclaw-vps PR #32):** o `crontab-rebuild.sh` tinha 2 das 7 linhas do ensaio
  e apagaria o desligamento de 21/09. Reconciliado, com retirada presa ao **recibo** e
  não ao relógio. `/usr/local/bin/nox-mem` versionado (estava em git nenhum).
- **NÃO reiniciar** o `nox-mem-api` antes de 20/09: partiria os 20 epochs em dois
  regimes. O `restart-realinha-corpus.sh` está armado para 10/09 09:00Z e **não tem
  cron** — não dispara sozinho, e a recomendação é não disparar.

---

**Próxima atualização:** quando o estado mudar (arXiv submetido, gate passar, incident).
