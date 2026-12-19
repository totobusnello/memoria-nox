## ▶ Sábado 19/12, ~12h30 BRT — histórico do access_count: RECONSTRUIR pela telemetria (decisão do Toto); script no #89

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

## ▶ Sábado 19/12, ~12h BRT — caso `answer` do access_count fechado nos dois PRs (a agenda abaixo segue valendo)

- **O que era:** o `answer` pede `topK*2` ao `searchHybrid` e fica com `topK`; a metade cortada ganhava `access_count`
  +1 sem chegar à resposta. Agora busca com `SearchCaller.deferAccess` (o `searchHybrid` não grava acesso, mas mantém o
  rótulo `answer:` na telemetria; `trackAccess=false` rotularia `probe:`) e conta uma vez cada chunk entregue
  (`recordAccessForIds`). Com busca injetada (testes), o acesso só vai a um recorder injetado.
- **Onde:** nox-workspace#89 `190683be` (1.826 testes, 1.815 passam, 0 falham, 11 pulados; guarda do banco do repo ok)
  e nox-mem#83 `a932b77` (711/707/0/4; CHANGELOG em Unreleased). CI verde nos dois. Mutação: comportamento antigo,
  `trackAccess=false` no lugar de `deferAccess` e recorder removido reprovam.
- **Continua fora:** `top_chunk_ids` da telemetria do `answer` lista os `topK*2`, não os `topK` usados (anotado nos PRs).
- Os dois seguem em rascunho; deploy/publish só depois de 17/01 (item 5 da agenda, agora sem o caso `answer`).

## ▶ Terça 15/12, ~16h BRT — dois guardas consertados (a agenda abaixo segue valendo)

- **Lastro do Paper 1, cópia local:** `~/Backups/memoria-nox-lastro-2026-09-12/` estava VAZIA desde a troca de Mac (~15/11;
  diretório recriado 17/11) e o `verifica-backup-lastro` saía 1 todo dia, 29 dias sem ninguém ver. Toto (15/12): restaurar.
  Restaurado da origem no repo com `backup-lastro.sh` (12/12, 506,4 MB, sha256 conferido no destino); launchd disparado
  à mão: exit 0, perdidos 0, remota 14/14. Não confundir com os lastros dos estudos de dezembro (cópia única na VPS, 14/12).
- **Perf Nightly (15/12 03:01 UTC vermelho):** `ls-remote` falhou passageiro no runner, lido como «branch não existe» ⇒
  orphan ⇒ push recusado. #835 (`f39d73ca`): só exit 2 = ausente; outros códigos 3 tentativas e falha alta. Rodada manual
  verde, linha de 15/12 entrou no `benchmark-history`.

## ▶ FIM DE SEGUNDA 14/12, ~22h BRT — começar aqui

**Estado:** nada rodando (nenhum agente); dois jobs launchd no Mac (`com.toto.memory-utility.f0-calendar`,
`com.toto.memory-utility.vshadow`). PRs abertos de propósito: memoria-nox#777 (Paper 1, rascunho, NÃO mergear),
nox-workspace#89 e nox-mem#83 (conserto do `access_count`, rascunho; deploy/publish só depois da janela do F0).

**Agenda (o que vem, em ordem):**
1. **dom 20/12** — 1º lote do censo do F0 (Toto, ~1 h; comando e passo a passo em `~/memory-utility-data/STAGE0-OWNER.md`,
   seção do censo; rodar no Terminal.app, fora do Claude Code). Lembrar o Toto ANTES. No mesmo dia o launchd roda as
   extrações (comparador, transição, janela) e notifica se falhar: conferir os recibos em `~/memory-utility-data/runs/`.
2. 27/12 e 03/01 — lotes 2 e 3 + extrações; 28/12 o observador V-shadow encerra sozinho.
3. 04/01 ≥ 14:34 UTC — extração de fechamento + decisão automática de extensão (mínimo de 08/11 só com sessões L5/pré-braço,
   #828); lote 4 do censo até 10/01; depois `census_export.py close`.
4. **11/01 — leitura do F0** (limit 10 sim/não; prioridade do laboratório U).
5. Depois de 17/01 — deploy do nox-workspace#89 + publish do nox-mem#83 (caso `answer` já incluído em 19/12) e
   RECONSTRUÇÃO do histórico de acessos pela telemetria (decisão do Toto 19/12). Ordem: cópia da régua v4 ANTES →
   deploy do #89 → `rebuild-access-from-telemetry.mjs` (dry-run, depois `--executar --op-audit`); roteiro no corpo do #89. Rodar o diagnóstico da régua v4
   (#830): nenhuma chamada ao Gemini antes de 2027-01-17 14:34 UTC.
6. 18/05/2027 — releitura pré-registrada do Paper A (lastro em cópia única na VPS de Pesquisa).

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


---

Entradas até 2026-12-04 (inclusive): [`handoffs/_archive/HANDOFF-until-2026-12-04.md`](../handoffs/_archive/HANDOFF-until-2026-12-04.md).
