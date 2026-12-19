# nox-mem DECISIONS LOG

> **Append-only.** Não edite entries antigas — adicione novas. Histórico de "por quê" para qualquer decisão arquitetural.
> Para "o que fazer agora" → `docs/ROADMAP.md`. Para estado atual → `docs/HANDOFF.md`. Para regras operacionais 1-13 → `CLAUDE.md`
> (detalhe em `docs/REGRAS-CRITICAS.md`).
>
> **Mapa:** §1 NÃO FAZEMOS (inventário consolidado) · §3 decisões arquiteturais válidas · §5 constraints permanentes ·
> §6 append log. As decisões mais novas estão no **fim** do arquivo (a de 2026-10-27 ficou no topo). Arquivo grande:
> buscar por `D-2026-`, `D7`/`D8` ou pelo tema, em vez de ler inteiro.

---

## 2026-10-27 — step 7b LIVE em produção, e as cinco decisões do dia

**Decidido pelo Toto em 27/10 ("seguiremos suas recomendações"):**

| # | decisão | estado |
|---|---|---|
| 1 | Pré-registro do fatorial → **opção (c)**: produção para existência e magnitude, corpus público para a interação | desenho a escrever |
| 2 | **v3 da régua** — aceitar Q108/Q72 (+Q52 marginal) e recortar as 38 âncoras rejeitadas por regra semântica | depois do 1 |
| 3 | **`retention_days`** — não mudar o comportamento; escrever `NULL` explícito na INSERT e tirar `distilled` do `ELSE 90` de `db.ts:437-452` | ✅ **aplicado em 08/11** sem esperar o 5 (ROADMAP v7 A3): `NULL` explícito no INSERT do distilador (nox-mem#62; produção `5c1a0b1a` no workspace, `src` e `dist` com patch idêntico, sem rebuild) e `distilled` fora do backfill de 90 dias; comportamento inalterado |
| 4 | Grading humano de 60 itens | do Toto |
| 5 | Conserto do destilador (see-once + parágrafo do prompt), as duas juntas, só para frente | **depois** da corrida registrada |

**`model_abstained` em serving — APLICADO 2026-10-27 15:04 UTC.** `staged/abstention-canonical/`,
PR #603. Resposta sem `[chunk_N]` passa a devolver `CANONICAL_EMPTY_ANSWER` com
`failed_reason: "model_abstained"`. Alcance provado contra a API viva: negativa devolve o CANON com
`retrieval_count: 8` — o caso que `retrieval_empty` nunca pegou, porque a busca sempre traz
candidatos. Backup em `/var/backups/nox-mem/pre-step7b-20261027T150444Z`.

🔴 **A linha de base do item 8 passa a descrever o sistema PRÉ-conserto.** Negativas 0,6957,
positivas 0,2000, gap +0,4957 foram medidos por este mesmo `answer()`. Re-rodar depois do step 7b
não é comparável a eles. `abstainedSubstr` fica byte-idêntico no harness para o predicado antigo
continuar computável, mas o **sistema** que ele lê mudou: toda comparação futura tem de dizer de que
lado desta mudança está.

🔴 **E `npm test` em produção já estava vermelho**: 14 falhas com o código original, todas em
migrations e fixtures `.sql` (v21, v20-viewer-telemetry, streaming-memory, confidence/eval,
regex-extract/eval-harness), nenhuma em `answer`. São `.js` deixados em `dist/` cujo `.ts` não existe
mais em `src/`. Por isso o gate de aplicação é **diferencial** — o conjunto de nomes falhos não pode
crescer — e não `fail == 0`, que esta árvore nunca satisfez.

---

## 1. NÃO FAZEMOS — inventário consolidado

**Adicionados 2026-06-04 (Session Priming Loop):**
- **P2 full autocapture (~170 eventos/sessão) — GATED, não fazemos agora.** 3 razões: contradiz decisão de review Q3 (só digest, qualidade>volume, prompts crus fora); custo de embedding material (prepaid Gemini esgotou 2026-06-04 com bulk de 34k chunks); claude-mem já captura o Mac em alta resolução e o feeder entrega curado. **Critério de reabertura objetivo:** crystallize mostrando promotes de `events/` + brief melhorando por causa deles em 2-4 semanas de observação.
- **Brief NÃO incrementa `access_count`** — serving vai pra `brief_log` própria; o sinal orgânico fica 100% puro pro audit de high-pain órfãos (73% nunca acessados, medido 2026-06-04).
- **Tabela `agent_events` (P2 §6) não criada** — digest 1/sessão vai direto pra `chunks` como type=daily/90d; agent_events só se P2 full reabrir.

| # | Item | Razão | Trigger pra revisitar | Origem |
|---|---|---|---|---|
| 1 | **Group routing** (`@group`, `groups.yaml`, frontmatter tag) | Viola SOUL.md Decisão #4 (rejeita routing algorítmico estático). `cross-search --agents` cobre ad-hoc. | Se aparecer dor → açúcar sintático de `cross-search` only | v1.5:21,43,140; v1.6 §2 |
| 2 | **Phase 3 deductive synthesis cross-session** (LLM gera "insights sintéticos" cross-session) | LLM confabula sem citation chain rastreável. Crystallize manual gated é alternativa. | Após eval harness W2.1 + caso concreto justificado | ClawMem analysis §5 |
| 3 | **Phase 4 recall stats worker dedicado** | `search_telemetry` + `/api/health.searchTelemetry` já cobrem. Worker = overhead op. | — | ClawMem analysis §5 |
| 4 | **Heavy-lane quiet-window worker** (`worker_leases` + query-rate gate) | Cron 23:00 + canary `*/15min` cobrem com 10% complexidade. | — | ClawMem analysis §5 |
| 5 | **Silos schema separados** (docs+observations+KG em 3 tabelas) | `chunks` canônico + `kg_*` derivados evita 3-way drift. | — | ClawMem analysis §5 |
| 6 | **W3.2 Plugin hooks** (`onIngest`, `onRelation`) | YAGNI clássico (n=1 consumer = graphify). Aproxima "30 MCP tools" proibido. | NOX-Supermem multi-tenancy → design-doc only (1h) | v1.6:197 |
| 7 | **W3.3 Group routing v2** (frontmatter tag) | Contradiz Section 1 v1.6 + viola SOUL.md Decisão #4 (mesmo do #1). | Nunca | v1.6:198 |
| 8 | **30 MCP tools** (gbrain pattern) | Mais tools = mais manutenção. Manter cap em 16; capabilities crescem via search quality. | NOX-Supermem multi-tenancy | v1.5:641; v1.6 §2 |
| 9 | **Memgraph / Neo4j** (graph DB dedicado) | Over-engineering para 371 entities. SQLite + sqlite-vec atende. | >500K entities | v1.5:642 |
| 10 | **Postgres / PGLite** (gbrain engine substituto) | Adicionaria daemon + autovacuum + backup. SQLite WAL <5ms suficiente. | >500K entities | v1.5:639 |
| 11 | **Text2Cypher / query DSL** | Sem graph DB, não há Cypher. Vocabulário enum CLOSED 7 valores. | Adoção de Memgraph (improvável) | v1.5:646; v1.6 §2 |
| 12 | **Free-form `relation_reason` vocabulary** | Vira "Text2Cypher in disguise" se indexável. Enum fechado é constraint estrutural. | Nunca | v1.6 §2 |
| 13 | **Atomic hybrid query (CTE única)** | Latência atual <100ms. Ganho marginal não compensa complexidade. | p95 >500ms persistente | v1.5:643 |
| 14 | **Dashboard React como roadmap item** | Já existe (`agent-hub-dashboard`). Não é trabalho novo. | — | v1.5:644 |
| 15 | **Expertise profiling automático** | Over-engineering para 6 agentes com papéis fixos. | >20 agentes | v1.5:645 |
| 16 | **Productizar nox-supermem em paralelo** | Divergência 6 meses. Priorizar paridade interna antes. | Fase 4 estável 30d | v1.5:647 |
| 17 | **Bump v1.6→v1.7 / v14→v15** baseado em ClawMem | Subagents leriam Q1-Q5 como decididos sem POC. | POC + 7d shadow validados | ClawMem analysis §6 |
| 18 | **Tier 3 OCR no critical path Fase 4** | Opcional. Não bloqueia Obsidian Fase 4 (texto-layer suficiente). | Volume PDF scaneado >50 docs | v1.6:62 |
| 19 | **Adotar git-as-source-of-truth (gbrain markdown)** | Filosofias opostas de storage. Reescrita do zero. Features portáveis, arquitetura não. | Nunca (incompatível) | v1.5:640 |
| 20 | **W2.3 Tool/Skill map** | Sem caso de uso concreto hoje. | 6+ meses ou multi-tenancy | v1.6:188 |
| 21 | **BGE-M3 como dense baseline no paper** (`BAAI/bge-m3`, 568M params) | Throughput CPU = 0.3 chunks/s → 55h ETA pra 61K chunks (testado 2026-05-04). Inviável overnight. Substituído por `multilingual-e5-base`. | GPU disponível (cloud/local) + volume <10K chunks | D23 — 2026-05-04 |
| 22 | **Pain ablation completa pré-submit arXiv** | Requer 2× restart prod nox-mem-api + janela 2min downtime sem autorização explícita. Não é pré-requisito pra submit (paper §5.5 cobre como future work). | Pós-submit 2026-05-19 com janela autorizada | D24 — 2026-05-04 |
| 23 | **Cross-agent retrieval-level quantification pré-submit** | `search_telemetry` não tem `requesting_agent` column (sketch sem deploy). +1h impl + 2 sem wait telemetria. Storage-level (99.92%) já é claim forte. | E12-followup com migration testada 2 sem | D25 — 2026-05-04 |
| 24 | **Modal cloud GPU pro paper** | BGE-M3 comparison não foi cobrada por reviewer; custo cloud GPU não justificado. `multilingual-e5-base` CPU cobre baseline. | Reviewer cobrar comparison específica em revisão pós-submit | D23 — 2026-05-04 |
| 25 | **Submit arXiv em dia/horário não-otimizado (Fri/weekend)** | Friday/weekend = baixo engagement no feed arXiv + HN. Tuesday peak window pra arXiv; Thursday peak pra HN tech audience. | Deadline de conferência forçar data específica | D27 — 2026-05-04 |
| 26 | **Skip blog pré-HN** | HN Thread precisa de link externo canonical. Post sem blog = link direto arXiv, que não converte em discussão de produto. | — | D27 — 2026-05-04 |
| 27 | **AGPL/copyleft pro repo memoria-nox** | Audience mista research + commercial. MIT maximiza adoption. Copyleft restringiria integração em OpenClaw (privado) e NOX-Supermem. | — | D26 — 2026-05-04 |
| 28 | **Trocar embedding primário de gemini-embedding-001 para multilingual-e5-base** | Baseline E5 n=60 replicado 3×: nDCG@10=0.3070 vs hybrid 0.5213 (lift 1.7×). Gemini é 1.7× melhor; redução de custo 12× não compensa. E5 vence em 2/8 categorias (cross-agent +0.013, temporal +0.017) mas margens estão dentro do MOE. | GPU + volume <10K chunks + reviewer exigir comparison específica | D28 — 2026-05-04 |
| 29 | **Buscar match com mem0 no cap@500 via ingest-side concentration** (chunk summarizer, query rewrite, ou expansão+rerank no query path) | 3 caminhos independentes falharam: PR #337 query rewrite Gemini Flash Lite (−11.8%), PR #339 E+F+H combo KG+RRF+top-k expansion (NEUTRAL +2.4%, gap persiste), PR #341 A2 chunk summarizer (−34% full corpus / −69% gap@500). mem0's cap@500 advantage é **structural** (extracted-fact concentration sobre 500 facts extraídos LLM-side, NÃO 500 raw turns) — não replicável dentro da arquitetura hybrid sem trocar mecanismo de ingest. Custo total dos 3 experimentos: $0.30 Gemini + ~14h compute. | Lab Q1 "hybrid-of-hybrids" router (index both raw + summarized, route by intent) com nDCG@10 + coverage two-metric gate | D59 — 2026-05-24 |
| 30 | **Memória paramétrica/latente e memory controller treinado por RL** (§9.3 do survey TMLR 2602.06052v4 — MEM1, Mem-α) | Três razões, em ordem de peso: **(i)** exige treino, quebrando o "roda local, custo zero" que é o pilar A; **(ii)** torna a memória **não-inspecionável pelo usuário**, contradizendo o próprio §9.4 do survey (inspeção, edição e revogação user-controllable como objetivo de primeira classe) — que hoje satisfazemos e vendemos; **(iii)** custo de pesquisa não cabe nos 40% de capacity. Registrado **porque o survey tornou a omissão visível no mapa canônico da área**: sem esta linha, a ausência lê-se como descuido em vez de escolha. | GPU dedicada disponível **e** gap de qualidade atribuível à memória externa **e** demanda real por footprint constante — os três juntos, não qualquer um | S-series — 2026-08-13 |
| 31 | **Adotar TypeSafe Jev (System One) no caminho de retrieval — como reranker ou como terceira perna do RRF** | Avaliado 2026-09-21 contra dois benchmarks independentes com resposta crua publicada. **(i) O ganho de ranking não existe:** `jev-rerank-bench` (8 datasets EN, 1.617 questões) dá Jev rubric **0,692** contra Cohere Rerank 4 Pro **0,691** — Δ +0,001, IC95 [−0,009, +0,012], que não estabelece vencedor **nem** equivalência; com peso igual por query Cohere passa na frente (0,756 × 0,738). Quatro rerankers de arquiteturas distintas empatados entre 0,682 e 0,692 dizem que o teto está no pipeline, não no modelo. **(ii) Sozinho perde de embedding denso:** `jev-search-rerank-eval` (9.831 pares graduados) mede `jev-score(bge-m3@30) − bge-m3` = +0,012 [−0,013, +0,037], e sob juiz independente **−0,028** [−0,052, −0,004] — intervalo que não cruza zero, na direção errada. **(iii) O sinal multilíngue aponta contra nós:** Cohere lidera o Choice do Jev por **6,4 pontos** em MIRACL francês, o proxy mais próximo de um corpus PT-BR. **(iv) Pilar A:** um reranker hospedado vê a **query** junto com o chunk — divulgação estritamente maior que a dos embeddings que já saem pro Gemini, e isso barra o caminho default. **(v) Custo de oportunidade:** as duas frentes boas (MA-protection, `kg-confirm` semântico) competem com o TMLR, que é o que está na mesa. | Os três juntos, não qualquer um: (a) Lab Q1 #2 (MA-protection) sair do parking lot como trabalho priorizado; (b) PT-BR medido **não-inferior** num golden set nosso; (c) o uso entrar como **opt-in explícito**, nunca no default | D-2026-09-21c |
| 32 | **`nox-mem compact` destrutivo** (troca os chunks de um arquivo por 1 resumo de LLM e apaga os originais) | Rodou todo domingo de 04 a 10/2026 sem decisão registrada: 10.204 chunks viraram 210 resumos, o conteúdo de arquivos ainda vivos em disco saiu da busca e 610 relações do KG perderam a evidência. Esquecer é rebaixar no ranking, nunca apagar sem métrica; os papers lidos em 13/10 (EnSIMem, JAM) guardam o bruto e indexam por cima. | Resumo **ao lado** do original (chunk novo, sem apagar) com eval mostrando ganho, ou política de retenção medida (S1/item 7 do ROADMAP v6) | D-2026-10-14 |
| 33 | **Rerank temporal implícito** (D49/D50: `NOX_TEMPORAL_PATH`, proximidade de data inferida da pergunta) | Cinco meses em shadow sem decisão; nenhuma evidência de demanda (a métrica `was_temporal_query` nem tinha escritor); o modo `active` não muda ranking; ativar exige 7 d de shadow + 5 batches + A/A. O produto temporal são os filtros explícitos `--as-of` / `--changed-since` (npm 3.4.0+). | Os dois juntos: (a) fração relevante de buscas reais com expressão temporal, medida pelo `was_temporal_query`; (b) gold temporal em que o rerank implícito vence o filtro explícito | D-2026-10-14b |
| 34 | **Ler `chunks.confidence` / `chunks.provenance_kind` no ranking** (item 11 do ROADMAP v6) | Censo de 2026-10-20 no banco de produção: **61.256 chunks com `provenance_kind` NULL em 100% e `confidence` = 0.8 (o `DEFAULT`) em 100%** — um único valor distinto em cada coluna, sem histórico; `superseded_by` nulo em todas e **zero** `op_name` de mark/supersede no `ops_audit`. Não é "parou de escrever": nunca escreveu. Não há sinal a ler, e sem o gold (item 9) não há métrica que mostre que rebaixar por confiança melhora algo — vale a mesma condição que congelou o item 6: os agentes não buscam. Os três módulos que implementavam a leitura (`write-hooks`, `ranking`, `search-filter`) não tinham importador e saíram (nox-workspace#65); as duas colunas e o `mark` ficam. | Os dois juntos: (a) consumidor real buscando, medido por `search_telemetry.requesting_agent`; (b) o golden set do item 9 existindo | D-2026-10-20 |
| 35 | **P6 app mobile** | Nenhuma demanda medida e nenhum consumidor; uso externo do pacote é ~2 downloads/dia fora de release (ROADMAP v7 §0). | Usuário externo pedindo, registrado em issue | D-2026-11-08b |
| 36 | **P7 extensão de navegador** | Idem P6: sem demanda medida nem consumidor. | Usuário externo pedindo, registrado em issue | D-2026-11-08b |
| 37 | **E15 (CodeGraph como produto)** | Já saíra do roadmap em 14/10 (v6 §5); sem consumidor. Os números de eval continuam válidos onde foram publicados. | Consumidor que busca código pelo nox-mem | D-2026-11-08b |
| 38 | **Os dois benchmarks por método** (comparações método a método fora dos papers) | Nenhuma decisão de produto depende deles; a pesquisa segue a regra de uma pergunta por vez com orçamento (ROADMAP v7 §5). | Uma pergunta de pesquisa aprovada que precise deles | D-2026-11-08b |
| 39 | **profile-chunk** | Sem consumidor e sem medida de efeito. | Consumidor e uma pergunta medível | D-2026-11-08b |
| 40 | **Shadow do R1 (brief por recência) ligado** | R1 reprovado em 21/10 (0/523 nos dois braços, com controle positivo); manter o shadow só custa. | Nova hipótese de composição do brief, pré-registrada | D-2026-11-08b |

## 2. Q5 Cross-encoder reranker — DEFERRED (5 razões)

Por que **Q5 (Qwen3-Reranker-0.6B local via llama-server)** está deferred (não cortado):

1. **ROI claim "+15% recall" sem baseline** — W2.1 (eval harness) ainda não rodou; nDCG@10 inexistente; comparação é vibe-check
2. **Latência +200ms quebra SLA L2** (`<2s` definido em `docs/VISION.md:282`)
3. **Infra nova heavy** — llama-server + Qwen3-Reranker-0.6B comendo 2-3GB RAM na VPS Hostinger KVM 4 (compete com OpenClaw + nox-mem-api + nightly)
4. **Ranking change permanente sem shadow-mode** — viola precedente salience/section_boost + regra `feedback_shadow_mode_for_ranking_changes.md`
5. **Stack lean violation** — adiciona dep heavy (CPU/GPU inference) ao stack TS+SQLite+Gemini API atual

**Trigger pra reavaliar:** W2.1 publicar nDCG@10 baseline ≥0.6 + caso concreto de query ambígua mal-rankeada documentado + decisão arquitetural sobre llama-server local vs cloud API. Reavaliação como design-doc com shadow obrigatório 14d.

Origem: `plans/2026-04-26-clawmem-analysis.md` §3.

---

## 3. Decisões arquiteturais válidas (porque o sistema é assim)

### Search & Ranking

1. **Hybrid search é o padrão** — FTS5 BM25 + Gemini semantic + RRF (k=60, λ=0.7). Pure vector mente em recall lexical; semantic-only quebra silenciosamente. Canário `match_type:"semantic"` `*/30min` é não-negociável.
   *Origem:* `v1.5 §search`; `feedback_shadow_mode_for_ranking_changes.md`

2. **Salience formula multiplicativa** — `recency × pain × importance`. Boost multiplicativo empilhável é veneno; usar aditivo. Violação causou incident v3.4.
   *Origem:* `CLAUDE.md regra 8`; `v1.5 Fase 1.7b-b`

3. **Shadow-mode 7d obrigatório antes de aplicar ranking change** — `NOX_SALIENCE_MODE=shadow`, `NOX_SECTION_BOOST_MODE=shadow`. Validar baseline em `/api/health` antes de ativar.
   *Origem:* `feedback_shadow_mode_for_ranking_changes.md`

### Schema & Storage

4. **`chunks` é a tabela canônica** — `kg_entities`/`kg_relations` derivados via Gemini extraction. Evita 3-way drift dos silos ClawMem-style (docs+observations+KG separados).
   *Origem:* `v1.5:651`; ClawMem analysis §5

5. **Schema migrations aditivas + backfill** — v8 retention_days, v9 pain, v10 section. Sempre `ALTER TABLE ADD COLUMN` + backfill heurístico. Nunca DROP/recreate.
   *Origem:* `CLAUDE.md` schema; v1.5 §67-69

6. **Workspace memory > daily files** — `memory/entities/<type>/<slug>.md` formato 3-section (compiled/frontmatter/timeline). Ingest via `ingestEntityFile()` produz N+2 chunks com section_boost {compiled:2.0, frontmatter:1.5, timeline:0.8}.
   *Origem:* `reference_entity_file_format.md`

7. **Single ingest-router unified** — `routeIngest()` em `src/lib/ingest-router.ts` é dispatch único (entity/markdown/graphify) usado por watch/reindex/CLI/MCP. Defesa em camadas com guard `ingestFile` mantido.
   *Origem:* `reference_a2_ingest_router.md`; v1.6 Fase A2

### Operations & Safety

8. **`withOpAudit()` wrapper obrigatório em ops destrutivas** — VACUUM INTO snapshot atômico em `/var/backups/nox-mem/pre-op/`. Retention 7d, ACL 0600, dir 0700, symlink-aware via realpathSync.
   *Origem:* `CLAUDE.md regra 15`; `reference_a1_op_audit_module.md`

9. **`ops_audit` append-only (CWE-693)** — triggers `trg_ops_audit_no_delete` + `trg_ops_audit_terminal_immutable` ABORT em DELETE/UPDATE de status terminal.
   *Origem:* `audits/2026-04-26-W2-cleanup.md` W2-1

10. **`closeDb()` pertence ao caller, NUNCA mid-function** — singleton lifecycle = CLI handler / daemon startup / test setup. Nunca dentro de função wrapped por context manager (withOpAudit, withTransaction, etc).
    *Origem:* `feedback_closedb_mid_function_invalidates_withopaudit.md`; B2 lesson 04-26

11. **`--dry-run` ou `withOpAudit()` obrigatório em** reindex/consolidate/compact/crystallize/kg-prune. NOX_ALLOW_NO_SNAPSHOT=1 só emergencial.
    *Origem:* `CLAUDE.md regra 15`

12. **Validar features com DB state, não logs alone** — graph-memory rodou zombie 4 dias porque afterTurn logs fired mas gm_messages stayed empty. Sempre query persistent state directly.
    *Origem:* `feedback_validate_features_with_db_not_logs.md`

### OpenClaw / Anthropic Max OAuth (schema canônico v.29 pós-2026-05-01)

13. **Anthropic via Max OAuth = zero-cost backend** — provider `anthropic` (`baseUrl: https://api.anthropic.com`) com auth-profile `anthropic-max` usa subprocess CLI Claude que lê **só** de `.credentials.json` (NÃO env var `CLAUDE_CODE_OAUTH_TOKEN` conflitante). `chattr +i` após `setup-token`. Fallback chain canônica = `[openai-codex/gpt-5.5, gemini/gemini-2.5-pro]` (sem duplicar primary; provider `claude-cli/*` foi removido em v.26 — usar `anthropic/<model>`).
    *Origem:* `CLAUDE.md regra 5` (reescrita 2026-05-01); audits sessão de 2026-05-01

14. **Editar `openclaw.json` via `openclaw config set`, NÃO `jq + mv`** — gateway tem in-memory canonical state que sobrescreve edits manuais no startup.
    *Origem:* `CLAUDE.md regra 5`; `feedback_openclaw_config_set_required_for_persistence.md`

15. **`agentRuntime.id` deve ser `pi` (não `claude-cli`)** — schema v.26 removeu provider `claude-cli`. `agentRuntime.id = "claude-cli"` causa erro `Requested agent harness "claude-cli" is not registered` em crons isolated. Fix universal: `for i in 0..6: openclaw config set agents.list.$i.agentRuntime.id pi`.
    *Origem:* fix sessão 2026-05-01 (vectorize-weekly broken 7+ dias)

16. **OpenClaw v.24 NÃO atualizar até .25 stable** — bug #71957 (claude-cli harness race) deprecou choiceId; fix em .25-beta.4. Defesa: `oc-upgrade <version>` orchestrator com pre-flight check + auto-rollback.
    *Origem:* `feedback_openclaw_24_breaks_claude_cli_harness.md`; commit `3b9e23c` (referência histórica — schema mudou em v.26+)

17. **Sessions.json filtrar pós-mudança model.primary** — `jq 'with_entries(select(.value.model | startswith("claude-")))'` ou reset `{}`. Sem isso, sessions stuck em fallback model.
    *Origem:* `CLAUDE.md regra 11`

### Models & Costs

18. **Modelo Gemini default = `gemini-2.5-flash-lite`** — `flash` estoura quota 3M/d; `2.0-flash` deprecated jun-2026; KG extraction usa flash full enquanto volume baixo.
    *Origem:* `CLAUDE.md regra 4`; `feedback_model_selection_for_agent_infra.md`

19. **No secrets in git — ever** — API keys, tokens, creds só em `.env` (perms 0600). Run regex grep before commit. Aplica a todos repos incl. private.
    *Origem:* `feedback_no_secrets_in_git.md`; `feedback_no_hardcoded_secrets.md`

20. **Per-agent heartbeat só nas 6 personas** — main agent NUNCA heartbeat (gera "Unknown Channel" persistente). nox/atlas/boris/cipher/forge/lex.
    *Origem:* `CLAUDE.md regra 14`

### Evolution rules

21. **Wave gating métrico (não calendário)** — Wave 1→2 gated em ≥80% rels classificadas + 7d shadow. Wave 2→3 em nDCG baseline publicado.
    *Origem:* v1.6 §7

22. **Cross-Agent via SOUL.md (não algorítmico)** — over-engineering para 6 agentes; group routing rejeitado filosoficamente. `cross-search` cobre ad-hoc.
    *Origem:* v1.5 Decisão 4

---

## 4. Lições críticas (incidents resolvidos)

**2026-06-04 (Session Priming day):**
- **Watcher de ingest SEM allowlist ingere lixo** — `_retired/` inteiro (5.6k chunks) entrou via inotifywait sem exclusões; guard case/esac no loop (`--exclude`/`--include` do inotifywait são mutuamente exclusivos). DELETE de limpeza em chunks NÃO roda no sqlite3 CLI (`no such module: vec0`) — usar better-sqlite3 + sqliteVec.load.
- **429 Gemini "prepayment depleted" é por PROJETO** — key nova não recarrega saldo; testar key direto no endpoint Google isola billing de bug em 1 comando. Key formato `AQ.` autentica via `?key=`/`x-goog-api-key`, não Bearer.
- **Disciplina "esperar dados" é pra SCORING de search (regra #5)** — defeito objetivo em camada de seleção/apresentação (near-dups, união de pools) itera no mesmo dia. Brief v1.2 shipped horas após o gate F3.
- **Gates humanos pagam:** "por que 69k?" → corpus pollution descoberta; "pergunta ao Nox" → agent main sem brief (PR#6) + 2 defeitos de conteúdo (v1.2).

| Data | Incident | Root cause | Mitigação aplicada | Memory feedback |
|---|---|---|---|---|
| 2026-04-26 | OpenClaw v.24 quebrou produção (~10min downtime) | Bug #71957 race condition: channels.startup() fired BEFORE anthropic plugin registers claude-cli harness | Rollback .24→.23 via `rollback-zero-downtime.sh`. **Sistema upgrade defense** (ckpt + improvements + watcher + oc-upgrade orchestrator) construído pra prevenir | `feedback_openclaw_24_breaks_claude_cli_harness.md` |
| 2026-04-26 | 6 zombie ops_audit rows + B1 reaper coverage gap | `closeDb()` mid-function em `_reindexImpl` invalidou `withOpAudit` final UPDATE | Removido closeDb mid-function; `reapZombies()` no preAction hook | `feedback_closedb_mid_function_invalidates_withopaudit.md` |
| 2026-04-26 | Audit triplo: 7 HIGH security/code follow-up | snapshot dir 0755 + DB 0644 world-readable; UUID 32-bit; secret leak em ops_audit | realpathSync.native; UUID 128-bit; statSync TOCTOU; `scrubSecrets()` redact | `audits/2026-04-26-7highs-followup-fix.md` |
| 2026-04-25 | Section/retention metadata wipe via reindex (~12min recovery) | `reindex.ts DELETE+ingestFile` genérico ignorou `ingestEntityFile`; OpenClaw end-of-day cron rodava reindex full diário | Guard em `ingestFile` rota entity files via `ingestEntityFile`; cron step 11 reindex→consolidate; user-systemd órfão killed | `feedback_reindex_must_route_entity_files.md` |
| 2026-04-23 | `openclaw models auth login` overwrite (fratricide loop) | Comando remove entries `agents.defaults.models` + reinstala node_modules (destrói monkey-patch #62028) | Reapply automatizado `/root/reapply-monkey-patch.sh`; CLAUDE.md regra 6 atualizada | `feedback_openclaw_models_auth_login_removes_registry.md` |
| 2026-04-23 | graph-memory zombie DONE 4 dias | Plugin v1.5.8 esperava hook `ingest()` que OpenClaw 2026.4.21 não chama mais | Patch local em afterTurn → `for (const m of newMessages) ingestMessage(...)` | `feedback_validate_features_with_db_not_logs.md` |
| 2026-04-21 | Gemini + Perplexity keys exposed/revoked | Hardcoded `apiKey` em 7 JSONs + ingested chunks + backups | Migração completa pra envsub `${VAR}`; gitleaks pre-commit global | `feedback_no_secrets_in_git.md` |
| 2026-04-20 | Gemini 2.5 Flash quota blowout | Default era flash full (3M/d quota); concomitante Anthropic burn oculto | Default → flash-lite; routing per-agent; agent-infra tasks lock em flash-lite | `feedback_model_selection_for_agent_infra.md` |
| 2026-04-20 | Gateway fratricide Issue #62028 (~6h downtime) | `cleanStaleGatewayProcessesSync` mata gateway autoritativo | Monkey-patch return `[]`; wrapper imutável `chattr +i`; reload.mode=off | `CLAUDE.md regra 6` |

---

## 5. Constraints arquiteturais permanentes

Lista de constraints que **NÃO mudam sem ADR explícito**:

- `bootstrapMaxChars` limit on system prompt budget (graph-memory R7 ≤30K tokens compression target)
- Salience formula multiplicativa: `recency × pain × importance` (sem empilhamento aditivo de boosts)
- `ops_audit` append-only via triggers (CWE-693): DELETE blocked, UPDATE blocked em status terminal
- Single memory plugin (graph-memory only); não adicionar segundo sem ADR
- `chunks` é tabela canônica única; `kg_entities`/`kg_relations` são derivados, não silos paralelos
- Vocabulário `relation_reason` enum CLOSED 7 valores (`mentions/owns/decides/depends/derives_from/contradicts/supersedes`); nunca free-form
- 16 MCP tools cap (não escalar para 30+); capabilities crescem via search quality
- `superseded_by` imune a TTL/Smart Forgetting (preserva histórico)
- Trigger `trg_chunks_delete_cascade` nunca remover (DELETE chunks → limpa vetores)
- `nox-mem-api` SEMPRE em :18802 via env `NOX_API_PORT`; nunca hardcode
- Node.js wrapper bash `/usr/bin/node` → `node.bin --no-warnings` (sem isso DEP0040 crashloop)
- `chattr +i ~/.claude/.credentials.json` após setup-token (CLI auto-trunca em ~8h sem isso)
- Snapshot pré-op ACL 0600, dir 0700, retention 7d, ALLOWED_PREFIXES `/var/backups/` ou `/root/.openclaw/`
- Free space check `statfsSync` ≥2x DB size antes de VACUUM INTO (DoS prevention)
- Schema invariants canary `*/15min` Discord alert (5 invariants ativos)
- Backup-all daily 02:00 retention 7d (NÃO substitui pre-op snapshot)
- `agents.defaults.models` jamais editado removendo entries
- `--dry-run` ou `withOpAudit()` obrigatório em reindex/consolidate/compact/crystallize/kg-prune
- Logs e DB state ambos validados antes de marcar DONE (log-only validation = fake-green)
- PT-BR "você" not "tu" (registro Brasil/Hotmart NOX-Supermem audience)
- Vault Obsidian view-only com excludes locais (themes/plugins/snippets/community-plugins/appearance/graph.json)

---

## 6. Append log (decisões pontuais por data)

### 2026-04-27
- **Consolidação documental** — criados ROADMAP.md + DECISIONS.md + HANDOFF.md como single source of truth. Move 25 plans/ + 9 handoffs/ pra `_archive/` (referência histórica).
- **Recalibração de horas v1** (manhã) — todos estimates aplicaram velocity ingênua (~0.4× uniforme).

### 2026-04-27 (tarde — review triplo + sistema unificado)
- **Sistema unificado de IDs F/E/R/P/G/D** substitui 6+ namespaces (A/B/W/Q/Fase/Phase/Wave/Bloco). Cross-ref em ROADMAP.md §8.
- **Review triplo aplicado** (architect + critic + architect-reviewer) — 14 mudanças no ROADMAP:
  - **F09 off-site backup** adicionado P0 (architect: gap crítico — single VPS = disk failure apaga 7.3k chunks; rclone B2/R2 1h)
  - **F10/F12/F13/F14** gaps adicionados (observability dashboard, Gemini SPOF playbook, cost projection alt, DR drill trimestral) — ~~F16~~ telegram rollback bot moved 2026-05-03 → openclaw-vps/infra (escopo plataforma, não memória)
  - **R01 dividido em R01a/R01b/R01c** (skeleton Maio + curation Jun-Jul + baseline) — antecipação por architect-reviewer pra baseline-first antes de E05 mudar ranking
  - **E03/E04 (A6/A7) dividido em implement/activate** — captura latência shadow 7d wall-clock (critic apontou: viola própria regra `feedback_shadow_mode_for_ranking_changes.md`)
  - **Velocity bucketada** (greenfield 0.7×, hardening 0.4×, cognitive floor não comprime) — critic apontou: 0.4× uniforme em curadoria 50 queries é fantasia
  - **Capacity recalibrada** 6h/sem realista × 22 sem = 132h (era 10h/sem × 5 meses = 50h fantasia); margem incident 5h → 20h baseado em histórico (4 incidents 2 dias 04-25/26)
  - **D02 promovido CUT → DEFERRED** (W3.2 plugin hooks): pré-req arquitetural pra multi-tenancy P01, não cortar permanente
  - **D01 trigger antecipado** (Q5 reranker): "2 PRs com query mal-rankeada documentadas" como early trigger além do R01c
- **Reorganização professional do repo:**
  - `paper/` ← top-level (era em `archive/`)
  - `docs/VISION.md` ← renomeado de `nox-neural-memory.md` (convenção)
  - `docs/ARCHITECTURE.md` ← NOVO (system design + ASCII diagrams)
  - `docs/RUNBOOKS.md` ← NOVO (10 incident playbooks RB-01 a RB-10)
  - `docs/CONTRIBUTING.md` ← NOVO (standards + PR process + AI assistant rules)
  - `README.md` ← reescrito profissional (badges + arch diagram + doc map)
- **NÃO foi mudado:** decisões arquiteturais §3, constraints §5, lições §4 — todos permanecem válidos.

### 2026-04-26
- **OpenClaw upgrade defense system** construído (commit 3b9e23c) — 4 sprints: ckpt + improvements manifest + release watcher + oc-upgrade orchestrator. Commit pushed origin/main.
- **NÃO atualizar OpenClaw para .24** até .25 stable — bug #71957 confirmado.
- **Audit triplo aplicado** — 4 reviewers paralelos detectaram 47 findings; 11 HIGH fechados em 2 commits; 11 MEDIUM/LOW Wave 2 fechados.
- **Fase 4 Obsidian view-only DONE** (era POST-GATE 05-02+; antecipado).

### 2026-04-25
- **Roadmap v1.6 promovido canônico** — 4 rodadas de revisão (architect, critic, planner, architect-reviewer + segunda rodada técnica).
- **Bloco I A0-A5 100% DONE** em 1 dia.
- **Regra #15 adicionada CLAUDE.md** — "reindex/consolidate/crystallize só com `--dry-run` OU snapshot atômico".

### 2026-04-26 (ClawMem analysis decision)
- **5 candidates promovidos a CANDIDATE** (não committed) — A6, A7, W1.5, W2.2, Q5
- **NÃO bumpar v1.6→v1.7 nem v14→v15** — subagents leriam Q1-Q5 como decididos
- **4 NÃO FAZEMOS adicionados** (Phase 3 deductive synth, Phase 4 worker, heavy-lane worker, silos schema)

### 2026-04-27 (Sprint A1 — backfill ingestão pré-R01a)
- **Re-ordering decision:** ingestão massiva ANTES de R01a, motivada por 3 razões:
  1. Curadoria R01b (50 golden queries, 8-10h cognitive floor) ficaria stale se corpus crescer 50% depois
  2. Baseline R01c em corpus parcial vira obsoleto assim que Tier 2/Tier 3 completarem
  3. E07 impact + E10 consolidation precisam do grafo completo pra blast radius correto
- **Trade-off aceito:** G01 baseline 7d shadow pode shift 2-3 dias se distribuição salience mudar significativamente pós-A1. Não é catástrofe, é ajuste de cronograma.
- **Sprint A1 Fase 1 — graphify-ingest 9 repos com graphify-out já gerado:** +1.046 graph_nodes (Future-Farm 34 + GalapagosApp 150 + Granix-App 163 + agent-hub-dashboard 240 + daily-tech-digest 112 + memoria-nox 50 + nox-supermem 56 + projeto-ai-galapagos 147 + sao-thiago-fii 94)
- **Sprint A1 Fase 2a — clone+ingest 7 repos pequenos:** +304 chunks (biolab-ai, curso-ai, posts-linkedin, grancoffee, superfrio, fake-news-check, claude-project-template)
- **Sprint A1 Fase 2b — Claude workspace scope curado (Plano A):** +17.714 chunks de 1.356 md (docs+agents+skills+commands+Projetos)
- **Scope cuts deliberados:**
  - **SKIP `_retired/` 502 md** — deprecated/arquivado, ruído
  - **SKIP `prompts/` 43 md** — baixo signal-to-noise
  - **SKIP `powerpoint-templates` 114MB** — visual content, gated Tier 3 OCR (E12 opcional)
  - **SKIP `nox-workspace` 257MB** — scope decision posterior (config + skills + agents misturados)
- **Implicação F09:** off-site backup vira mais crítico (DB +38%: 318MB → ~440MB). Re-priorizar quando voltar atenção pós-G01.
- **Implicação watcher:** inotifywait race em `git clone` rápido (15 md files perdidos no event stream); ingestão manual via `nox-mem ingest` foi necessária. Não é regressão, é limitação conhecida do filtro `--include`.
- **Não-mudança intencional:** `_retired/` ficará permanentemente excluído mesmo em re-runs (ruído arquivado).
- **Sprint A3 — Mac local Claude/Projetos delta (mesmo dia):** +863 chunks via rsync `~/Claude/Projetos/agent-orchestrator/` → shared/imports/ (106 md). Único projeto local-only que não duplica shared/imports/<repo>/.
- **A3 scope cuts:**
  - SKIP A2 (`~/Desktop/*`) — usuário declarou "transitório"
  - SKIP outros 240 md de `~/Claude/Projetos/*` — duplicariam shared/imports/<repo>/ já ingestado (memoria-nox, Granix-App, nox-supermem, etc)
- **Sprint A4 — ~/Documents office files (mesmo dia):** +2.469 chunks via rsync seletivo docx+xlsx+pptx + conversion pipeline expandido
  - 6 dirs sincronizadas: NUVIVI, PPR, PESSOAL, CONTRATOS, BANCOS, EMPRESAS Cont
  - 972 xlsx → md (libreoffice-calc → csv → markdown wrapper) → +1.860 chunks
  - 81/83 pptx → md (markitdown, Microsoft Python) → +609 chunks
  - 6 docx idempotent updates
  - **Stack expandido permanentemente:** `libreoffice-core/calc/impress` + `markitdown[pptx]` (PyPI 0.1.5)
  - **markitdown adotado oficialmente** — substitui libreoffice-impress que tem filter txt missing; cobre PPTX/PDF/DOCX/XLSX/Images-OCR/Audio/HTML/CSV/JSON/XML/ZIP/EPubs. Future: avaliar substituir todo pipeline (libreoffice + pandoc) por markitdown unified
  - SKIP fotos/videos (não-textual em ~/Documents) — usuário declarou
- **F09 off-site backup REJEITADO permanentemente** — VPS Hostinger nativo basta. User declarou 2x ("já disse, VPS tem backup", "não vamos gastar tempo e espaço nisso"). Não sugerir mais como next action mesmo quando DB cresce.
- **Sprint A5 — Pipeline unified (mesmo dia):** `convert-office-to-md.sh` refatorado pra markitdown primary + fallback. `pdf-batch.sh` standalone reusável em `/root/.openclaw/scripts/`. Idempotente.
- **Sprint A6 — PDF batch Tier 2 antecipado (mesmo dia):** +19.602 chunks de 4.494 PDFs `~/Documents` (NUVIVI 546 + PPR 1807 + PESSOAL 1163 + CONTRATOS 689 + BANCOS 142). 1.444 text-layer convertidos com sucesso; 781 scanned/imagem descartados (esperam OCR Tier 3 / E12).
- **Lições incident A6 (3 tentativas):**
  - **Tentativa 1:** SSH command com `nohup ... &` — parent-shell death matou children apesar nohup. Lesson: `disown` necessário ou usar systemd-run/tmux
  - **Tentativa 2:** systemd-run com bash inline — `${f%.pdf}` interpretado como env var pelo systemd quoting hell. Lesson: scripts standalone em arquivo, NÃO inline em systemd-run
  - **Tentativa 3:** Watchdog próprio (`pdf-batch-watchdog.service`) — pgrep regex falsa positiva spawnou 69 markitdown simultâneos, sufocou VPS (load 22, OOM-like comportamento). Lesson: NÃO escrever watchdog próprio se systemd-run + Restart=on-failure resolve
  - **Tentativa 4 (final ✅):** `tmux new-session -d` chamando script standalone. Estável, sobrevive SSH disconnect, sem complexidade extra.
- **Adoção markitdown ampliada:** `markitdown[pdf,docx,xlsx,pptx]` instalado. PDF batch 2.66s/PDF média sem OCR. OCR (precisa OpenAI key) fica gated em E12.
- **Resultado total dia 2026-04-27:** corpus triplicou (20.831 → 62.836 chunks, DB 318MB → 1.016 GB). Pré-R01a baseline em corpus completo cumprido.

### 2026-05-01 (G02 section_boost activation + design specs paralelos)
- **G02 ✅ APLICADO** — `NOX_SECTION_BOOST_MODE=shadow → active`. Análise telemetria 7d pré-decisão: 1.578 events.
  - **compiled** n=1252 (79%), mean delta +100.32% (boost 2.0× efetivo, dentro de 1% do target)
  - **frontmatter** n=315 (20%), mean delta +48.94% (boost 1.5× efetivo, dentro de 1% do target)
  - **timeline** n=11 (0.7%), mean delta -17.45% (boost 0.8× = demote intencional documentado)
  - Decisão: ativar todos 3 boosts conforme schema v10. Timeline n=11 é statistically insignificant mas o boost é design choice (timeline = history não deve dominar compiled truth).
  - Backup pré-mudança: `/root/.openclaw/.env.bak-pre-section-boost-active-20260501-203152`. Rollback documentado.
- **G03 ✅ DONE** — 3 source files (`memory/{projects,decisions,lessons}.md`) arquivados como `.archived-20260502`. 8 chunks órfãos restantes (lessons=4, decisions=2, projects=2) cleanup deferido pro consolidate noturno (cron 02:00) — sqlite3 CLI direto não consegue deletar (módulo `vec0` não loaded em standalone, trigger cascade falha). Lição: cleanup orphans só via app context (better-sqlite3 com extension), nunca via sqlite3 standalone.
- **Specs E03a + E04a CRIADAS** — `specs/2026-05-01-E03a-spo-injection.md` (vault-facts block via KG, 1.5h impl) + `specs/2026-05-01-E04a-focus-boost.md` (focus set/clear/get com cache file TTL 7d, 1.5h impl). Ambas zero-mudança schema, env-var driven shadow→active per regra `feedback_shadow_mode_for_ranking_changes.md`.
- **R01a re-validado** — spec 04-27 está pronta pra execução Maio (5h). Schema target será **v11** se R01a executar antes de E05; v12 se depois. Decisão pragmática: **R01a primeiro = v11** (E05 está gated em R01a baseline, ordem natural).
- **E02 audit revisado** — gap real ≠ estimativa: **954 PDFs (não 2.269)**. Cobertura A6 = 3.541/4.495 = 79%. Distribuição gap: PPR 372 / PESSOAL 250 / CONTRATOS 171 / EMPRESAS Cont 83 / NUVIVI 55 / outros 23. Size analysis: ~585 recuperáveis (text-layer 100KB-10MB), ~307 OCR-only (<100KB ou >10MB).
- **E02 retry B-target IN-PROGRESS** — decidido escopo cirúrgico (NUVIVI+CONTRATOS = 226 PDFs) ao invés de retry completo (954). Motivação: alta priority business (Filings-SEC + contratos sociais), 3-4h I/O bound em background não-conflitante com R01a, validação real do retry pattern antes de commit dos 954.
  - Sample primeiros 8 NUVIVI: todos SCANNED <100ch (contratos sociais escaneados, Side Letters, alterações). Recovery rate baixa esperada pra NUVIVI; CONTRATOS depois dirá efetividade real.
  - Path canônico: `/root/.openclaw/workspace/memory/mac-docs/` (consistente com source_file no DB).
  - Script standalone tmux per regra `feedback_long_running_batch_use_tmux.md` (lições incident A6).
- **E02 escopo revisado:** marcado IN-PROGRESS; gap residual (~728 PDFs PPR+PESSOAL+size-rejected) movido pra E12 OCR (Tier 3). E12 escopo expandido pra cobrir gap.
- **Lição cleanup orphans:** `sqlite3` CLI standalone NÃO consegue triggers que dependem de extensions runtime-loaded (vec0/sqlite-vec). DELETE em chunks falha em "no such module: vec0" porque `trg_chunks_delete_cascade` referencia `vec_chunks`. Caminho correto: app context (better-sqlite3 com extension) ou esperar consolidate noturno.

### 2026-05-01 (noite extra — bug fixes)
- **Cleanup 8 chunks órfãos G03 ✅** via better-sqlite3 (`node -e "require('./dist/db.js').getDb().prepare('DELETE FROM chunks WHERE source_file IN (...)').run()"`). DB 62.927 → 62.919. vec_chunks cascade-deleted. Confirmado caminho correto pra orphan cleanup operacional.
- **PRAGMA user_version aligned 0 → 10 ✅** — F14 DR drill expôs que `PRAGMA user_version=0` enquanto `meta.schema_version=10`. Análise: NÃO É BUG SCHEMA — é inconsistência de fonte. nox-mem usa `meta.schema_version` como source-of-truth canônico (via `ensureSchema` em db.ts); `PRAGMA user_version` é só sentinel usado em `op-audit.safeRestore()` pra validar schema mismatch durante restore. Bumpado pra 10 manualmente via `sqlite3 ... "PRAGMA user_version = 10"`. Backup `/var/backups/nox-mem/pre-bump-pragma-20260501-211006.db`. Future ops_audit registrará `schema_user_version=10` corretamente. R01a impl bumpa pra 11/12 em `migrateToV11/V12` normais.
- **op-audit-e2e bug ✅ FIXED** — `src/db.ts:7` patched pra honrar `process.env.NOX_DB_PATH` (priority: NOX_DB_PATH > OPENCLAW_WORKSPACE > __dirname fallback). Test setupDb refeito: era CREATE TABLE chunks com schema v1 minimal que entrava em conflito com migrations cumulativas v3+ (source_date, pain, section adicionados). Solução: deixar ensureSchema do getDb() construir schema v10 completo, depois INSERT samples via SQL direta. **27/27 tests pass** (retention 20 + op-audit-e2e 7). Backup `src/db.ts.bak-pre-noxdbpath-20260501-211042`. Build redeployado, prod nox-mem-api restarted health OK.
- **Lição test setup vs migrations cumulativas:** test que cria tabela manualmente conflita com schema migrations idempotentes (CREATE TABLE IF NOT EXISTS encontra tabela pré-existente sem colunas que migrations v3+ esperam). Padrão correto: deixar app code construir schema (via getDb() → ensureSchema), test só insere data sample.

### 2026-05-04 — Paper publication: decisões D23–D27

#### D23 — BGE-M3 cortado; multilingual-e5-base substituto como dense baseline
- **Decisão:** Pular `BAAI/bge-m3` (568M params) como dense baseline no paper; usar `intfloat/multilingual-e5-base` (278M params, 768d).
- **Por quê:** BGE-M3 testado em CPU 2026-05-04: throughput = 0.3 chunks/s → 55h ETA pra 61K chunks. Inviável overnight. multilingual-e5-base = 2.8 chunks/s → ~5.5h, coberto em batch noturno. Corpus PT+EN é mix-aware com multilingual-e5.
- **Trade-off aceito:** -5–10% qualidade máxima vs BGE-M3 full-recall, mas dense baseline ainda competitivo em BEIR e suficiente pra paper contribution.
- **NÃO FAZEMOS:** rodar BGE-M3 em CPU (55h = impraticável); cogitar Modal cloud GPU a menos que reviewer exija comparison específica em revisão pós-submit.
- *Origem:* sessão 2026-05-04; NÃO FAZEMOS §1 itens 21+24.

#### D24 — Pain ablation deferred pós-submit arXiv
- **Decisão:** Ablation completa de pain (pain=1.0 uniform vs valores reais) deferred pós-submit 2026-05-19. Baseline pós-incident medido: nDCG@10 = 0.2689 (n=6).
- **Por quê:** Ablation requer 2× restart de `nox-mem-api` em prod (DB swap pra TEMP DB com pain=1.0 → eval → restore). Janela ~2min downtime precisa de autorização explícita separada. Paper §5.5 permanece íntegro: design contribution de pain-weighted salience não depende de ablation para o submit — ablation fortalece mas não é pré-requisito.
- **Trade-off aceito:** §5.5 marcado "deferred future work" em vez de "confirmed via ablation". Diferencial #1 (pain-weighted salience) permanece como design contribution com baseline empírico.
- **NÃO FAZEMOS:** restart prod sem janela autorizada explicitamente; omitir pain do paper por ablation incompleta (baseline empírico é suficiente).
- *Origem:* sessão 2026-05-04; NÃO FAZEMOS §1 item 22.

#### D25 — Cross-agent retrieval-level quantification deferred (E12-followup)
- **Decisão:** Cross-agent quantification confirmada no nível de storage (99.92% chunks compartilhados); retrieval-level (% queries com top-1 hit cross-agent) deferred até E12-followup migration.
- **Por quê:** `search_telemetry` não tem coluna `requesting_agent` (sketch nunca deployado). Adicionar = 1h impl + mínimo 2 semanas aguardando telemetria popular. Bloqueia submit por insuficiência de dados. Storage-level claim é empiricamente forte e suficiente pra §5.6.
- **Trade-off aceito:** §5.6 apresenta 99.92% storage-level + marca retrieval-level quantification como "future work". Não enfraquece a contribuição de cross-agent memory sharing.
- **NÃO FAZEMOS:** retrofit migration ad-hoc só pra paper sem ciclo de teste de 2 semanas; remover §5.6 por falta de retrieval-level data.
- *Origem:* sessão 2026-05-04; NÃO FAZEMOS §1 item 23.

#### D26 — LICENSE MIT confirmado
- **Decisão:** MIT license adotada pro repo `memoria-nox`. Apex: Luiz Antonio Busnello.
- **Por quê:** Maximiza adoption, permissivo, padrão em research projects e papers técnicos. Compatível com integração em OpenClaw (privado) e NOX-Supermem (comercial) sem restrições copyleft.
- **NÃO FAZEMOS:** AGPL ou qualquer copyleft — audience é mista research + commercial; copyleft restringiria integração nos repos privados do ecossistema.
- *Origem:* sessão 2026-05-04; NÃO FAZEMOS §1 item 27. Cross-link: `docs/VISION.md` §licensing.

#### D27 — Submit timing: arXiv 2026-05-19 Tuesday 09:00 ET; blog Wednesday; HN Thursday
- **Decisão:** arXiv submit Tuesday 2026-05-19 09:00 ET. Blog post Wednesday 2026-05-20. HN "Show HN" Thursday 2026-05-21 09:00 ET.
- **Por quê:** Tuesday é peak de visibilidade no feed arXiv (menor competição que Monday + maior que Wednesday). HN Thursday tech audience peak pra "Show HN". Blog Wednesday dá buffer de 1 dia pra rascunho do top comment HN e link canonical externo.
- **Trade-off aceito:** Uma semana de lead time pós-E05 Phase 1 (schema v12 concluído 2026-05-04). E05 Phase 2 + paper final writing em paralelo na semana de 2026-05-12.
- **NÃO FAZEMOS:** submit Friday/weekend (baixo engagement arXiv + HN); submit sem blog (HN thread precisa de link externo canonical, arXiv link direto não converte em discussão de produto).
- *Origem:* sessão 2026-05-04; NÃO FAZEMOS §1 itens 25+26. Cross-link: `docs/ROADMAP.md` §paper-publication gate.

#### D28 — multilingual-e5-base baseline: gemini-embedding-001 permanece canonical
- **Decisão:** Não trocar embedding primário para multilingual-e5-base. gemini-embedding-001 (3072d) permanece canônico.
- **Resultados E5 baseline** (n=60 golden, 3-run replicado): nDCG@10=0.3070, MRR=0.3720, Recall@10=0.3708, Precision@5=0.1067. Custo: ~6h embed CPU 8-core, cache 162 MB, eval <1s pós-cache.
- **Comparação:** hybrid (gemini) 0.5213 vs E5 0.3070 = +0.2143 (1.7× lift). Hybrid vence 5/8 categorias. E5 vence 2/8 narrow (cross-agent +0.013, temporal +0.017) dentro do MOE.
- **Por quê:** Lift 1.7× supera redução de custo 12×. Robustez por categoria favorece hybrid. Margens E5 em cross-agent e temporal são estatisticamente insignificantes.
- **NÃO FAZEMOS:** trocar embedding primário (item 28 §1). E5 fica como baseline paper (dense comparison), não como runtime.
- *Origem:* sessão 2026-05-04 sprint W2; NÃO FAZEMOS §1 item 28. Resultados: `paper/publication/results/E02-E5-multilingual-baseline-summary.md`.

#### D29 — BM25 recall ceiling é a constraint dominante; pain permanece modulador secundário
- **Decisão:** pain dimension mantida como modulador secundário pós-RRF; NÃO promovida a multiplicador BM25 pré-fusão.
- **Resultados E10** (pain ablation): hybrid Δ=+0.0065 NOT_SIGNIFICANT (n=31); FTS-only Δ=0.0000 (n=31), Δ=+0.0061 (n=60) INSIGNIFICANT. Calibration test 4 distribuições (real/uniform/bimodal/log-scale): H1+H2+H3 REFUTED.
- **Q55 case study:** Δ=+0.349 em regime narrow tied-semantic — pain é real mas regime-bound.
- **Root cause real:** BM25 RECALL CEILING — 92% (55/60) das golden queries falham em surfaçar gold via lexical retrieval, independente de calibração de pain. Pain não pode compensar ausência de match lexical.
- **Por quê:** Efeito de pain é real mas confinado ao regime onde BM25 já rankeia o gold (Q55). Promover pain a pré-fusão não resolve o teto de recall. Re-posicionamento de pain como post-RRF re-ranker é trabalho futuro aberto.
- **Trade-off aceito:** pain contribution documentada como regime-bound em §5.5. Não enfraquece o design contribution.
- *Origem:* sessão 2026-05-04 sprint W2. Resultados: `paper/publication/results/E10-pain-ablation-hybrid-results.md`, `E10-pain-ablation-fts-only.md`, `E10-pain-calibration-test.md`.

#### D30 — LOCOMO adotado como segundo benchmark third-party (§5.2)
- **Decisão:** LOCOMO é o segundo benchmark externo no paper §5.2, ao lado de BEIR TREC-COVID.
- **Adapter:** `paper/publication/baselines/locomo_eval.py` — stdlib SQLite FTS5, ~250 linhas. Schema correto: snap-research/locomo (NÃO snap-stanford), CC BY-NC 4.0.
- **Resultados** (n=100 stratified seed=42): FTS5 nDCG@10=0.2810.
- **Cross-corpus ratio:** LOCOMO FTS5 0.281 vs golden FTS5 0.012 = 23× — confirma que nosso corpus é harder (conversacional + multi-agente vs benchmark limpo).
- **Por quê:** Fecha diretamente o crítico C5 (single-corpus). Benchmark de memória conversacional alinha com o framing do paper melhor do que TREC-COVID retrieval-only. 23× ratio é resultado narrativo forte pra §5.2.
- **Trade-off aceito:** LOCOMO é FTS5 baseline (não dense), mas suficiente pra claim de robustez cross-corpus.
- *Origem:* sessão 2026-05-04 sprint W2. Resultados: `paper/publication/results/E04-locomo-summary.md`.

### 2026-05-10 — E14 retrieval evolution roadmap (post-R03): decisões D31–D33

#### D31 — E14 retrieval evolution roadmap arquivado (post-R03)
- **Decisão:** Roadmap multi-alavanca (A1+A2+D+E-lite-2 + addendums latency/schema/parking-lot) arquivado como spec E14, execução pós-R03 (20 mai 2026+). Spec canonical: `specs/2026-05-10-E14-retrieval-evolution.md`.
- **Origem:** 3 rodadas iterativas de proposta Forge (v1→v2→v3), 5 refinamentos pós-v2, 3 addendums consolidados.
- **Baseline:** Hybrid nDCG@10 = 0.699 (eval recente). Target overall: 0.750-0.780. Target cross-language sub-eval: ≥0.85 do overall.
- **Pré-requisito absoluto:** golden set expansion n≥30 (semana 20-23 mai, LLM-assisted, ≥10 cross-language + ≥5 incidentes). Sem isso, qualquer ganho <10% é ruído estatístico (n=5 atual não tem poder).
- **Sequência decidida:** golden set → análise composição (recall zero vs parcial) → E-lite-2 ou A2+D primeiro (depende da composição) → shadow 7d entre ativações → ablation incremental → medir gap.
- **NÃO FAZEMOS:** começar antes de R03 submit (19 mai). Reordenar antes de medir composição do golden set. Implementar F self-hosted (D01-v2 OOM, hardware bloqueado).
- *Origem:* sessão 2026-05-10. Cross-link: `docs/ROADMAP.md` §sprint-pos-R03, `docs/HANDOFF.md` §retomada.

#### D32 — Caminho B (pain-augmented embedding) DEFER para Q3 2026 com gate quantitativo
- **Decisão:** Caminho B deferred para Q3 2026, **não cut**. Pain-augmented embedding altera o vetor em si (vs E-lite-2 que ataca lexical, A2 que amplia pool denso) — proposta de valor distinta, vale preservar pra reabrir condicionalmente.
- **Gate quantitativo de reativação** (após A+D+E completos + golden set expandido):
  - Se cross-language sub-eval mostrar chunks high-pain com recall **< 70% do overall:** B vira **prioridade Q3** (pain embedding ataca representação que anchoring não cobre)
  - Se cross-language sub-eval **≥ 85% do overall:** B vira **cut permanente** (A+D+E resolveram sem re-ingestão)
  - Faixa intermediária (70-85%): caso-a-caso com Cohere fallback antes de B
- **Custo se reativado:** ~8.3M tokens Gemini (3 dias quota Flash com batching), schema migration v.31 (campo `embedding_variant`), shadow A/B duplica custo Gemini (16.6M tokens vs 8.3M solo).
- **NÃO FAZEMOS:** cut permanente sem medir cross-language sub-eval. Reabrir B antes de A+D+E completos (B é redundante se pool + anchoring resolverem).
- *Origem:* sessão 2026-05-10. Spec: `specs/2026-05-10-E14-retrieval-evolution.md` Addendum C.

#### D33 — Caminho F (cross-encoder) como fallback condicional + Schema v.18 sub-task
- **Decisão:** F **não eliminado permanentemente** — vira fallback condicional pós-A+D+E. Self-hosted continua bloqueado (D01-v2 OOM `bge-reranker-v2-m3` em VPS 15GB), mas Cohere API permanece avaliável por métrica.
- **Gate de ativação F:** após A+D+E completos, medir nDCG@10. Se **< 0.775** (faltam ~3-4% pra teto ~0.80), avaliar Cohere `rerank-multilingual-v3.0`. Se ≥0.775, F dispensado.
- **Por quê Cohere e não self-hosted:** D01-v1 CUT por -0.21 nDCG (English não transfere PT-BR), D01-v2 CUT por OOM (15GB VPS insuficiente pra bge-reranker-v2-m3 568M params). Hardware não muda no curto prazo. Cohere API tem custo recorrente aceitável se for último 5-10% pra atingir 0.80.
- **Schema migration v.18 (sub-task de E-lite-2):** `ALTER TABLE chunks ADD COLUMN fts_anchor TEXT`, executa primeira semana de E-lite-2 (27 mai - 02 jun) antes do backfill regex. Rollback via `safeRestore()` (sempre disponível) ou `DROP COLUMN` (requer SQLite ≥3.35.0 — verificar pré-execução).
- **NÃO FAZEMOS:** F self-hosted enquanto VPS for 15GB RAM. Reativar bge-reranker sem upgrade de hardware. Skip schema v.18 dry-run em snapshot atômico (regra crítica #6).
- *Origem:* sessão 2026-05-10. Cross-link: `docs/HANDOFF.md` (D01 v1+v2 cut history), spec `specs/2026-05-10-E14-retrieval-evolution.md` Addendum B.

### 2026-05-15 — Op-audit canonical patterns (Gap A→E fixes): decisão D34

#### D34 — Op-audit canonical patterns (post-Gap A→E fixes 2026-05-15)
- **Decisão:** consolidar 4 padrões arquiteturais derivados do triage de op-audit como invariantes operacionais — todos derivam de gaps reais que tornaram audit trail ambíguo, frágil ou cego.
- **Padrão 1 — `NOX_DB_SOURCE` env primary, parse fallback, `'unknown'` final.** Toda invocação CLI/cron precisa exportar `NOX_DB_SOURCE=<agent>|main` antes do `node`. `deriveDbSource()` em `src/lib/op-audit.ts` tenta env primeiro, depois parse do path (`/agents/<X>/` → `X`), depois `'unknown'`. Decisão defensiva: sem env explícito não dá pra confiar em parse heurístico em multi-agent layout — `'unknown'` é melhor que classificação errada.
- **Padrão 2 — Append-only `ops_audit` é não-negociável.** 2 triggers (`trg_ops_audit_no_delete` bloqueia DELETE, `trg_ops_audit_terminal_immutable` bloqueia UPDATE em rows status terminal) protegem CWE-693. Trade-off aceito: rows legacy podem apontar `snapshot_path` para arquivo deletado pelo `prune-pre-op-snapshots.sh` (audit trail completo > disk minimal). Status enum válido: `started/success/failed/crashed` (NÃO `completed`, NÃO `rolled_back`).
- **Padrão 3 — Snapshot via app context, nunca via `sqlite3` CLI standalone.** Forge Q1 sign-off confirmou: `sqlite3` CLI **não carrega `vec0.so`**, daily snapshot precisa rodar em app context (better-sqlite3 + extension loaded por `db.ts`). Subcomando `dist/cli/snapshot-main.js` wrappa `withOpAudit('daily-main')` com callback no-op (VACUUM INTO atômico + integrity_check + ops_audit row registrada). Wrapper bash `snapshot-main-db.sh` (cron `0 3 * * *`) faz gzip -9 (~72% ratio) + retention 5d.
- **Padrão 4 — HARD_TIMEOUT + heartbeat + watchdog pra batch jobs >30min.** OCR zombie 2026-04-30 (PIDs 1762/3022) ficou running 14d sem auto-clean. Solução em 3 camadas: (1) `HARD_TIMEOUT_MS` no app força `process.exit(124)` antes do limite; (2) `recordHeartbeat()` 5min UPDATE `last_heartbeat_at` (permitido em status non-terminal, trigger não bloqueia); (3) `ocr-watchdog.sh` no canary 15min identifica stale rows (heartbeat NULL ou >20min) + PID liveness + identity check via `/proc/<pid>/cmdline` + SIGTERM grace 5s → SIGKILL → UPDATE crashed.
- **NÃO FAZEMOS:** (a) confiar em parse heurístico sem env override — usar `'unknown'` é honesto; (b) DELETE em `ops_audit` "pra limpar disk" — trigger bloqueia silencioso, `snapshot_path` órfão é trade-off aceito; (c) snapshot via `sqlite3` CLI standalone — perde `vec_chunks_*` tables; (d) batch job sem heartbeat se duração esperada >30min.
- **Validação contínua:** `/api/health.opsAudit.byDbSource` expõe breakdown por agente (atlas/boris/cipher/forge/lex/nox/main/unknown). Se `unknown` count > 0 em qualquer hora pós-2026-05-15, investigar invocação sem env.
- *Origem:* sessão 2026-05-15. Spec completo: `plans/2026-05-15-op-audit-gaps-review.md`. Schema migration v17 aplicada via `migrate-v17-ops-audit.ts`. Forge code-owner sign-off Q1-Q11. Cross-link: `docs/ROADMAP.md` F17.

### 2026-05-16 — E05b verdict HOLD + golden set é o knob real

#### D35 — E05b KEEP-SHADOW indefinido até golden set expansion (n≥30)
- **Decisão:** Round 2 (pesos cortados pela metade) **mantido em SHADOW indefinidamente** até golden set chegar a n≥30 (pré-req E14, semana 20-23/05). Sem tunar pesos. Sem rodar mais kg-extract focado pra atacar regressões pontuais.
- **Evidência empírica (gate review re-executado 2026-05-16):**
  - Round 1: cross-agent Δ=-0.0506 ❌ (causa: gold chunks `shared/agent-{expertise,map}.md` com 0 KG relations; non-gold competidores com 5-24 relations)
  - Intervenção: kg-extract focado --limit 100 (cursor 112421→112556 inclui os 16 chunks gold). +538 relations, +305 entities. 3min44s, ~$0.04 Gemini.
  - Round 2 (post-kg-extract): cross-agent **+0.0765 ✅** (resolveu) mas procedure **-0.0503 ❌** (qid=52 "como rodar nox-mem reindex com segurança" caiu 1.0→0.63 sozinha; carrega -37pp dos -50pp da categoria)
  - Padrão: **regression-to-mean com n=4-9 por categoria**. kg-extract MOVE qual categoria regride, não resolve.
- **Diagnóstico arquitetural:** o problema não é `reason_boost` nem pesos — é **falta de poder estatístico no golden set**. 1 query oscilando desloca média 5-20pp. Continuar tunando E05b sem n≥30 é otimização de ruído.
- **Próxima decisão (auto-trigger semana 27/05):** Re-rodar gate review com golden set expandido. Matriz:
  - Gate passa todos critérios verdes → **ACTIVATE**
  - Gate falha mas distribuição uniforme (sem 1 query carregando) → **SHADOW Round 3** com tuning informado
  - Gate falha com mesmo padrão regression-to-mean (1-2 queries carregam) → **CUT** (E14 multi-alavanca substitui)
- **NÃO FAZEMOS:** (a) tunar pesos antes de medir com n≥30 — é otimização de ruído; (b) rodar mais kg-extract focado pra "atacar" categoria que regrediu — efeito ricochet; (c) ACTIVATE com sample atual — risco de regressões reais escondidas.
- **Side-effect positivo:** 538 relations + 305 entities permanentes no DB. KG coverage 4.92% → ~5.5%. Trabalho não desperdiçado.
- **Side-fixes (mesma sessão):** (a) script `gate-review-e05b-e13.sh` faltava bit executável (cron 13/05 silent-failed `Permission denied` mascarado por `2>&1`); (b) bug parser `json_object(...) GROUP BY` → `json_group_object(...)`; (c) trap `on_error` envia Discord webhook se exit≠0 (previne silent-fail futuro).
- *Origem:* sessão 2026-05-16 manhã. Cross-link: `specs/2026-05-06-E05b-reason-ranking-boost.md` §Gate review history. Discovery: análise forense qid-by-qid em cross-agent (n=4) — diagnóstico via JOIN `kg_relations` em `evidence_chunk_id`.

#### D36 — E04a/E04b A7 focus topic boost CUT (consumer absent)
- **Decisão:** A7 focus topic boost **CUT permanente** após 14 dias zumbi em shadow. Removido código (`src/lib/focus.ts` 266 LOC), tests (`focus.test.ts` 253 LOC), CLI subcommands (`focus set/get/clear` ~41 lines), integration em `search.ts`, env vars `NOX_FOCUS_*` (5), state dir `tools/nox-mem/focus/`. VPS commit `128b7065`.
- **Evidência empírica:** 0 logs em prod últimos 7d. Focus state persistido `topic="schema v11 edge typing"` setado 2026-05-02, expirado 2026-05-09 sem ninguém ter usado. Nenhum agente Discord exercita workflow `focus set <topic>` manual. Pre-existing test fails (75) confirmados unchanged via `git stash` check antes/depois do CUT.
- **Diagnóstico arquitetural:** design pressupõe UX que não existe na prática. Toto pula entre tópicos rapidamente, não seta focus manual antes de cada query. **Feature sem workflow real.**
- **Substituição arquitetural:** E14 multi-alavanca (A2 + D + E-lite-2, início 20/05) ataca cross-language recall (problema que A7 tentava resolver tangencialmente) por path mais robusto, sem requerer UX manual.
- **Lição transversal:** **não ship feature sem definir consumer + workflow real PRIMEIRO.** Mesma classe de erro de A6 (E03a SPO injection, HOLD por consumer absent em D37 abaixo) e graph-memory zumbi 4 dias (`feedback_validate_features_with_db_not_logs`). Próxima feature de ranking/injection deve ter consumer identificado antes do impl.
- **NÃO FAZEMOS:** (a) reabrir A7 sem workflow real validado por uso prod ≥30d; (b) shipar feature similar (boost manual setado por usuário) sem PoC de consumer real; (c) confundir "código funciona em test" com "feature útil em prod" — telemetria DB era zero apesar de tests verdes.
- *Origem:* sessão 2026-05-16. Cross-link: `specs/2026-05-02-E04a-focus-boost.md` → status CUT, `docs/ROADMAP.md` E04 row, memory `feedback_validate_features_with_db_not_logs`.

#### D38 — E05b CUT por bias arquitetural (após re-gate com n=80)
- **Decisão:** E05b reason-aware ranking boost **CUT permanente** após 3 sessões consecutivas de gate review com mesmo diagnóstico. Removido `src/lib/reason-boost.ts` (266 LOC) + tests (252 LOC) + integração em `search.ts` + env vars `NOX_REASON_BOOST_*`. Schema cols `search_telemetry.reason_boost_*` mantidos (append-only) hardcoded 0/'off'. VPS commit `26640d16`. **D35 superseded** (KEEP-SHADOW indefinido → CUT).
- **Evidência empírica (3 rounds):**
  - **Round 1 (06/05 preview):** KEEP-SHADOW — boost regredia 4/6 categorias. Pesos cortados pela metade → Round 2.
  - **Round 2 (16/05 com n=65):** cross-agent Δ=-0.0506 ❌. Forense: 1 query (qid=76 "Atlas/Boris comunicam") carrega -20pp. Gold chunks `shared/agent-{expertise,map}.md` com 0 KG relations vs non-gold com 5-24 relations. **Intervenção:** kg-extract focado --limit 100 (+538 relations). Re-run: cross-agent +0.0765 ✅ mas procedure -0.0503 ❌ (qid=52 carrega -37pp).
  - **Round 3 (17/05 com n=80):** golden set expansion 65→80 testou hipótese "regression-to-mean por sample pequeno". REFUTADA: procedure (n=9 inalterado) regrediu EXATAMENTE -0.0502. Forense procedure: mesma situação — gold sem KG coverage, displacer (chunk 112196 "snippet de comandos") com 3 depends_on triviais sobre "query"/"PATH"/"N". Cross-agent flipou +0.0765→-0.0403 (sinal que ganho ontem era bias circular do kg-extract focado).
- **Diagnóstico arquitetural final:** `reason_boost` amplifica chunks com KG coverage **independente de qualidade dos reasons**. Não é variância, não é peso, não é categoria. Cada intervenção (tunar pesos, kg-extract focado, expansion do golden set) move o problema entre categorias. **3 sessões = 3 confirmações do mesmo padrão.**
- **Substituição arquitetural:** E14 (start 20/05, 3 dias) ataca o mesmo problema (recall em queries weak-lexical, cross-language) via path arquitetural:
  - `fts_anchor` regex bilíngue (E-lite-2)
  - Pool dense ampliado 50→100-150 (A2)
  - RRF language-aware weights (D)
  - **Sem dependência de KG quality.**
- **Smoke test pós-CUT:** mesma query qid=52 ("como rodar nox-mem reindex") agora retorna gold (FAQ 116800) em pos #1 — sem reason_boost atrapalhando. SPO injection E03b (active) continua funcionando.
- **Side-effect positivo permanente:** 538 relations + 305 entities do kg-extract focado de 16/05 ficam no DB. São consumidos por SPO injection E03b (ACTIVE) + E14 futuro + outros consumers.
- **NÃO FAZEMOS:** (a) re-introduzir reason_boost sem garantir qualidade upstream dos reasons (extração com filtros); (b) ship feature que AMPLIFICA sinal sem garantir qualidade do sinal — princípio geral; (c) confundir "feature funciona em test" com "feature melhora produto" — 3 gates confirmaram regression real.
- **Lição transversal D38:** **reason quality > reason quantity**. KG extraction produz relations triviais sobre fragmentos de código (`"query"`, `"PATH"`) com mesmo peso semântico que relations sobre conceitos. Boost amplifica indiscriminadamente. Próxima feature de boost deve incluir gate de qualidade no signal upstream.
- *Origem:* sessão 2026-05-17 manhã (após 2 sessões prévias 06/05 + 16/05). Cross-link: `specs/2026-05-06-E05b-reason-ranking-boost.md` §Gate review history (3 rounds documented), VPS commit `26640d16`. D35 superseded.

#### D37 — E03b A6 SPO injection HOLD por consumer absent (~~SUPERSEDED 2026-05-17~~ — task #18 fechada: CLI integration → ACTIVATE)
**SUPERSEDED 2026-05-17:** Task #18 integrou `getVaultFacts()` em `nox-mem search` CLI com flag `--no-vault-facts` opt-out (default ON). Mode shadow→active. Smoke OK: query "Boris LinkedIn Daily Byte" → 4 entities, 7 triples, 91 tokens block surfaced. CLI exercitado por Toto manual + scripts. VPS commit `90fa3180`. Consumer absent resolvido. Mantido aqui pra histórico — original entry abaixo:

- **Decisão:** A6 SPO injection **KEEP-SHADOW bloqueado por consumer absent** — não ACTIVATE, não CUT. Código permanece em prod (`src/lib/spo-injection.ts` 220 LOC + tests). Gate ACTIVATE liberado apenas após ≥1 consumer real exercitar `/api/search` ou caminho equivalente com queries entity-rich e validar utilidade subjetiva.
- **Evidência empírica:** 336 logs shadow últimos 7d, **100% do canary semantic** (query genérica health check "memória persistente knowledge graph", todos `entities=0 triples=0 tokens=0`). Apenas 4 queries distintas no período (canary + "test" + 2 manuais que eu rodei agora durante gate review). Quando exercitado funciona: "o que faz o Boris" → 2 entities/7 triples/82 tokens.
- **Diferenciação vs A7:** SPO injection tem hipótese de valor mais sólida (entities → triples → contexto pro agente é signal arquitetural), e código está estruturalmente correto. Problema é apenas integração — nenhum agente Discord usa `/api/search`, todos usam `nox-mem` CLI ou outros endpoints.
- **Pré-req ACTIVATE (task #18):** integrar `getVaultFacts()` em `nox-mem search` CLI output OU em pipeline de agente Discord OU criar novo endpoint específico que consumer use. Esforço estimado 1-2h.
- **NÃO FAZEMOS:** ACTIVATE sem evidence ≥1 consumer real. ACTIVATE "técnico" (que muda envelope mas ninguém lê) é cosmético sem valor.
- *Origem:* sessão 2026-05-16. Cross-link: `specs/2026-05-01-E03a-spo-injection.md`, task #18 (integração).

### 2026-05-18 noite — Q4 gate threshold + Phase 2 GTM open (D43)

#### D43 — Q4 gate: ≥+15% nDCG@10 + 2-tier scale-up

**Context:** Q1 LoCoMo hybrid Python re-implementation entregou **+18.8% nDCG@10** vs E04 FTS5-only baseline (n=100 stratified seed=42, validated 2026-05-18 19:16 BRT). Q4 gate pra GTM Phase 2 ("COMPARISON winning") nunca tinha threshold formal — bloqueava decisão de "open Phase 2 now?".

**Decisão:** Threshold = **≥+15% nDCG@10 (rel)**, current **+18.8% MEETS**. Phase 2 GTM **ABRE HOJE** (2026-05-18 noite) com claim "+18.8% nDCG@10 measured" + caveat de Python re-implementation. **MAS scale-up condicional a production-path Q1 (in flight tonight) confirmar ≥+15% no código TS prod** (não Python re-impl).

**Rationale (5 bullets):**
- Hybrid retrieval papers SOTA (BEIR, MTEB) reportam +10-25% gain sobre BM25-only → +15% é threshold defensável + sólido
- +18.8% é número reproduzível (mesmo seed=42 do E04 baseline, mesmo subset, mesmo método de scoring)
- Marketing copy clean: "*Hybrid retrieval (FTS5 + Gemini 3072d + RRF) improves nDCG@10 by 18.8% over FTS5-only baseline on LoCoMo n=100. Verified 2026-05-18.*"
- Threshold C (≥+20% AND competitor beat) exigia 2 trabalhos pesados antes de Phase 2: production-path Q1 confirmar + benchmark vs competitor com métrica comparável (agentmemory reporta R@5, não nDCG — apples-to-oranges) — atraso desnecessário
- 2-tier preserva commitment estratégico: ABRE com claim atual, ESCALA com confirmação prod

**Alternativas rejeitadas:**
- A (qualquer improvement) — fraco, não sobrevive review scrutiny
- C (≥+20% AND competitor beat) — perfect-enemy-of-good, +1-2 semanas delay
- D (≥+30%) — irrealista pra single retrieval improvement, "breakthrough" claim hyped

**Implicação operacional:**
- **Phase 2 GTM workstreams (pricing, demo video, landing page) podem iniciar imediatamente**
- README.md + docs/COMPARISON.md já refletem "+18.8% verified 2026-05-18" (PR #110)
- Production-path Q1 (rodando 2026-05-18 ~22:00 BRT, ETA ~22:15) é o gate pra Phase 2 SCALE-UP — se reproduzir +15-22%, scale-up greenlight; se vier <+15%, pausa scale-up + investiga implementation diff
- Per-category temporal -1.2% NÃO é blocker (agent stat-power analysis em PR #113 refutou como statistically NULL, n=20)

**Cross-ref:** `paper/publication/results/locomo-hybrid-vs-fts5-summary.md` (Q1 numbers), `paper/publication/results/q1-temporal-regression-analysis.md` (D43 dependency cleared), `docs/VISION.md` v14 §Phase 2 trigger, `paper/publication/baselines/locomo_production_path.md` (Option A runbook — scale-up gate).

---

### 2026-05-18 noite — 4 Metis pricing prerequisites resolved (D44)

#### D44 — Pricing strategy prerequisites: scope, Hotmart, data posture

**Context:** Metis pre-planning agent (2026-05-18 noite) recusou rodar pricing-recommendations work até resolver 4 prerequisitos estratégicos (saved em `memory/project_pricing_prerequisites_2026_05_18.md`). Resolvidos hoje:

**D44a — Scope: pricing strategy migra pra `nox-supermem/` quando ativo**
- Por ora, `docs/gtm/PRICING-STRATEGY.md` fica em `memoria-nox/` (precedente, evita migration churn)
- Header explícito "This will migrate to nox-supermem/ when that repo is active" adicionado ao topo do doc na próxima edit
- Cross-link ao `~/Claude/Projetos/memoria-nox/CLAUDE.md` regra escopo

**D44b — Pivot pra Stripe-first (Toto decision 2026-05-18 noite)**
- Toto: "Não vou usar Hotmart agora" (rejected options A + B)
- Consequências derivadas:
  - **P5 (BRL vs USD default):** USD default em Stripe Checkout (multi-currency suportado, mas USD é o natural target pra dev tools/devs internacionais)
  - **P6 (trial sem cartão vs sandbox):** Trial via Stripe Checkout built-in (14d free trial nativo, cancela auto se não converter)
  - **P7 (afiliados Hotmart):** REJECTED — Stripe não tem programa nativo de afiliados como Hotmart. Defer pra Tier 3 OR partnership ad-hoc futuro
- **§9 "Contexto Hotmart e Mercado BR" em PRICING-STRATEGY.md DEVE ser reescrita** pra refletir Stripe-first context (próxima sessão de pricing)
- Implicação fiscal/cambial: USD revenue + custo USD (Gemini, VPS) = natural hedge. BR market pricing fica como secondary tier (BRL via Stripe Brazil OR via PIX integration futuro)

**D44c — Data posture markers (universal convention)**
- Todo número em docs estratégicos DEVE ter um destes markers:
  - `[verified YYYY-MM-DD <source>]` — measured, fonte ref
  - `[estimated]` — projeção, sem measurement
  - `[ASSUMPTION]` — input externo não-validado (ex: Hotmart fee ~10%)
- Aplicado retroativamente em `docs/COMPARISON.md` (PR #110 + #114)
- Próximos PRs estratégicos auto-honor

**D44d — Q4 gate timing:** RESOLVIDO em D43 (Phase 2 abre hoje)

**Rationale:**
- TODOS os 4 prerequisites Metis resolved (a/b/c/d) — pricing-recommendations agent pode rodar sem bloqueio
- D44c em particular é hard rule pra paper §5 + GTM materials (review safety)
- D44b pivot (Stripe-first) muda o tom global da PRICING-STRATEGY.md — não é mais "BR-first via Hotmart afiliados" mas "global SaaS via Stripe" + Brazil secondary tier

**Implicação operacional:**
- **Spawn pricing-recommendations agent na próxima sessão** com guardrails: USD default, Stripe Checkout, NO afiliados, NO Hotmart references except como "rejected alt" historical context
- **Reescrever PRICING-STRATEGY.md §9** ("Contexto Hotmart e Mercado BR") pra "Contexto Stripe-first + Brazil secondary tier" — preserva análise mercado BR mas pivota infra
- Próximo PR estratégico (qualquer doc) DEVE seguir D44c markers — auto-grep CI rule a considerar futuro
- `memory/project_pricing_prerequisites_2026_05_18.md` atualizada com status "RESOLVED 2026-05-18 (a=migrate-later, b=Stripe-first, c=universal markers, d=Phase 2 open per D43)"

**Cross-ref:** `memory/project_pricing_prerequisites_2026_05_18.md`, `docs/gtm/PRICING-STRATEGY.md`, `~/Claude/Projetos/memoria-nox/CLAUDE.md` §escopo, `docs/COMPARISON.md` (verified markers exemplo).

---

### 2026-05-18 noite — Slogan update: pain-weighted leading (D45)

#### D45 — Pain-weighted leading position in slogan

**Context:** D40 locked tagline "Hybrid memory with shadow discipline — yours by design" (2026-05-17 noite). Toto challenged tonight (2026-05-18 noite final): "hybrid" é genérico (todo RAG moderno é hybrid), enquanto **pain weighting** é a primary novelty claim do paper §1.1 contributions: "(1) a pain-weighted salience formula (recency × pain × importance) that explicitly models incident severity as a retrieval signal—novel in the RAG/memory literature".

**Decisão:** Pivot tagline pra **"Pain-weighted hybrid memory with shadow discipline — yours by design."**

**Rationale:**
- Pain weighting = paper's primary novelty (paper-draft-sec1-3.md §1.1 + RESUMO-EXECUTIVO).
- "Hybrid memory" sozinho é descritivo, não diferenciador — mem0/agentmemory/memanto todos são hybrid também.
- "Pain-weighted" faz o leitor parar 1 segundo (curiosity hook).
- Slogan original mantido como subset (hybrid + shadow + yours by design preservados).
- Trade-off aceito: tagline ficou 8 palavras (vs 6 antes) — mais mouthful mas inclui paper novelty.

**Implicação:** atualização propagada em README.md (H1, banner alt), docs/VISION.md, docs/HANDOFF.md, docs/ROADMAP.md, CLAUDE.md, CONTRIBUTING.md, SECURITY.md, CHANGELOG.md, docs/DECISIONS.md (este), docs/COMPETITIVE-POSITIONING.md, docs/marketing/*, docs/gtm/*, docs-site/*, specs/*, staged-*/. Banner SVGs (separate PR — design agents). Stat-cards SVGs preservam (não mencionam slogan).

**D40 status:** superseded — slogan D40 era prefix; D45 adiciona "Pain-weighted" prefix.

**Cross-ref:** paper-draft-sec1-3.md §1.1 (paper claim), paper RESUMO-EXECUTIVO.md (novelty axes), banner redesign PR (visual), D44b Stripe-first (orthogonal but tonight cluster).

---

### 2026-05-18 noite — Threat-model iteração recursiva + cadência quarterly (D42)

#### D42 — Threat-model iteração recursiva: adotar cadência trimestral de security audit

**Context:** Wave E entregou THREAT-MODEL.md inicial (PR #55) cobrindo A1/A2/A3 + endpoints Wave B. Wave F (PR #58) analisou os módulos pendentes (P5/L2/P2/A2) — sparse-checkout artifact havia excluído essas seções da Wave E — e encontrou **7 novos gaps** (G11–G17), sendo 2 HIGH. Wave G (PR #66) fechou todos os 7 em 1 PR.

**Decisão:** Adotar **cadência trimestral de security audit** como prática standing. Cada audit irá provavelmente revelar novos gaps à medida que a superfície de código cresce.

**Rationale:**
- Wave E perdeu P5/L2/P2/A2 por artifact de sparse-checkout — não falha de método, mas de scope
- Mesmo após fix, nova superfície (Wave B/C) criou novos vetores de ataque
- Security work não tem estado "done" — é iterativo por natureza
- Cadência previne acúmulo de long-tail risk que aparece só em produção
- Padrão estabelecido na sessão de 2026-04-29 (`feedback_audit_critical_modules_same_session`): audit na mesma sessão expõe issues que apareceriam semanas depois

**Alternativas rejeitadas:**
- "Audit once before launch" — pressupõe superfície de código estática, contradiz velocidade do roadmap
- "Audit only when bug found" — reativo, permite acúmulo; Wave G provou que proativo é mais barato
- "Audit a cada PR grande" — overhead too high; trimestral balanceia custo × cobertura

**Implicação operacional:**
- Próximo audit Q3 2026 (aproximadamente Wave M ou equivalente)
- `docs/THREAT-MODEL.md` vira living doc; versão tagueada por audit (v1.0 Wave E, v1.1 Wave F)
- Cross-link ao ROADMAP — todo ranking change ou op destrutiva passa por threat review antes de merge
- Formato: parallel agents analisam módulos por pillar (Q/A/P/Lab) para cobrir toda superfície

**Cross-ref:** memories `feedback_audit_critical_modules_same_session` + `feedback_audit_must_check_prod_state_not_only_code`, `docs/THREAT-MODEL.md` v1.1, PR #55 (Wave E) + PR #58 (Wave F) + PR #66 (Wave G).

---

### 2026-05-18 madrugada — Q/A/P cross-cutting decisions resolved (D41)

**Decisão:** Toto resolveu 5 cross-cutting questions levantadas pelo `docs/MORNING-REVIEW-2026-05-18.md` antes de fechar overnight 2026-05-17 noite.

1. **P1 default Gemini model: `gemini-2.5-flash-lite` (NOT flash)**
   - Razão: "tem que ser barato e bom" — Toto priorizou custo
   - Toggle pra `gemini-2.5-flash` post-Q1 SE quality issue empírico aparecer
   - PR #3 spec §9 deve refletir: lite default, flash como opção via `--model` flag
   - Aplicar durante implementation P1 (não pre-merge edit no branch do PR)

2. **A2 encryption default: opt-out (encrypt by default)**
   - Razão: A2 é keystone Autonomy pillar; encrypted-by-default sinaliza "data é sua, protegida por default"
   - Plaintext via `--unencrypted` flag para edge cases (backup pra mídia confiável)
   - PR #9 spec §3 deve reframe: default behavior = encrypted (AES-256-GCM + scrypt KDF), `--unencrypted` é opt-out explícito
   - Aplicar durante implementation A2

3. **GTM brand color palette: D (minimal — mono + 1 accent)**
   - Razão: Moat é lean ("your data, your choice") → visual minimalista combina, não compete com conteúdo
   - Accent color: `#00C896` (success green) picked pelo asset production agent — works on dark + light, semantic fit "data is healthy", unclaimed in this space (memanto + agentmemory both orange/amber)
   - PR #16 spec §2 deve lock D minimal + #00C896 accent
   - Asset production (banner + 6 stat SVGs + logo) DONE em PR #19 — pronto para gate Q4

4. **L3 confidence gate threshold: ≥1.0pp absolute lift (KEPT)**
   - Razão: 1.0pp é honest bar; menos arrisca complexity for marginal gain
   - Se eval <1pp, schema ships sozinho (v19), ranking integration aguarda L3.2 (iteração separada)
   - PR #15 spec §6 unchanged

5. **Implementation sprint order: P1 (answer) → A2 (export, parallel se capacity) → P2 (hooks) → P4 (connect IDE)**
   - Razão: P1 = highest user impact, unblocks P2-P5 mental model; A2 = backend-heavy paralelo OK; P2 depende P1; P4 depende P2 hooks
   - Aplicar quando PRs #2-#16 forem merged ou após VPS sync
   - Implementation kickoff issues criados pelos agents prep nesta madrugada: P1 (PR #18), A2 (PR #17), P2 (in progress), A3 (in progress), P4 (in progress)

**Implicação operacional:**
- PR comments informativos adicionados em #3, #9, #15, #16
- GTM asset production COMPLETE (PR #19, 20 files, palette D + accent #00C896)
- Implementation prep COMPLETE pra P1 (PR #18) + A2 (PR #17)
- A4 completion COMPLETE (PR #20, all 8 checks runnable in CI, no VPS dependency)
- VISION.md v15 written (branch ready, PR pending)
- Q4 COMPARISON harness em curso (async)
- P2 + A3 + P4 implementation kickoffs em curso (async)
- README-DRAFT.md em curso (async, locked behind Q4 gate but draft ready)

**Origem:** Toto morning review 2026-05-18 ~06:00 BRT em resposta ao `docs/MORNING-REVIEW-2026-05-18.md`.

**Ver também:**
- `docs/MORNING-REVIEW-2026-05-18.md` (playbook que levantou as 5 questions)
- `docs/_archive/ROADMAP-v1-pre-Q-A-P-2026-05-17.md` (pré-pivot)
- D40 (Q/A/P pivot que estabeleceu o framework)
- PR #17, #18, #19, #20 (artifacts deste D41)

---

### 2026-05-17 noite — Q/A/P strategic pivot pós-análise memanto + agentmemory (D40)

**Decisão:** Reorganizar roadmap em 3 pilares product-first + 1 Lab + 1 GTM phase, abandonando estrutura E-numbered focada em retrieval research interna.

**Estrutura aprovada:**
- **Q (Quality):** Q1 LoCoMo, Q2 LongMemEval, Q3 Latency, Q4 COMPARISON.md (gated)
- **A (Autonomy):** A1 privacy filter, A2 export/import, A3 provider abstraction, A4 zero-vendor validation
- **P (Product):** P1 answer primitive, P2 Claude Code hooks auto-capture, P3 temporal queries, P4 connect <ide>, P5 real-time viewer
- **Lab (40% capacity):** L1 E15 paused, L2 conflict detection (memanto-inspired), L3 confidence field (gated)
- **GTM Phase 2:** viral launch playbook, locked behind Q4 winning

**Tagline aprovada (D40):** *"Hybrid memory with shadow discipline — yours by design."* ⚠️ **Superseded by D45 (2026-05-18 noite) — pain-weighted prefix added. Ver D45.**

**Capacity split:** 60% pilares product (Q/A/P), 40% lab. Anteriormente 80/20 com lab dominante.

**Por quê:**
- Análise 2026-05-17 de competidores diretos memanto (126 stars, SaaS Moorcheh, pitch acadêmico) e rohitg00/agentmemory (11.3k stars, iii-engine runtime, produto viral) expôs gap UX/produto crítico.
- Roadmap pré-pivot tinha 80% capacity em retrieval interno (E13/E14/E15) — pesquisa boa, mas invisível externamente.
- agentmemory provou que mesmo arquitetura similar (BM25+vec+KG+RRF) ganha mercado por UX (hooks auto-capture, multi-IDE breadth, real-time viewer, marketing presentation).
- Moat real identificado: nox-mem é o único concorrente que entrega **data autonomy genuína** — SQLite file portável, sem daemon proprietário (vs agentmemory iii-engine), sem SaaS backend (vs memanto Moorcheh). É terreno defensável que diferencia simultaneamente dos dois.

**Alternativas consideradas e rejeitadas:**
1. **Continuar 80/20 retrieval research** — REJEITADO. Paper sai mas produto fica invisível. Bom pra acadêmico, ruim pra Nox-Supermem comercialização Hotmart.
2. **Pivot SaaS estilo memanto** — REJEITADO. Mata o moat de autonomia. Não escalável sem infra cara.
3. **Pivot stack-bridge genérico estilo agentmemory** — REJEITADO. 12 IDEs shallow vira PR-spam e dilui marca. Tier A premium (3 IDEs deep) + Tier B basic (passive MCP) faz mais sentido.
4. **Open-source backend pluggable em agentmemory** — REJEITADO. Vira commodity layer, perde brand.

**Implicação operacional:**
- E15 CodeGraph improvements: **PAUSADO** (não cortado) — retoma pós-Q1
- Public benchmark transparency: APROVADO mas Q4 **só publica se vencermos ou empatarmos topo**
- Gemini-only confirmed para embeddings (quality bias) — A3 abstraction permite swap mas Gemini fica default
- Tagline vai pra header de TODOS canônicos (CLAUDE.md, ROADMAP.md, paper, futuro README, Nox-Supermem landing)

**Overnight automode push 2026-05-17 noite:** 15 PRs abertos cobrindo Q1+Q2+Q3 scaffolds, A1 implementation + A2+A3+A4 specs/scaffold, P1+P2+P3+P4+P5 specs/impl, L2+L3 specs, GTM README hero spec. Todos sem auto-merge, review pendente 2026-05-18.

**Trigger pra revisitar:** Q4 gate fechado (numbers publicados) ou se em 6 meses o moat de autonomia não se materializar como diferenciador percebido pelos usuários.

**Origem:** Conversa estratégica Toto + análise repos memanto + agentmemory 2026-05-17.

**Ver também:**
- `docs/ROADMAP.md` (v2, atual)
- `docs/_archive/ROADMAP-v1-pre-Q-A-P-2026-05-17.md` (v1, arquivado)
- Memory `qap-pillars-strategic-decision`, `overnight-automode-2026-05-17`, `memanto-inspired-ideas`, `repo-visual-style-inspiration`

---

### 2026-05-17 — FTS5 silencioso é arquiteturalmente correto pra este corpus (D39)

#### D39 — FTS5 silent design accepted (após 4 tentativas de fix)
- **Decisão:** Manter FTS5 silencioso (AND-strict + sem stopword strip) como design permanente. Dense Gemini 3072d carrega 100% do recall. A1 (FTS5 pool expansion) e G (HyDE) DEFERRED PERMANENTE.
- **Evidência empírica (4 tentativas mesmo dia 2026-05-17 ~16:50-17:10):**
  - v1 (strip stopwords + OR-all): -23.6pp overall (decision -47pp catastrófico)
  - v2 (AND-first + OR-fallback, tokens quoted): -22.5pp
  - v3 (unquoted tokens AND/OR): -18.5pp
  - v4 (confidence-aware: AND=1.0, OR=0.4): -5.4pp (melhor mas ainda regride)
- **Diagnóstico arquitetural:** padrão consistente — FTS5 acordado sempre dilui ranking via RRF, independente de tuning. BM25 nesse corpus tech-mixed PT/EN não distingue bem gold de near-miss. Mesmo OR fallback com weight 0.4 introduz ruído competidor.
- **Root cause empirico:** FTS5 vanilla AND-strict zera em 96% das queries (stopwords + AND). Mas "acordar" expõe que BM25 ranking faz worse damage que silêncio + dense-only.
- **Implicações roadmap:**
  - A1 (FTS5 pool 50→200) DEFERRED PERMANENTE — sem recall, mais pool não ajuda
  - A2 (dense pool expansion) DEFERRED — também dilui (testado 2x hoje)
  - G (HyDE) DEFERRED — gate métrico inviável (96% queries triggariam = G global)
  - E-lite-2 (fts_anchor) PERMANECE ACTIVE — capturou o pouco ganho FTS disponível (+0.94pp medido)
  - D (language-aware RRF) PERMANECE ACTIVE — capturou ganho de pesos corretos (+1.92pp)
- **Próximo upside esperado:** cross-encoder reranker (D01 v3 com Cohere API, bloqueio resolvido se hardware mudar) ou features ranking novas (E07 impact-based, kg-derived signals).
- **FTS5 como failsafe latente:** se Gemini outage/quota, sistema degrada gracefully — FTS5 retorna o que AND-strict pega (geralmente pouco mas não zero pra queries com termos exatos do corpus).
- **NÃO FAZEMOS:** (a) re-tentar FTS5 query expansion sem evidência empírica nova; (b) ampliar FTS5 pool achando que vai funcionar (testado: não funciona); (c) HyDE global (custo Gemini explode); (d) confiar que "smoke positivo" = "eval positivo" — confidence v4 teve smoke OK mas eval -5pp.
- *Origem:* sessão 2026-05-17 ~16:50-17:10 BRT. Cross-link: `feedback_fts5_vanilla_and_strict_explains_zero_recall` (memory). Runs eval: 79 (D baseline 0.6797), 80-84 (4 tentativas FTS5 fix), 85 (rollback confirmado 0.6813).

---

### 2026-05-20 — Temporal retrieval path em shadow mode (D49)

#### D49 — Temporal proximity rerank ativado em shadow-mode opt-in (gated em 7 dias baseline)
- **Pergunta:** depois do spike #157 (proximity rerank + temporal intent detection) e curagem do gold Q87+Q88 (PR #159), ativar em prod ou deixar shadow?
- **Decisão:** **shadow-mode opt-in** via `NOX_TEMPORAL_PATH=1`, com 7 dias mínimos de baseline telemetry antes de qualquer switch pra active.
- **Por quê:**
  - Princípio CLAUDE.md §5 — features que afetam search/tier decisions precisam ≥1 semana baseline via `/api/health` antes de ativar
  - Gold Q87+Q88 curados hoje (PR #159) — agora 4/4 temporais com `expected_chunk_ids` válido pra medição numérica
  - Spike isolated em `staged/temporal-spike/` (não toca prod search.ts ainda) — deploy é additional, não breaking change
  - Trade-off identificado pelo spike: E13 section-boost flip e proximity rerank são **ortogonais** — 98.9% do corpus tem `section=NULL` (E13 não cobre), enquanto queries adverbial-only como Q70 ("quando o salience foi ativado") não têm anchor parseável (proximity não dispara). Nenhum path sozinho cobre 4 queries temporais — eles compõem
- **Roadmap implementação (4 fases gated):**
  - **Phase 1:** deploy spike code em `src/temporal-retrieval.ts` na VPS via novo Wave (não PR #154 retroativo). Wire em `searchHybrid` mas apenas se `NOX_TEMPORAL_PATH=1`
  - **Phase 2:** ativar shadow telemetry — `NOX_TEMPORAL_PATH=1` + log de detector hit-rate + (would-be) re-rank deltas via probe stderr JSON
  - **Phase 3:** medir Δ nDCG temporal subset (4 queries: Q70/Q71/Q87/Q88) por **7 dias** em prod com queries reais
  - **Phase 4:** D50 decisão de active/off com numbers cravados (target: ≥+10% nDCG temporal subset sem regressão em outras categorias)
- **NÃO FAZEMOS:**
  - Skip shadow window achando que spike test é suficiente (smoke ≠ eval, lesson D39)
  - Deploy via PR #154 retroactive (já merged, scope creep)
  - Ativar sem comparing baseline ablation (precisa A0 dedicated temporal)
- **Cross-links:** spike PR #157 (staged/temporal-spike), gold cure PR #159, D43/D44 (Q4 gate Phase 2 já open), memory `[[temporal-q1-spike-2026-05-20]]`.
- *Origem:* sessão 2026-05-20 ~11h-12h BRT, pós deploy Wave A novo e gold cure.

---

### 2026-05-21 — G10d Conditional Hard Mutex ACTIVE-T2 deployed (D51)

#### D51 — Conditional Hard Mutex section↔source_type, threshold=2 ativo em prod
- **Pergunta:** após G10 Hard Mutex (PR #182) validado +0.79% nDCG / +2.65% MRR aggregate mas single-hop +8.22% / multi-hop −3.95% / adversarial −2.95%, vale gate mutex por query_entities count pra recuperar multi-hop sem perder o ganho aggregate?
- **Decisão:** **ACTIVE-T2** — deploy Conditional Hard Mutex gated por `query_entities ≤ 2`. Mutex aplicado quando count ≤ 2; bypass quando count ≥ 3 (multi-entity queries preservam chain signal entity::compiled).
- **Por quê:**
  - 4-config ablation grid (A8'/A8d-1/A8d-2/A8 off) contra `g9.db` (69 495 chunks) n=100 mostrou: threshold=1 regrediu (entity inventory 15 612 = 40× spec estimate → quase toda query bate count≥1 → no conditional benefit); threshold=2 cravou WIN
  - Aggregate threshold=2: **+1.35% nDCG@10 / +1.37% MRR** vs A8' baseline
  - Per-category recovery: multi-hop **+1.58%** nDCG (recovery +5.53pp vs G10), adversarial **+3.04%** nDCG / +6.25% MRR (recovery +5.99pp), open-domain +2.92% (preserves G10b win)
  - Single-hop trade-off: −3.26% vs A8' MAS **+3.31% vs pre-mutex baseline** — sacrifício aceitável dado aggregate net positive + multi-hop/adversarial massive recovery
  - 6/8 D51 criteria met (single-hop nDCG/MRR são únicos FAILs, mas vs A8' pico não pre-mutex baseline)
- **Deploy procedure executed 2026-05-21 ~15h10 BRT:**
  - SCP `query-entity-count.ts` + `search.ts` pra VPS `/root/.openclaw/workspace/tools/nox-mem/src/`
  - systemd drop-in `/etc/systemd/system/nox-mem-api.service.d/g10d-active-t2.conf` com `Environment="NOX_MUTEX_QUERY_ENTITY_THRESHOLD=2"`
  - Restart nox-mem-api → active
  - Smoke test 3/3 PASS: single-entity (`Toto Busnello CEO`) → mutex applied; multi-entity (`Toto Galapagos Capital Fundo Lombardia`) → mutex DISABLED returning entity::compiled top1; no-entity (`what is hybrid memory search`) → no mutex
- **Rollback paths (3-tier documented):**
  1. (5min) `NOX_DISABLE_CONDITIONAL_MUTEX=1` — disable conditional layer, keep G10 hard mutex
  2. (5min) `NOX_DISABLE_MUTEX_SECTION_SOURCE_TYPE=1` — disable entire mutex (pre-PR #182)
  3. Remove drop-in completely
- **NÃO FAZEMOS:**
  - Skip ablation pre-deploy (CLAUDE.md §5 shadow discipline)
  - Threshold=1 ignorando entity density real (production tem 15 612 entities, spec era 402)
  - Trade-off single-hop FAIL como blocker quando aggregate é positive e adversarial/multi-hop recovery massive
- **Cross-links:** PR #198 (G10d code) + PR #203 (ablation execution) + PR #208 (paper §5.5 addendum fourth triangulation point), spec `specs/2026-05-21-G10d-conditional-mutex-by-query-entities.md`, template `specs/d51-template.md`, audit `audits/2026-05-21-G10d-ablation-execution.md`, memory `[[g10d-ablation-d51-verdict-active-t2]]` + `[[g10d-active-t2-deployed-2026-05-21]]`.
- *Origem:* sessão 2026-05-21 ablation cycle pós G10b/G10c (per-category mutex + per-style mutex). D48 saga (G3 → G11 → **G10d**) CLOSED com canonical boost stack: section_boost + source_type_boost + Hard Mutex gated em query_entity_count ≤ 2 + salience v2 additive.

---

### 2026-05-21 — L4 DIR_PATTERN aceita plural filesystem forms (D52)

#### D52 — `regex-extract.ts` normaliza plural filesystem dirs → singular canonical entity types
- **Pergunta:** descobriu durante PR #210 cleanup que `kg_entities.entity_type` usa singular (16 types: feedback/person/agent/...) enquanto `memory/entities/` filesystem usa plural (5 dirs: agents/decisions/lessons/projects/systems/). Wikilink `[[agents/nox]]` mirrorando filesystem layout não matchava — silenciosamente dropava. Como bridge?
- **Decisão:** Extend `DIR_PATTERN` regex pra aceitar ambas formas; `asEntityType()` normaliza plural → singular antes de armazenar. `EntityRef.entityType` e `key` sempre singular canonical (matches DB FK).
- **Por quê:**
  - Discovery durante cleanup PR #210 (audit PR #211 confirmou `kg_relations.extraction_method` NULL em 21 518 rows — L4 nunca rodou em prod até hoje, KG cron roda só domingos)
  - Forçar uma única convenção (singular ou plural) é breaking change pra qualquer agente que escrevesse memory files (filesystem ALREADY plural)
  - Aceitar ambas formas com normalisation é 100% backward-compatible — singular continua matching, plural agora também
  - Operationally: L4 fire primeira vez 2026-05-24 Sunday cron — esta PR ship em tempo
- **Implementation:**
  - Add `NOX_ENTITY_DIRS_PLURAL` constant (5 dirs)
  - Add `PLURAL_TO_SINGULAR` map: `agents→agent, decisions→decision, lessons→lesson, projects→project, systems→system`
  - Add `system` 17th canonical type em `NOX_ENTITY_TYPES` (was 16) — needed pra canonicalise `systems/` filesystem dir
  - `DIR_PATTERN = (?:feedback|person|...|agents|decisions|...|systems)`
  - 10 new test cases (8 plural variants + 2 `system` canonical), 57/57 passing
- **NÃO FAZEMOS:**
  - Quebrar singular convention existente (breaking change)
  - Add novos tipos sem evidência filesystem (avoid bloating DIR_PATTERN com types phantom)
  - Backfill retroativo de rows pré-PR — forward-only per spec §9
  - Mass-rename memory entity files de plural pra singular (filesystem stays plural, regex adapts)
- **Spec amendment pending:** `specs/2026-05-18-L4-regex-first-extraction.md` §4 originalmente listava 16 singular types. Follow-up doc PR atualizará pra documentar normalisation rule explicitly.
- **Cross-links:** PR #210 (cleanup que surfou divergence), PR #211 (audit doc + 2026-05-24 watchpoint), PR #214 (this decision impl), memory `[[late-evening-2026-05-21-f10b-deployed-l4-plural]]`.
- *Origem:* sessão 2026-05-21 late evening pós F10 Phase B deploy. Toto "tocaa pau" → adiantar pendentes follow-ups.

---

### 2026-05-21 — F10 Phase A + Phase B deployed (Foundation observability) (D53)

#### D53 — F10 observability dashboard Phase A + Phase B ambos LIVE em prod
- **Pergunta:** F10 spec (2026-05-01, refresh 2026-05-21) previa rollout phased 4 fases (~24h total). Ship só Phase A standalone (4h) ou push até Phase B (Eval Dashboard, +6h)?
- **Decisão:** **Ambas Phase A + Phase B deployed mesmo dia** — F10 ficou completamente functional pra "está OK agora" (Phase A) e "score over time per config" (Phase B) numa janela só.
- **Por quê:**
  - Phase A standalone ~4h: 3 endpoints (`health` + `recent-ops` + `canary-tail`) + static dashboard `health.html`, polling 30s
  - Phase B (~6h, agent worktree paralelo): endpoint `/api/observability/evals` reading `audits/data-G*/` + static `evals.html` com Chart.js line charts + gate annotations
  - Lean stack mantido: vanilla JS + Chart.js CDN, no Next.js/Vercel/Prometheus/Grafana
  - Phase A smoke 6/6 PASS, Phase B smoke 5/5 PASS no VPS
  - 2 fixes operacionais cravados deploy-time: (1) `handleObsEvals(query, opts)` é dois args separados não merged object (agent wire-up doc estava ambíguo); (2) `auditsRoot` default `cwd/../audits` resolve `tools/audits` no VPS = wrong → explicit `${OPENCLAW_WORKSPACE}/audits` no wire-up
- **Phase C + D parqueados:**
  - Phase C (Telemetry drilldown + Shadow tracker, ~8h) — gated em D49 phase 2 baseline ≥7 dias
  - Phase D (Ops audit timeline + KG stats, ~6h) — gated em Phase C land + kg_snapshots table criada
- **Acesso prod:** `http://nox-vps.tailnet:18802/observability/{health,evals}.html` via Tailscale tunnel
- **NÃO FAZEMOS:**
  - Prometheus/Grafana integration (200MB+ RAM permanent VPS, lean stack rule violation)
  - Time-series DB (data já em SQLite com timestamps)
  - Alerting/SMS (cron canary */15min + Discord webhook F05 já cobre)
  - Multi-user/RBAC (single-user dashboard)
- **Cross-links:** spec `specs/2026-05-01-F10-observability-dashboard.md` (refresh 2026-05-21), PR #207 (Phase A), PR #212 (Phase B), memory `[[evening-burst-2026-05-21-4prs-f10-deployed]]` + `[[late-evening-2026-05-21-f10b-deployed-l4-plural]]`.
- *Origem:* sessão 2026-05-21 evening. Spec refresh + Phase A solo + agent worktree paralelo pra Phase B.

---

### 2026-05-24 — A2 Tier 3 crypto + audit — 5 decisions RESOLVED + P0 spike GO (D54-D58)

#### D54 — SQLCipher como at-rest cipher primary, conditional approved via P0 spike GO verdict

- **Pergunta:** A2 Tier 3 (at-rest encryption + audit trail) precisa cipher path. Vale SQLCipher (drop-in, auditor-friendly, WAL coberto, backup transparent) vs LUKS-only (kernel-layer, mais simples mas força boot-time unlock) vs reject (espera futuro)?
- **Decisão:** **SQLCipher primary** (recon §10 D-A2T3-1 option b: conditional on P0 spike pass). P0 spike executed 2026-05-24, 22/22 critical gates PASS, **verdict GO**. SQLCipher 4.16.0 + `better-sqlite3-multiple-ciphers` v13.x + `sqlite-vec` v0.1.9 form a viable stack. LUKS-only pivot reserved as fallback for future SQLCipher CVE/regression scenarios.
- **Por quê:**
  - WAL/SHM herda cipher transparentemente (T3 storage breach coberto)
  - `VACUUM INTO` snapshots herdam cipher (T2 backup theft coberto + op-audit pattern compat zero-change)
  - Backup compat — `cp file.db` mantém cifra (no unlock externo)
  - Open-source auditor story — Signal, 1Password, dezenas M deploys
  - P0 spike confirmou perf real (Phase 7 steady-state): read p50 +22µs (4→26µs), FTS5 p50 +24µs (9→33µs) — projected impact on 940ms p50 hybrid search = +3-7%, fica dentro do §7 hard-gate p95 <3000ms
  - sqlite-vec v0.1.9 carrega na DB encriptada via `loadExtension()` API; vec0 virtual table + INSERT + cosine MATCH + VACUUM INTO snapshot todos preservam dados — zero breaking
  - Licenças compatíveis (MIT + Apache-2.0 + BSD-3-Clause), zero GPL contamination
- **Cipher mode locked:** `PRAGMA cipher_compatibility = 4` → AES-256-CBC + HMAC-SHA512 (SQLCipher 4 default). GCM não exposto via plain PRAGMA em 4.x; CBC+HMAC pairing provê AEAD-equivalent integrity, FIPS-vetted. Satisfaz §12 hard rule "no plain CBC" — pairing is integrity-protected.
- **NÃO FAZEMOS:**
  - Custom VFS implementation (NIH; recon §2 rejeitado)
  - Column-level app encryption (quebra FTS5 + sqlite-vec; recon §2 rejeitado)
  - Static-linked custom SQLCipher build (high maintenance; D57 option b rejected)
  - HSM/KMS integration (Tier 3.1 futuro; §11 anti-scope)
- **Cross-links:** recon `specs/2026-05-24-A2-tier3-crypto-audit-RECON.md` §10, spike `experiments/a2-tier3-sqlcipher-spike/RESULTS.md`, memory `[[user-accepts-gemini-key-risk]]` (key-material risk posture precedent), D27 sequencing.
- *Origem:* sessão 2026-05-24 Sat morning. Toto §10 sign-off + executor-high P0 spike pipeline. 22/22 critical gates PASS.

#### D55 — `reads_audit` table opt-in default OFF via `NOX_READS_AUDIT=1`

- **Pergunta:** Read-path audit (search queries, answer calls, /api/health hits) é default ON ou OFF? Trade-off privacy-by-default (Autonomy pillar) vs compliance-completeness (regulated tier)?
- **Decisão:** **Default OFF** (recon §10 D-A2T3-2 option a). Opt-in via env `NOX_READS_AUDIT=1` (canonical name; normalized from draft `NOX_AUDIT_READS` to match table-name + existing env conventions like `NOX_SEARCH_LOG_TEXT`).
- **Por quê:**
  - Alinha com Autonomy pillar princípio "data é sua, provider sua escolha" — don't collect what user didn't ask
  - Zero hot-path overhead em deploys non-regulated (early-return em wrapper antes de qualquer SQL)
  - Regulated tier (LGPD/HIPAA/SOC2) habilita via single env var — discoverable, doc em DEPLOY-A2-T3.md
  - Trade-off T6 (read trail gap em recon §1.1) accepted in non-regulated default; mitigated via flag
- **Implementation note:** `withReadAudit()` wrapper short-circuits when `process.env.NOX_READS_AUDIT !== '1'` — zero INSERTs, zero contention. p50 impact OFF: 0 µs. p50 impact ON: ~+0.5ms per query (single indexed row INSERT, hash precomputed).
- **NÃO FAZEMOS:**
  - Default ON sem opt-out (recon §10 option b violates Autonomy)
  - NODE_ENV-conditional default (option c — too magic, env detection unreliable across CLI/MCP/cron)
  - Log plaintext query — `query_hash` (sha256 canonical) only; secret scrubbing herda de op-audit
- **Cross-links:** D54, recon §4.3 F1, memory `[[a1-op-audit-module]]` (parent pattern).
- *Origem:* sessão 2026-05-24 Sat morning, Toto §10 sign-off.

#### D56 — Signed checkpoints via Ed25519 manual signing (auditor-grade, offline pubkey)

- **Pergunta:** Como gate forense (auditor verifiability) pro audit trail? Auto-cron HMAC (zero ops cost mas reviewer must trust host) vs Ed25519 manual (auditor-grade mas operational batch)?
- **Decisão:** **Ed25519 manual signing** (recon §10 D-A2T3-3 option a). Toto signa checkpoints em batch semanal; cron escreve `audit_checkpoints` rows com `signature=NULL` (pending state). Public key publishable em `docs/AUDIT-PUBKEY.md`; private key off-box (Toto laptop + offline paper backup).
- **Por quê:**
  - Reviewer pode verify chain offline contra published public key, **sem precisar confiar no host VPS** — moat real pra Autonomy story
  - HMAC sozinho (option b) com key in box = reviewer must trust nox-mem operator → defeats purpose pra cliente regulado
  - Both (option c, defesa em camadas) é upgrade futuro se cliente pedir explicitamente — começar (a) sozinho
- **Implementation note:**
  - Cron escreve `audit_checkpoints` rows com `signature=NULL, signature_algo=NULL` (pending state)
  - `nox-mem audit verify` reporta pending checkpoints separately from chain-broken (3-state: VERIFIED / PENDING / BROKEN)
  - Signing tool offline: `nox-mem audit sign --since <id> --key <pubkey-hash>` assina batch + UPDATEs rows (permitido apenas quando `OLD.signature IS NULL` per trigger `trg_audit_checkpoints_no_update_finalized`)
  - Ed25519 keypair geração one-shot via `nox-mem audit keygen` (saves pubkey em repo, private em separate file flag-protected)
- **NÃO FAZEMOS:**
  - Key escrow em nuvem terceira (vendor lock-in, §11 anti-scope O5)
  - HSM/YubiKey integration v1 (Tier 3.1 futuro)
  - Auto-sign via cron (defeats auditor-grade — reviewer must verify Toto sign manually)
- **Cross-links:** D54, recon §4.3 F2 + §5 schema sketch (audit_checkpoints table).
- *Origem:* sessão 2026-05-24, Toto §10 sign-off.

#### D57 — Loadable extensions enabled + path allowlist + chmod 0o555 hardening

- **Pergunta:** sqlite-vec é loadable extension. SQLCipher 4 permite via `enable_load_extension`. Security risk de shared lib injection se atacante escreve em workspace?
- **Decisão:** **Yes, habilitar com hardening em camadas** (recon §10 D-A2T3-4 option a). P0 spike confirmou `sqlite-vec` v0.1.9 carrega cleanly via `loadExtension()` API. Hardening cravado em P1 spec.
- **Por quê:**
  - Static-linked custom build (option b) é alta manutenção: pipeline custom + sem patches upstream + bottleneck cada update sqlite-vec
  - Spike GO removeu need pra "wait until alternatives explored" (option c)
  - Risk mitigation em 4 camadas:
    1. **Path allowlist** — somente `node_modules/sqlite-vec-{platform}-{arch}/vec0.{dylib,so}` resolvable; absolute path rejected se não estiver em allowlist
    2. **chmod 0o555** em extension binary — read+execute only, NO write (previne on-disk swap do dylib)
    3. **chmod 0o700** em parent `node_modules/sqlite-vec-*/` — only nox-mem service user pode traverse
    4. **dylib SHA256 verification opt-in** via `NOX_VERIFY_EXTENSION_SHA256=<expected>` env (P3 future extension)
- **Implementation note:** Add to `src/lib/db.ts` startup: `db.loadExtension(allowedPath)` only after `realpath(allowedPath)` check matches allowlist member. Reject relative paths, `..` traversal, symlinks pointing outside `node_modules/sqlite-vec-*`. Pattern lifted from op-audit snapshot path validation (memory `[[a1-op-audit-module]]` symlink-aware realpathSync).
- **NÃO FAZEMOS:**
  - Allow arbitrary loadExtension() paths em prod (security regression)
  - Disable load_extension globally (breaks sqlite-vec, breaks core search)
  - Skip dylib verification permanently — P3 extension obriga `NOX_VERIFY_EXTENSION_SHA256` em regulated tier
- **Cross-links:** D54, recon §3.4 + §10 D-A2T3-4, spike Phase 4 + Phase 8 PASS results, memory `[[a1-op-audit-module]]`.
- *Origem:* sessão 2026-05-24, Toto §10 sign-off, hardened via P0 spike empírico.

#### D58 — `reads_audit` retention env-driven 90d default + archive (não delete) policy

- **Pergunta:** Quanto tempo manter read trail antes de archive-out? 30d (privacy max) / 90d (compliance default) / indefinite (storage blow-up) / env-driven?
- **Decisão:** **Env-driven `NOX_READS_AUDIT_RETENTION_DAYS` default 90, archive policy (não delete)** (recon §10 D-A2T3-5 option d). Move logic em separate `nox-mem-audit-archive.db` file (também SQLCipher-encrypted, same key); main `reads_audit` mantém append-only invariant.
- **Por quê:**
  - Alinha com `retention_days` schema convention existente (chunks daily=90d, lesson=180d, decision=365d, feedback/person=NULL) — operator aprende UM padrão só
  - Archive (não delete) preserva forensic completeness — reviewer pode reconstruir histórico full
  - 30d default (option a) curto demais pra quarterly compliance reviews
  - Indefinite (option c) explode storage em high-cardinality search workloads (estimate ~100k+ rows/month em dev ativo, ~5MB/month)
  - Env-driven permite regulated user override (`NOX_READS_AUDIT_RETENTION_DAYS=365`) sem code change
- **Implementation note:**
  - Cron weekly (NOT daily — table will be small, weekly suffices)
  - Archive mechanism é LOGICAL (separate file), main table never DELETEs (preserves trg_no_delete invariant)
  - Query union: `SELECT * FROM reads_audit WHERE ts >= now() - retention UNION ALL SELECT * FROM archive.reads_audit WHERE ts < now() - retention`
  - Archive file rsync-friendly off-box for regulated tier (opt-in, NÃO default — alinha com `[[no-f09-offsite-backup]]`)
  - Storage cost: ~50 bytes/row × 100k = 5MB/month — negligible em DB que já tem 62.9k chunks @ ~200MB
- **NÃO FAZEMOS:**
  - DELETE rows do main table (quebra append-only invariant cravado D55+W2-1)
  - Auto off-site backup (`[[no-f09-offsite-backup]]` memory, Toto rejeitou 2× já)
  - Retention applied ao `ops_audit` (continua indefinite — destructive ops são raros, ~12/day; bounded growth)
  - Retention applied ao `audit_checkpoints` (chain integrity exige todos checkpoints — indefinite mandatory)
- **Cross-links:** D54, D55, recon §6 retention table, memory `[[no-f09-offsite-backup]]`, schema v.30 bump.
- *Origem:* sessão 2026-05-24, Toto §10 sign-off, retention pattern alinhado com `retention_days` schema convention.

#### D59 — Close cap@500 mem0 gap via ingest-side concentration is structurally non-viable; ship two-metric narrative

- **Pergunta:** Após o gate Q4 Phase 2 ficar dependente de superar mem0 em métricas cross-system, três caminhos foram explorados em 2026-05-23/24 para fechar o gap de **−0.0397 nDCG@10** que nox-mem hybrid@500 (0.0918) tinha vs mem0@500 (0.1315). É possível fechar esse gap sem trocar o stack de modelos (Gemini, não OpenAI)?
- **Decisão:** **Não — ship a narrativa two-metric (nDCG@10 + coverage) já cravada no `docs/COMPARISON.md` rev4.** O gap structural é inherente ao mecanismo de comparação (`mem0` cap@500 = 500 extracted facts via LLM ingestion; nox-mem cap@500 = 500 raw chunks). Os três experimentos a seguir confirmam isso de forma independente:
- **Por quê:**
  1. **PR #337 — Query rewrite layer (Gemini Flash Lite)** falhou com **−11.8% nDCG@10** vs baseline. Hipótese: enriquecer queries cape@500 via LLM antes do retrieval. Resultado: ruído adicionado piora o ranking. Aprendizado: query-side pre-processing não compensa concentration mismatch.
  2. **PR #339 — E+F+H combo (KG traversal + RRF k=20 + top-k expansion)** retornou **NEUTRAL +2.4%** com gap **persistente**. Apenas F (RRF k=20) carregou o ganho (+0.0022). E (KG traversal) foi dead-weight com +600ms penalty. H (top-k expansion) regrediu adversarial −7.9% a −13.8%. Hub-entity centrality failure: Melanie/Caroline cover 22-40% de 583 entities. Aprendizado: nenhum dos três é suficiente isoladamente nem combinado.
  3. **PR #341 — A2 chunk summarizer (Gemini Flash Lite, atomic-fact mem0-style)** falhou pior: **−34% nDCG@10 full corpus (0.4509 → 0.2973), −69% no cap@500 (0.0918 → 0.0645)**. 3 mecanismos de falha: (a) LoCoMo turns curtas demais (mean 144 chars) — 40% retornam "no facts found"; (b) LongMemEval session compression 95-99% perde verbatim signal — adversarial/preference/user-quote subsets viram 0.00; (c) embeddings densas sobre fact bullets clusterizam denso demais. Custo: $0.30 Gemini, 6,822 chunks summarized em 18min + 44min ingest. Template vencedor (de 3 testados em mini-ablation n=10): A — atomic-fact extraction.
- **Estrutura confirmada:** Os 3 paths exploraram 3 vetores distintos (query-side rewrite, hybrid graph+RRF, ingest-side LLM concentration). Todos falharam de modos DIFERENTES. Evidência forte que **a vantagem mem0@500 é a concentração de ingest (500 facts extraídos LLM-side com viés-de-saliência embutido)** vs **nox-mem@500 (500 raw turns sem concentração)**. Não é replicável dentro do hybrid sem mudar o paradigma de ingest.
- **Design intel preservado (Lab Q1 parking-lot):** A2 **WON em 4 subsets full-corpus** quando aplicado: multi-hop 0.75 / single-session-assistant 0.63 / temporal-reasoning 0.62 / open-domain 0.50. A2 **FATALLY FAILED em 3 subsets** (0.00): adversarial / single-session-preference / single-session-user. Esta assimetria sugere um **hybrid-of-hybrids router** — indexar AMBOS raw + summarized chunks, routing por detected query intent. Concentration para analytical/multi-hop; verbatim para adversarial/preference/quote. Carved em `[[d59-implement-pain-weighted]]` follow-up para Lab Q1.
- **Implementation note:**
  - Ship narrativa `docs/COMPARISON.md` rev4 (já em main): "production-realistic full-corpus advantage" (nDCG@10 0.4509, +243% vs mem0 cap-imposed) + honest disclosure do trade-off cap@500
  - Q4 Phase 2 gate: **two-metric (nDCG@10 + coverage threshold ≥87%)** — captura tanto qualidade quanto cobertura, evita o jogo de cap-cherry-picking
  - Encerrar todas as 3 branches como archived NEGATIVE com per-subset breakdowns preservados em branch remotes
  - NÃO tentar 4o caminho de concentration pré-launch Wed 2026-06-03
- **NÃO FAZEMOS:**
  - Buscar concentration parity com mem0 dentro da arquitetura hybrid atual (3× rejected; structural mismatch)
  - Trocar Gemini → OpenAI/Claude embeddings para emular extracted-fact density (Toto rejeitou explicitly 2026-05-24, `[[user-accepts-gemini-key-risk]]`)
  - Apresentar cap@500 nDCG@10 como single-metric headline (esconde o trade-off — narrativa rev4 já corrige)
- **Cross-links:** PRs #337, #339, #341 (all closed/archived), `docs/COMPARISON.md` rev4, memory `[[honest-cross-system-framing]]`, `[[adapter-response-shape-validation]]`, `[[no-getdb-in-eval-scripts]]`, `[[shared-loader-canonical-pattern]]`, NÃO FAZEMOS §1 item 29.
- *Origem:* sessão 2026-05-23/24, três experimentos independentes 2026-05-23 23:30 BRT a 2026-05-24 11:30 BRT, Toto sign-off "Fechar e arquivar" 2026-05-24 13:40 BRT.

---

### 2026-05-28 — Phase G EverMemBench 5-batch learnings (D60-D63)

#### D60 — Rerank shipped opt-in, NÃO default

- **Context:** Phase G EverMemBench 5-batch validation (PRs #367 + #369 merged) — batch 004 single-shot dizia F_MH +8pp (5× lift, "breakthrough"); 5-batch revelou +1.61pp marginal (95% CI [3.97, 9.69] sobrepõe baseline 5.22%). MA dim regrediu -3 a -4pp (invisível em batch 004 por selection bias). F_SH sign-flipped (batch -6.12 vs 5-batch +0.40) — regressão era batch-specific.
- **Decisão:** MiniLM-L-6-v2 cross-encoder rerank shipped **opt-in** via `--rerank` flag / `NOX_RERANKER_ENABLED=1` / `/api/answer?mode=exploratory`. **Default OFF.** PR #367 code stayed merged (env-gated).
- **Rationale:**
  - 5-batch honest trade-off: F_MH +1.61pp marginal, Overall -0.96pp, MA_C -4.00pp / MA_P -2.80pp / MA_U -3.84pp, latência +3.7s p50
  - Trade-off é workload-dependent (hard-recall multi-hop workloads ganham; head-precision + entity lookup + MA workloads perdem) — não universal-win
  - Phase D config (rerank OFF) permanece canonical headline: **62.22% nDCG@10 > MemOS 59.27%** — Phase G NÃO compete com esse headline, é trade-off study
  - MemOS F_MH gap (18.94%) fechou só 11.7% com rerank (5.22% → 6.83%); remaining 12.11pp provavelmente requer multi-query expansion ou query decomposition (Lab Q2)
- **Não-objetivo:** rerank como default universal. Re-evaluation trigger: adaptive query classifier (D60-follow-up Lab Q1 #1) que enable always-on rerank COM routing inteligente por query type.
- **NÃO FAZEMOS:**
  - Ship rerank como default sem adaptive classifier que mitigue MA regression
  - Citar batch 004 +8pp em materials marketing ou paper (single-batch overclaim)
  - Apresentar rerank como win em head-precision ou MA workloads (evidência contrária)
- **Cross-links:** PRs #367 (batch 004 baseline, env-gated) + #369 (5-batch validation + RESULTS-PHASEG-5BATCH.md), memory `[[phase-g-minilm-multi-hop-breakthrough]]`, `[[cross-encoder-trade-off-shape]]`, `[[single-batch-gates-unreliable-5x-overstate]]`, `[[memory-awareness-dimension-must-be-audited]]`.
- *Origem:* sessão 2026-05-28. 5-batch agent `aa153b5d66b9a9fbe` (~$3.00 ~93min). Cumulative Phase G: ~$3.90.

---

#### D61 — Optional install path para rerank dependencies

- **Context:** Autonomy pillar preservation — nox-mem core pitch é "um arquivo SQLite, `cp` é backup". Rerank deps (sentence-transformers + torch/onnxruntime) pesam ~500MB.
- **Decisão:** rerank deps NÃO bundled em `nox-mem` core. Optional install `pip install nox-mem[rerank]` (ou equivalent extras_require em `pyproject.toml` / `package.json` devDependencies opcional). Core permanece sqlite-only.
- **Rationale:**
  - "nox-mem é um arquivo SQLite" pitch (vs Zep "precisa Neo4j", vs mem0 "precisa OpenAI") é fundamental para Autonomy positioning
  - ~500MB deps obrigatórios quebraria essa narrativa para usuários que não precisam de rerank
  - Pattern da indústria: `pip install transformers[torch]`, `pip install sentence-transformers[onnxruntime]` — users opt-in explicitamente
  - VPS Hostinger 4 vCPU / 16GB RAM: ~1.1GB RAM para 4 processos MiniLM paralelos — aceitável mas não obrigatório para todos os deploys
- **NÃO FAZEMOS:**
  - Bundle sentence-transformers/torch em nox-mem core install
  - Fazer rerank dep obrigatória sem gate de opt-in explícito
- **Cross-links:** D60 (rerank opt-in decision), memory `[[parallel-crossencoder-cpu-scaling]]`, `[[cross-encoder-trade-off-shape]]`.
- *Origem:* sessão 2026-05-28, derivado de D60 + Autonomy pillar preservation.

---

#### D62 — 5-batch + 95% CI methodology canonical para gate decisions

- **Context:** Phase G batch 004 single-shot (+8pp F_MH) foi initial gate candidate — 5-batch validation revelou apenas +1.61pp marginal, com F_MH 95% CI sobrepondo baseline. Batch 004 era +1.4σ upper-tail outlier dos 5 batches (per-batch F_MH: 004=10 / 005=4 / 010=6 / 011=6 / 016=8.2). Single-batch overstated efeitos 3-6× across categories.
- **Decisão:** Single-batch eval results são **"preliminary signal"**, não decision gates. Ship/reject claims requerem **5-batch + 95% CI lower bound > baseline**. Canonical 5-batch set EverMemBench: `004, 005, 010, 011, 016`.
- **Rationale:**
  - Per-batch variance EverMemBench: F_MH σ ~2.3pp, F_HL σ ~5pp, F_SH σ ~3pp, MA_C/P/U σ ~3pp. Qualquer single-batch Δ < 2σ é provavelmente noise floor.
  - Sign-flips e selection bias são frequentes em single-batch: F_SH flippou (batch -6.12 vs 5-batch +0.40); MA regression invisible em batch 004 por selection bias (batch 004 já tinha pior MA dos 5).
  - Cost-benefit: 5-batch eval ~4× single-batch ($3 vs $0.75) — ROI positivo vs paper credibility risk de single-batch overclaim. Phase G pagou $3.75 total pra evitar overclaim.
  - Precedente cascata: D59 três experimentos independentes confirmaram pattern; D62 generaliza pra todos os evals futuros.
- **Aplicação operacional:**
  - "Preliminary signal" do single-batch pode (e deve) informar hipóteses, triggerar 5-batch run, guiar ablation design — mas NÃO decide ship/reject sozinho
  - PRs que reportam eval results DEVEM incluir se são single-batch (preliminary) ou 5-batch (decision-grade)
  - Se 5-batch indisponível imediatamente, single-batch result DEVE incluir per-batch CI estimate dos baselines históricos + flag "preliminary — CI não confirma"
- **NÃO FAZEMOS:**
  - Gate decisions de ship/reject baseadas em single-batch result sem CI confirmation
  - Citar single-batch numbers como headline em paper ou GTM materials sem CI bounds
  - Assumir que single-batch "breakthrough" sobreviverá 5-batch validation sem verificar σ historical
- **Cross-links:** PRs #367 + #369, memory `[[single-batch-gates-unreliable-5x-overstate]]`, `[[phase-g-minilm-multi-hop-breakthrough]]`, D60.
- *Origem:* sessão 2026-05-28, lesson cravada pós Phase G batch 004 → 5-batch delta revelation.

---

#### D63 — MA dim (Memory Awareness) mandatory em eval reports de retrieval changes

- **Context:** Phase G batch 004 single não reportou MA dim regression. 5-batch revelou MA_C -4.00pp / MA_P -2.80pp / MA_U -3.84pp — cross-encoder rerank rank por query-chunk relevance, NÃO por user-context maintenance, logo profile/entity chunks get displaced silently.
- **Decisão:** Memory Awareness sub-dims (MA_C/MA_P/MA_U) **sempre reportados** em qualquer eval que mude retrieval pipeline. Não basta F_SH/F_MH/F_HL/F_TP/MC/OE.
- **Rationale:**
  - MA é "silent killer dim" — não aparece em traditional retrieval metrics (precision/recall/nDCG/MRR). Requer eval queries explicit testing context understanding + profile recall + preference updates.
  - Cross-encoder rerank é principal MA-regressor identificado até agora. Multi-query expansion, query decomposition, KG path retrieval — todos precisam ser testados em MA dim antes de ship.
  - nox-mem entity file format (compiled/frontmatter/timeline) + section_boost provavelmente PROTEGE MA via boost garantido de entity chunks — hipótese a verificar empiricamente antes de MA-protection mechanism (Lab Q1 #2).
  - Lab Q1 #2 (MA-protection mechanism): force `section_boost` entity files sobrevivem rerank displacement — architectural fix para o regression. Spec e PR separados depois.
- **Aplicação operacional:**
  - Eval PRs que modificam retrieval ranking DEVEM incluir MA_C/P/U numbers (ou explicitamente documentar por que MA eval não disponível + plano pra medir)
  - `docs/COMPARISON.md` updates futuros incluem MA dim quando competitors reportarem
  - Paper §5 e §6: MA regression discussion é differentiator de research maturity vs papers que só reportam F_SH/F_MH
- **NÃO FAZEMOS:**
  - Approve retrieval changes sem MA audit (mesmo que F_MH/F_HL positive)
  - Assumir que MA está OK se não foi medido — "não medido" ≠ "sem regressão"
  - Skip MA dim em evals por ser "expensive" — EverMemBench já inclui MA_C/P/U no mesmo run; zero custo adicional
- **Cross-links:** memory `[[memory-awareness-dimension-must-be-audited]]`, `[[cross-encoder-trade-off-shape]]`, `[[phase-g-minilm-multi-hop-breakthrough]]`, D60, D62.
- *Origem:* sessão 2026-05-28, pattern revelado por Phase G 5-batch (MA invisible em batch 004 por selection bias).

---

### 2026-05-29 — Wave A consolidated learnings (D64-D67)

#### D64 — KG densification REJECTED, sparse canonical

- **Context:** PR #384 Wave A — Phase KG densification test (2.77× entities + 2.99× relations target met) vs sparse baseline (PR #379).
- **Decisão:** Lab Q1 #4 KG path retrieval uses **sparse KG (~500 entities, ~800 relations)** as canonical. Densification REJECTED.
- **Rationale:**
  - 5-batch bench dense vs sparse: Overall -0.53pp regression / F_MH -1.60pp regression (sparse achieved +2.81pp vs Phase H v2; dense only +1.21pp) / latency 4-50× slower (307-353ms p50 vs 7-105ms)
  - Mechanism: dense KG dilutes 1-hop walk discriminator + boost noise (more entities matched per query = more chunks ranked up = top-K filled with marginal content)
  - MA gap NÃO density-bound — only MA_U responds (+1.68pp), MA_C + MA_P flat. Closing MA gap requires different mechanism (composability w/ KG path scoring Approach C ou MA-protection w/ KG anchor)
  - Coverage saturation: sparse already 90.84%, dense 97.24% marginal lift introduces noise across all queries
- **Re-evaluation trigger:** alternative KG mechanism (path scoring Approach C Q2) ou GPU + larger KG indexing approach.
- **NÃO FAZEMOS:**
  - Densify KG beyond ~500-800 entities for 1-hop walk
  - Run kg-build com gemini-2.5-flash full unless investigating Approach C
  - Use density as MA gap closure mechanism (refuted)
- **Cross-links:** PR #379 (sparse canonical), PR #384 (density test), memory `[[kg-density-refuted-sparse-canonical]]`, `[[kg-extract-density-bounds-signal-CEILING]]`, `[[lab-q1-4-kg-path-3of4-gates-win]]`.
- *Origem:* sessão 2026-05-29 Wave A — agent `a42c12f56e9e03b79` ~88min, $3.64 spent.

---

#### D65 — Multi-query expansion ship opt-in (biggest single F_MH knob)

- **Context:** PR #385 — Lab Q1 #3 Approach B sub-query decomposition (LLM splits query → N sub-queries → RRF union) 5-batch bench.
- **Decisão:** `NOX_MQ_ENABLED=1` env-gated, **default OFF**. Ship as opt-in for multi-hop-heavy workloads.
- **Rationale:**
  - F_MH +3.61pp 5-batch = **biggest single retrieval-side knob measured** (2× KG sparse +2.81pp, 2.5× Phase G rerank +1.61pp, 1.8× Phase AC +2.01pp)
  - 3/4 gates met (Overall -1.12pp narrowly misses -1pp tolerance; MA -1.38pp ✅; Latency 1.68× ✅)
  - Cost ~$0.0001/query (gemini-flash-lite decomposer free under quota); LLM overhead ~$0 in practice
  - Latency p50 +1085ms (1.68× baseline) — acceptable for opt-in advanced multi-hop mode
  - **Composability with KG sparse predicted +6.42pp F_MH combined = closes 41% of MemOS GPT-4.1-mini gap** (Wave B validation in-flight)
- **Não-objetivo:** ship MQ como default — Overall regression -1.12pp não justifica forcing latency cost em factual workloads.
- **NÃO FAZEMOS:**
  - Enable MQ default sem clean adaptive routing (Lab Q1 #1) ou composability validation
  - Use rerank simultaneously with MQ no current adapter (rerank OFF in Phase MQ for isolated measurement)
- **Cross-links:** PR #385, memory `[[lab-q1-3-multi-query-expansion-3of4-gates-win]]`, `[[mq-kg-mechanically-additive-prediction-6-42pp]]`, `[[f-mh-retrieval-bound-not-generation]]`, D60.
- *Origem:* sessão 2026-05-29 Wave A — agent `a1fc7084b0794845c` ~101min, $5 spent.

---

#### D66 — MA-protection Approach A ships opt-in com corpus mismatch caveat

- **Context:** PR #386 — Lab Q1 #2 Approach A bypass-entity (skip cross-encoder rerank para chunks `section IN ('compiled', 'frontmatter')`) 5-batch bench em EverMemBench (chat-only corpus).
- **Decisão:** `NOX_MA_PROTECTION_ENABLED=1` env-gated, **default OFF**. Mechanism corretamente implementado (32/32 unit tests pass) MAS validation corpus mismatch — Set E (entity chunks identified) = empty para 3125/3125 queries no EverMemBench (chat transcripts não têm section markers).
- **Rationale:**
  - **Unexpected positive bonus:** F_MH +4.02pp (2.5× Phase G Gemini's +1.61pp) + F_HL +4.34pp (1.7× Phase G's +2.58pp) — cross-encoder rerank on gpt-4.1-mini backbone amplifies hard-recall lift significativamente vs Gemini (lesson `[[gpt-4-1-mini-amplifies-rerank-hard-recall-25x]]`)
  - **MA recovery FAILED (0%, actually -6.55pp worse than baseline)** — bypass-entity Set E empty, mechanism never fired
  - **Composability path identified:** extend bypass criterion to `(section IN compiled/frontmatter) OR (chunk_id IN kg_evidence_chunks_for_query_entities)` — uses KG path retrieval entity lookup (PR #379) to identify protected chunks. Works on any corpus.
  - Wave B KG+MAP bench validates composability (in-flight)
  - Validation deferred to prod-style corpus (nox-mem prod 183 entity files) ou KG-anchored composability — bench result on EverMemBench tells us nothing about mechanism efficacy
- **Aplicação operacional:**
  - Code production-ready, ship as opt-in immediately
  - DO NOT use Phase MAP single bench results to argue against bypass-entity mechanism — corpus was wrong
  - Wave B KG+MAP results determine future investment direction
- **NÃO FAZEMOS:**
  - Enable MA-protection default sem corpus que tem entity markers ou KG-anchored extension
  - Cite -6.55pp MA regression como mechanism failure (was corpus mismatch)
  - Skip Set E instrumentation em future MA-protection benches (lesson `[[empirical-set-e-empty-confirms-mechanism-not-corpus]]`)
- **Cross-links:** PR #386, memory `[[lab-q1-2-ma-protection-corpus-mismatch]]`, `[[ma-protection-needs-entity-corpus-or-kg-anchor]]`, `[[gpt-4-1-mini-amplifies-rerank-hard-recall-25x]]`, D60.
- *Origem:* sessão 2026-05-29 Wave A — agent `ae97162c2b0aa6033` ~189min, $4.50 spent.

---

#### D67 — Backbone portability claim revised 2.1× → 1.6× (5-batch correction)

- **Context:** PR #372 Phase H v2 batch 004 single dizia nox-mem 54.15% vs MemOS 42.55% = +11.6pp (implying 2.1× portability ratio Gemini→GPT-4.1-mini swap). PR #377 5-batch validation revelou batch 004 was +1.7σ upper-tail outlier; 5-batch reality is +9.13pp.
- **Decisão:** nox-mem cross-backbone portability claim = **1.6× more portable than MemOS** (5-batch verified). Replace prior 2.1× single-batch claim em all materials.
- **Rationale:**
  - 5-batch swap math: nox-mem -10.54pp (Phase D 62.22% → Phase H v2 51.68%) vs MemOS -16.72pp (Table 4 Gemini 59.27% → GPT-4.1-mini 42.55%)
  - Ratio: 16.72 / 10.54 = 1.586 ≈ **1.6×**
  - Prior 2.1× was artifact of batch 004 outlier single-shot extrapolation
  - 1.6× still strong claim — robust + defensible across 5-batch CI
- **Aplicação operacional:**
  - Paper §5 (PR #382) já atualizado com 1.6× (revised)
  - GTM messaging (PR #383, README + COMPARISON.md + COMPETITIVE-POSITIONING.md) já atualizado com "what not to say" guardrails preventing future 2.1× regression
  - Memory `[[nox-mem-backbone-portability]]` já atualizado
  - Future single-batch claims que produzem outlier ratios devem flag as "preliminary, awaiting 5-batch confirmation" (D62)
- **NÃO FAZEMOS:**
  - Cite 2.1× em qualquer material novo (paper, GTM, blog, talks)
  - Use single-batch portability ratios as headline numbers without CI confirmation
- **Cross-links:** PRs #372, #377, #382, #383, memory `[[nox-mem-backbone-portability]]`, `[[phase-h-v2-cross-backbone-win]]`, `[[single-batch-gates-unreliable-5x-overstate]]`, D62.
- *Origem:* sessão 2026-05-29, 5-batch correction lesson aplicada cross-material.

---

#### D68 — Wave B composability dual finding: same-stage overlap vs different-stage additivity

- **Context:** Wave B testou 2 composabilidades em paralelo (PR #389 KG+MQ; PR #390 KG+MAP) sobre Phase H v2 baseline (gpt-4.1-mini). Resultado: mecanismos no MESMO stage do pipeline (KG+MQ ambos retrieval-side) OVERLAP em 90.8% co-fire rate (residual -1.61pp vs +6.42pp additive prediction). Mecanismos em DIFERENTES stages (KG retrieval + MAP rerank-protection) compõem ADDITIVELY no F_MH (+4.04pp ≈ standalone MAP +4.02pp) E entregam partial MA recovery (+1.53pp vs MAP alone).
- **Decisão:**
  - **Ship Phase KGMAP opt-in** (PR #390 merged) via `NOX_ADAPTER_MODE=phaseKGMAP`. Default OFF. 3/4 gates passed (Overall -0.67pp ≤ -1pp tolerance + F_MH +4.04pp + MA partial recovery vs MAP alone). MA composite gate fail (-5.02pp vs Phase H v2) accepted como improvement vs prior opt-in standalone.
  - **REJECT Phase KGMQ default-enable** (PR #389 merged opt-in via `NOX_KG_MQ_COMBO=1` for max F_MH at any cost users only). 1/4 gates passed. Don't ship combo as default.
  - **Wave C orthogonal-stages hypothesis priorizada** — different-stage composability é mais robusto que same-stage; futuras explorações priorize MUDAR de stage (retrieval → rerank → routing → temporal) ao invés de stack mecanismos no mesmo stage.
- **Rationale:**
  - **Mechanism validation (mecanicamente alive):** Phase MAP standalone (PR #386) Set E empty 3125/3125 queries (corpus inert). Phase KGMAP Set E = 0.33 chunks/query × 90.7% queries com KG pool. Corpus-mismatch problem resolvido via KG anchor bridge.
  - **F_MH composability shape:** sub-additive (-2.79pp residual vs perfect additivity) mas LOAD-BEARING — KG path lift (+2.81pp) NÃO é dominado por MAP lift (+4.02pp); MAP standalone era corpus-inert na maioria das queries, KG anchor desbloqueia mecanismo em 90.7%.
  - **MA recovery shape:** partial. KG anchor protege chunks identificadas via `kg_relations` walk (entity-relation evidence). EverMemBench MA dim queries usuário hit PROFILE chunks (user-info type questions: "what's my user's email?"). Profile chunks rarely são entity-relation chunks. Q2 future direction = profile-chunk identification mechanism (ortogonal a KG entity walk).
  - **Same-stage overlap (KG+MQ 90.8% co-fire):** validates a teoria que mecanismos no mesmo stage do pipeline convergem nas mesmas chunks (KG entity-walk identifica chunks A, MQ sub-query decomposição traz chunks A também via reformulações). RRF union sobre ambos = same boost twice. Not additive in practice.
  - **Different-stage additivity (KG+MAP):** retrieval expansion + rerank protection acting em diferentes pipeline stages compõem melhor. Stage orthogonality > score-merge non-conflict como composability principle.
- **Aplicação operacional:**
  - **Lab Q1 priorities final reorder:** 🥇 MQ canonical multi-hop (#385) + 🥇 KG sparse standalone (#379) + 🥇 KG+MAP opt-in combo (#390 NEW); 🚫 KG+MQ default REJECTED (#389 opt-in only); 🟡 AC clean (#381) + MAP standalone (#386) opt-in marginais
  - **Wave C candidates:** Triple KG+MQ+MAP (validate full pipeline-stage additivity); KG+MAP+temporal (3 stages); Profile-chunk identification (close remaining MA -5.02pp gap, NOT entity-chunk class)
  - **Paper §5 dual finding revision priorizada** — PR #382 §5 atual tem old additivity hypothesis (+6.42pp predicted KG+MQ). Revisar com:
    1. KG+MQ same-stage overlap (90.8% co-fire) refutes "retrieval-side knobs additive" naïve hypothesis
    2. KG+MAP different-stage additivity (+4.04pp on F_MH + partial MA recovery 0.33 chunks/q × 90.7% queries) validates "orthogonal pipeline-stages compose" refined hypothesis
  - **GTM messaging update:** "Hybrid retrieval+protection mode (opt-in)" como concrete pairing message; substituir prior "41% MemOS gap closure via composability" claim com "30% gap closure via best retrieval-side knob OR 26% via composable retrieval+protection mode (opt-in)"
  - **MemOS F_MH gap closure revised** (KG+MQ 30%, KG+MAP 26%, triple stretch predicted ~33-40%)
- **NÃO FAZEMOS:**
  - Default-enable KG+MQ combo (PR #389 opt-in only para max F_MH users)
  - Default-enable KG+MAP combo (PR #390 opt-in para users que precisam multi-hop + partial MA recovery)
  - Cite "41% MemOS gap closure via composability" em qualquer material novo (refuted via KG+MQ overlap)
  - Cite "KG anchor recovers MA cost" sem "partial" qualifier (+1.53pp recovery, gap remaining -5.02pp)
  - Future composability testa MESMO stage (e.g. KG + KG-variant, MQ + query-rewrite) — Wave B mostra overlap dominant; priorize stage orthogonality
- **Cross-links:** PRs #379 (KG sparse), #385 (MQ), #386 (MAP standalone), #389 (KG+MQ), #390 (KG+MAP), memory `[[lab-q1-wave-b-kgmap-3of4-gates-ship-opt-in]]`, `[[kg-mq-overlap-refutes-additivity]]`, `[[kg-anchor-fires-on-chat-corpus-validates-composability]]`, `[[kg-and-rerank-compose-additively-on-fmh]]`, `[[ma-recovery-needs-profile-chunks-not-entity-chunks]]`, D64, D65, D66.
- *Origem:* sessão 2026-05-29 Wave B — agents `kgmq-bench` (recovery) + `a0750026ed989b801` (KG+MAP). Total Wave B ~$10 budget across both benches. Wave A→B closure complete; Wave C queued.

---

#### D69 — Wave C triple REJECT default + F_MH ceiling DISCOVERED at retrieval-stage stacking

- **Context:** Wave C triple combo (KG+MQ+MAP) bench partial 2/5 batches (OpenAI quota exhausted mid-batch 010, preflight saved batches 011+016). F_MH REGRESSED -1.21pp vs Phase H v2 baseline (triple 2.00% vs baseline 3.21% vs best single opt-in KG+MAP 7.25%). Additivity residual -11.65pp = MOST NEGATIVE composability residual ever observed in Wave A/B/C. MA composite recovered +1.81pp vs KG+MAP alone (only PASS gate). 1/3 strict gates → REJECT default.
- **Decisão:**
  - **Ship Phase Triple as opt-in only** (PR #394 merged) via `NOX_ADAPTER_MODE=phaseTriple`. Default OFF. Artifacts shipped (adapter mode + smoke tests + bench scripts + aggregator) for future re-runs. Document corpus-mismatch + ceiling caveat.
  - **F_MH RETRIEVAL CEILING CONFIRMED** ≈ 7.25% (Wave B KG+MAP best). Stacking additional retrieval-stage mechanisms cannot escape this ceiling because KG+MQ 90.8% co-fire overlap (D68 finding) dominates top-K candidates; MAP rerank protection then inhibits demotion of redundant chunks. Result: answer model receives LESS diverse evidence than single-stage best opt-in, F_MH multi-hop reasoning fails.
  - **Q3 Iterative Retrieval (PR #393 spec) elevated** from "future direction" to **TOP F_MH lever**. Wave C empirically validated the orthogonal-stage hypothesis: F_MH ceiling cannot be escaped by retrieval-stage stacking; need answer/orchestration-stage mechanisms (multi-round retrieve-reason). Q3 ETA: spec freeze 2026-06-15 → POC 2026-06-30 → 5-batch 2026-07-15 → ship 2026-08-01.
  - **Re-run Wave C 5-batch CLEAN pending OpenAI quota top-up** (~$5). F_MH 2.00% on 2/5 batches could be lower-tail variance OR structural cap. Re-run will clarify magnitude but unlikely to change REJECT verdict (even if F_MH revealed as 4-5%, still below KG+MAP 7.25%).
- **Rationale:**
  - **Mechanism failure mechanism:** KG+MQ 90.8% co-fire (D68) means both surface same first-hop neighborhood chunks. MAP applied at rerank stage protects 14.52% of those (already-redundant) chunks. Answer model top-K is dominated by first-hop entity neighborhood. Bridge entities for second-hop multi-hop reasoning are ABSENT (filtered out by redundancy). F_MH catastrophic.
  - **Empirical validation of D68 orthogonal-stages hypothesis:** Wave B showed retrieval+rerank (KG+MAP) compose additively because they act on different pipeline stages. Wave C shows retrieval+retrieval+rerank (KG+MQ+MAP) DOES NOT compose because two retrieval mechanisms overlap structurally even with rerank protection on top.
  - **Cumulative F_MH learning matrix confirms ceiling ≈ 7-8% on gpt-4.1-mini with retrieval-side knobs only.** Path to closing remaining 11pp MemOS gap requires:
    1. Orthogonal-stage answer/orchestration mechanism (Q3 Iterative Retrieval; predicted +3-5pp)
    2. Backbone upgrade (Backbone Matrix in-flight; could close 30-50%+ via frontier reasoning over our retrieval pipeline)
    3. Q4 Profile-chunk MA-targeted (PR #392 spec; F_MH indirect via classifier routing)
  - **Latency compound effect:** Triple latency 3.7× baseline. Even if F_MH had worked, latency forces opt-in. Composition latency compounds; future composability stacks must measure compound latency, not per-mechanism.
- **Aplicação operacional:**
  - **Lab Q1 priorities final state (post-Wave-C):**
    🥇 MQ canonical multi-hop (#385)
    🥇 KG sparse standalone (#379)
    🥇 KG+MAP opt-in combo (#390)
    🚫 Triple combo (#394) — opt-in only, REJECT default
    🚫 KG+MQ combo (#389) — opt-in only, REJECT default
    🟡 AC clean (#381) + MAP standalone (#386) opt-in marginais
  - **Q3 Iterative Retrieval (PR #393) elevated:** top F_MH lever post-current waves
  - **Backbone Matrix (in-flight):** cheapest F_MH gap closure path if frontier backbones deliver
  - **Wave C re-run policy:** dispatch ~$5 5-batch CLEAN AFTER user tops up OpenAI quota. If F_MH stays ≤4% → REJECT permanently. If F_MH 5-8% → REJECT stands (still below KG+MAP). If F_MH ≥8% → re-evaluate gates (unlikely).
  - **Paper §5 third revision needed** (cumulative Wave A/B/C): replace "composability closes 41% MemOS gap" → "26% closure via single best opt-in; F_MH retrieval-stage ceiling discovered; orthogonal-stage Q3 in development to break ceiling"
  - **GTM messaging update:** don't claim triple/composability for F_MH. Concrete narrative: "best opt-in (KG+MAP) closes 26% F_MH gap; orthogonal-stage iterative retrieval predicted to close additional 15-25% (Q3 development)"
- **NÃO FAZEMOS:**
  - Default-enable Triple combo (PR #394 opt-in only, REJECT default)
  - Claim "composability solves F_MH gap" em qualquer material novo (refuted 3× now: KG+MQ overlap, KG+MAP partial, Triple regression)
  - Stack additional retrieval-stage mechanisms para F_MH (Wave C is the empirical falsification)
  - Use single-batch Wave C result (2.00% F_MH) as headline magnitude — partial 2/5 only; await re-run for magnitude certainty (mechanism conclusion stands regardless)
  - Skip preflight billing on bench dispatch — Wave C 011+016 validated preflight saves compute when quota exhausted
  - Re-run Wave C without OpenAI quota top-up — fast-fail expected (already 429 insufficient_quota)
- **Cross-links:** PR #394 (Wave C triple), #393 (Q3 Iterative spec), #390 (Wave B KG+MAP), #389 (Wave B KG+MQ), #379/#385/#386 (Lab Q1 standalone knobs), memory `[[wave-c-triple-reject-fmh-ceiling-found]]`, `[[wave-c-triple-fmh-cap-by-mq-kg-overlap-confirmed]]`, `[[openai-insufficient-quota-needs-fast-fail-not-backoff]]`, `[[preflight-billing-saves-batches-not-just-time]]`, `[[wave-c-triple-latency-3-7x-overhead]]`, `[[2-batch-partial-still-informs-mechanism-not-magnitude]]`, D68.
- *Origem:* sessão 2026-05-29 evening BRT — agent `acc6dd1377940d6ff` ran ~79min, $5 spent (OpenAI quota exhausted mid-run), PR #394 merged 22:55 UTC. Wave C ceiling discovery is strategic inflection — research focus shifts from composability stacking to orthogonal-stage mechanisms (Iterative Retrieval Q3 + Backbone Matrix in-flight).

---

#### D70 — Gemini-3-flash ship opt-in primary recommendation

- **Context:** PR #397 Backbone Matrix — Gemini-3-flash-preview 5-batch validado SOTA: Overall 63.28% (+20.73pp vs MemOS) + MA 88.42% (+32.74pp vs MemOS) com o mesmo pipeline Phase H v2 baseline. Comparado a gpt-4.1-mini default: +11.60pp Overall + +15.08pp MA, 60% mais barato por query.
- **Decisão:** Ship Gemini-3-flash-preview como opt-in primary recommendation via `NOX_ANSWER_BACKBONE=gemini-3-flash-preview`. Default OFF — gpt-4.1-mini permanece default até: (a) 30-day prod stability, (b) LoCoMo e2e Gemini-3-flash validation, (c) Gemini-3-flash GA (sem "preview" tag). Default switch gateado em Gemini-3-flash GA.
- **Rationale:**
  - +11.60pp Overall + +15.08pp MA vs gpt-4.1-mini a mesma dependência Gemini-embed
  - 60% cheaper per query vs gpt-4.1-mini
  - "preview" tag = risco de deprecação antes Q3; não assumir estabilidade de produção
  - Compõe com Wave A/B/C knobs (pipeline stage diferente — orthogonal)
  - Backbone upgrade é cheapest remaining F_MH lever (D69 discovery): frontier reasoning over our retrieval pipeline
- **Aplicação operacional:**
  - Documentar `NOX_ANSWER_BACKBONE=gemini-3-flash-preview` em README opt-in section + api-reference
  - GTM messaging: "60% cheaper + 11pp accuracy lift (opt-in)" — não afirmar como default
  - Paper §5: adicionar §5.3 Backbone Sensitivity com Backbone Matrix 5-batch table
  - Gate default switch: monitorar Gemini-3-flash GA announcement + LoCoMo e2e result (PR #396/#400/#404)
- **NÃO FAZEMOS:**
  - Default-switch para Gemini-3-flash antes de GA + cross-bench validado
  - Dropar gpt-4.1-mini default antes de Gemini-3-flash production-stable
  - Afirmar "Gemini-3-flash-preview é production-ready" sem qualificação "preview/opt-in"
  - Usar Gemini-3-flash-preview como backbone em benchmarks comparativos sem declarar explicitamente (honestidade metodológica)
- **Cross-links:** PR #397, memory `[[backbone-matrix-gemini-3-flash-overall-ma-sota]]`, D67 (portability), D69 (Q3 Iterative Retrieval como complemento orthogonal-stage).
- *Origem:* sessão 2026-05-29 evening BRT — Backbone Matrix 5-batch validation.

---

#### D71 — Production SOTA dimensions cravadas como GTM differentiators canônicos

- **Context:** PR #403 Latency/cost/footprint measurement bench. Números medidos: KG path p50 2.5ms / p95 6.1ms (sub-10ms class); retrieval $0.0000013/query; KG path $0.00/query (vs Mem0 $0.001/query = 769× mais caro); RSS idle 399MB; scaling +15MB 10× concurrent; arquitetura single-process self-hosted (vs Zep/Mem0/MemOS multi-service).
- **Decisão:** Cristalizar 4 production SOTA claims como GTM differentiators canônicos. Publicar em README + COMPARISON.md + COMPETITIVE-POSITIONING.md:
  1. **Sub-10ms KG path** (2.5ms p50 / 6.1ms p95) — latency class única vs market
  2. **$0/query KG path** (SQL+regex, zero LLM cost) — competitor-uncontested
  3. **769× mais barato** que Mem0 em retrieval (Gemini embed path $0.0000013 vs Mem0 $0.001)
  4. **Single-process self-hosted** (399MB RSS idle) — ops simplicity vs multi-service competitors
- **Rationale:**
  - Production-side metrics são competitor-uncontested: Mem0/MemOS/Letta/Zep não publicam latency breakdown
  - $0/query KG path é genuinamente único — resto do mercado é SaaS ou compute-paid
  - Sub-10ms p50 KG path = latency class diferente de hybrid (529ms p50)
  - Self-hosted single-process = ops simplicity advantage tangível e auditável
- **Aplicação operacional:**
  - README: adicionar "Production performance" section com 4 claims + metodologia (n=50 concurrent)
  - COMPARISON.md: adicionar coluna latency/cost/footprint vs Mem0/Zep/MemOS/Letta
  - COMPETITIVE-POSITIONING.md: seção "Production ops" com 4 differentiators
  - Paper §5: adicionar §5.4 Production Performance com metodologia bench PR #403
- **NÃO FAZEMOS:**
  - Afirmar "nox-mem bate Zep" em standard hybrid 529ms vs Zep <100ms (Zep claim unverified percentile; framing honesto: "KG path 2.5ms vs Zep unverified <100ms claim")
  - Anunciar standard hybrid p50 529ms como SOTA (Gemini API domina; local embed mudaria números)
  - Afirmar cost/footprint superiority sem metodologia explícita e data do bench
- **Cross-links:** PR #403, memory `[[production-sota-latency-cost-2026-05-30]]`.
- *Origem:* sessão 2026-05-30 ~02:00 UTC — production bench measurement.

---

#### D72 — Classical multi-hop QA dual SOTA cravado (MuSiQue + HotPotQA) + EverMemBench F_MH paradox RESOLVIDO

- **Context:** PRs #407 + #408 — MuSiQue F1 58.62% (+22.82pp vs IRCoT iterativo, +8.92pp vs EX(SA) supervisionado) + HotPotQA ans_F1 73.37% (acima do DPR+FiD reader SOTA range 65-72%). Ambos sem treinamento especializado. Validação dual-benchmark em datasets públicos reproduzíveis. Resolve o paradoxo EverMemBench: F_MH gap de -13 a -16pp no EverMemBench NÃO é fraqueza de reasoning multi-hop — nox-mem é SOTA em multi-hop QA clássico; o gap é estrutural ao corpus EverMemBench (longos conversation chains + scoring estrito).
- **Decisão:**
  - Cristalizar "SOTA em classical multi-hop QA sem treinamento especializado" como claim canônico (dual-benchmark validated = strongest claim type).
  - **Reframe Q3 priorities:** Q3 IterB (ReAct) ainda relevante para EverMemBench-specific F_MH challenge — mas NÃO é indicador de weakness em multi-hop reasoning em geral.
  - **Atualizar GTM messaging:** substituir "F_MH gap indica weakness multi-hop" por framing correto: "SOTA em classical multi-hop (MuSiQue+HotPotQA); EverMemBench F_MH gap é desafio estrutural de corpus long-chain, não de reasoning".
- **Rationale:**
  - Dual benchmark validation = forma mais forte de SOTA claim
  - Ambos benchmarks públicos + reproduzíveis com metodologia documentada
  - Single-shot architecture supera métodos iterativos (IRCoT) e supervisionados (EX(SA)) — portabilidade metodológica confirmada
  - MuSiQue F1 58.62%: IRCoT baseline 35.80%, EX(SA) supervised 49.70% — gap vs ambos substancial
  - HotPotQA ans_F1 73.37%: DPR+FiD reader SOTA 65-72% — supera reader-level SOTA
  - Mecanismo: KG path retrieval + hybrid + compositional answer generation — arquitetura não-especializada
- **Aplicação operacional:**
  - GTM messaging: "SOTA em classical multi-hop QA (MuSiQue + HotPotQA) sem treinamento especializado"
  - Paper: adicionar §5.2 Classical Multi-hop QA SOTA + §5.5 EverMemBench F_MH paradox resolution
  - README + COMPARISON.md: seção "Multi-hop reasoning" com MuSiQue + HotPotQA numbers
  - Memory update: substituir `[[f_mh-retrieval-bound-not-generation]]` com framing refinado (retrieval-bound em EverMemBench corpus specifically, não em classical multi-hop)
  - Não citar "F_MH retrieval-bound" lesson sem qualificação LoCoMo+MuSiQue+HotPotQA refinement
- **NÃO FAZEMOS:**
  - Afirmar "F_MH SOTA no EverMemBench" — esse gap persiste (estrutural ao corpus)
  - Citar lesson anterior "F_MH retrieval-bound" sem refinamento (era válida para EverMemBench specifically, não para classical multi-hop)
  - Apresentar EverMemBench F_MH gap como indicador de reasoning weakness em talks/paper/GTM
  - Reportar MuSiQue/HotPotQA sem declarar metodologia (sem fine-tuning, Phase H v2 + KG path pipeline)
- **Cross-links:** PR #407 (MuSiQue), #408 (HotPotQA), memory `[[musique-sota-crushing-beats-ircot-ex-sa]]`, `[[hotpotqa-full-73-37-above-dpr-fid-sota]]`, `[[evermembench-fmh-resolved-as-corpus-structural-not-reasoning-weakness]]`, D69 (Q3 Iterative Retrieval reframe), D73 (mechanism class refinement).
- *Origem:* sessão 2026-05-30 07:00-11:30 UTC — MuSiQue 4.3h eval + HotPotQA 8h09m eval.

---

#### D73 — Q3 Iterative Retrieval mechanism class refinement: Self-Ask (F_HL) vs ReAct (F_MH)

- **Context:** PR #406 Q3 IterC POC Self-Ask 5-batch — F_HL +35.84pp BREAKTHROUGH (synthesis/high-level queries beneficiam de parallel sub-question decomposition) mas F_MH -0.40pp (zero lift em multi-hop chaining). Mechanism class distinction empiricamente validada: (A) parallel sub-question decomposition (Self-Ask) → ajuda synthesis, NÃO ajuda multi-hop chains; (B) sequential multi-round retrieve-reason (ReAct) → canonical para multi-hop chains. PR #393 spec Q3 IterB (ReAct) hipótese refinada por D72: urgência menor pois multi-hop reasoning broadly é SOTA (MuSiQue+HotPotQA); IterB ainda relevante especificamente para EverMemBench F_MH structural challenge.
- **Decisão:**
  - **Ship Q3 IterC opt-in** para F_HL synthesis use case via `NOX_ITERATIVE_RETRIEVAL=self-ask`. F_HL +35.84pp valida hipótese de decomposição paralela para synthesis queries.
  - **Q3 IterB (ReAct) permanece como candidato F_MH para EverMemBench specifically.** POC ainda vale $10-15 para confirmar/refutar — mas com urgência reduzida pós-D72 (multi-hop reasoning broadly RESOLVIDO via MuSiQue+HotPotQA SOTA).
  - **Refinamento da PR #393 spec:** separar IterB (ReAct, F_MH target) e IterC (Self-Ask, F_HL target) como sub-specs independentes com mecanismos distintos.
- **Rationale:**
  - Q3 IterC empiricamente wrong mechanism para F_MH (zero lift confirmado 5-batch)
  - Q3 IterC right mechanism para F_HL (35.84pp lift — maior single-mechanism F_HL lift ever observed)
  - Mechanism class distinction: sub-query decomposition converge para mesma vizinhança de first-hop que KG path (overlap) — não adiciona bridge entities para second-hop. ReAct loop explicitamente busca bridge entities via sequential reason → retrieve.
  - Per D72, EverMemBench F_MH gap é structural corpus challenge — IterB POC valor informativo (refuta/confirma) mas não resolve reasoning weakness (já não há)
  - F_HL +35.84pp é actionable: users que fazem synthesis/summarization queries terão ganho massivo opt-in
- **Aplicação operacional:**
  - Documentar `NOX_ITERATIVE_RETRIEVAL=self-ask` como F_HL opt-in em README + api-reference
  - PR #393 spec: split em §IterB (ReAct, F_MH EverMemBench) + §IterC (Self-Ask, F_HL synthesis) com mecanismos separados
  - GTM messaging: "F_HL synthesis mode (opt-in): +35.84pp accuracy em queries de síntese e alto nível"
  - Q3 timeline revisado: IterC shipped (opt-in); IterB POC budget $10-15 alocável sob demanda
  - Paper: citar IterC resultado em §5 como evidence de mechanism class distinction (empirical)
- **NÃO FAZEMOS:**
  - Ship Q3 IterC para F_MH workloads (wrong mechanism — zero lift confirmado)
  - Cancelar Q3 IterB POC (ainda relevante para EverMemBench F_MH specifically)
  - Afirmar "parallel decomposition fecha F_MH gap" (refutado empiricamente)
  - Tratar IterB e IterC como variantes da mesma spec (mecanismos fundamentalmente distintos)
- **Cross-links:** PR #406 (IterC POC), #393 (spec Q3), memory `[[q3-iterC-poc-self-ask-f-hl-breakthrough]]`, `[[orthogonal-stage-hypothesis-needs-mechanism-class-refinement]]`, D69 (Q3 elevado post-Wave C), D72 (F_MH paradox resolution reduz urgência IterB).
- *Origem:* sessão 2026-05-30 03:00-04:00 UTC — Q3 IterC POC 5-batch results.

#### D74 — Q3 IterB ReAct breaks F_MH ceiling on best backbone (D69 ceiling REFINED, NOT falsified)

- **Context:** PR #419 Q3 IterB ReAct 5-batch (n=3121, batches 004/005/010/011/016) on Gemini-3-flash bare baseline (D70 strongest available backbone). Two parallel verdicts: (A) vs gpt-4.1-mini Phase H v2 (project convention baseline): F_MH +4.82pp, Overall +11.02pp, MA +11.55pp — 4/4 gates PASS (SHIP_DEFAULT_CANDIDATE if confounding with backbone allowed). (B) vs gemini-3-flash bare (D70 backbone baseline): **F_MH +2.01pp clean ReAct lift** (6.02% → 8.03%), Overall -0.58pp (within 5-batch noise CI ±1.5pp), MA composite -3.53pp BORDERLINE-FAIL (similar Phase G rerank trade-off). Wave A/B/C ceiling 7.25% (D69) BROKEN by +0.78pp standalone. **D72 narrative refined:** F_MH still largely structural on EverMemBench, MAS orchestration adds +2pp on top of strongest backbone.
- **Decisão:**
  - **Ship Q3 IterB opt-in** via `NOX_ITERB_GEMINI=1` (and equivalent for gpt-4.1-mini backbone). MA -3.53pp trade-off makes default-on unsafe.
  - **D69 F_MH ceiling status: REFINED, NOT falsified.** Single-stage retrieval ceiling (KG+MAP+MQ triple) confirmed at 7.25%. Orchestration-stage ReAct loop adds ~+2pp on top of any backbone. F_MH gap remaining (~6pp to MemOS) treated as structural challenge of EverMemBench's chain length × cross-session compression — addressable only via composability (IterB + Wave A/B/C single-stage knobs).
  - **Composability matrix becomes Q1 priority.** Predict IterB additive (or sub-additive) with KG path (+2.81pp) / AC (+2.01pp) / MQ (+3.61pp). Pessimistic projection: IterB + Wave C triple = ~12.07% F_MH = ~41% MemOS gap closure. ⚠️ **CAVEAT 2026-05-31 (R0 sanity PR #423):** KG path component of composability projection REFUTED on Gemini-3-flash backbone — F_MH delta -0.01pp (mean 6.02% = identical to bare). +2.81pp lift was backbone-specific to gpt-4.1-mini. AC + MQ backbone-portability re-baseline in progress (Wave 2 Phase 1.5). See `[[kg-path-backbone-dependent-no-replicate-gemini-3-flash]]`. Net composability projection downgraded pending AC + MQ re-baseline outcomes.
- **Rationale:**
  - +2.01pp clean lift on best backbone = ReAct mechanism load-bearing (not artifact of weak baseline).
  - Two-baseline honest framing (vs H v2 AND vs gemini-3-flash bare) prevents the conflated +4.82pp claim from over-anchoring. Same lesson cravada `[[honest-cross-baseline-framing]]`.
  - 99.6% IterB applied (3107/3121), mean 4.25 rounds, 99.5% terminated `answer`, round-2 chunk overlap mean 0.257 (LOW — ReAct exploring NEW evidence, sweet spot). Set E instrumentation confirms mechanism healthy.
  - MA -3.53pp borderline-fail acceptable for opt-in but disqualifies default-on (paying noise-Overall for F_MH lift only worth it when user opts in for multi-hop workloads).
  - Cost $0.00295/q within $0.005 budget = ship-economic. 5940ms p50 latency acceptable for offline analytics (not real-time chat).
- **Aplicação operacional:**
  - GTM messaging: "F_MH ceiling broken +2.01pp clean lift via ReAct on best backbone (opt-in)"
  - Paper §5 fourth revision: add IterB section + composability matrix + dual-baseline reporting table
  - README + COMPARISON.md + COMPETITIVE-POSITIONING.md: add 11th SOTA-tier dimension (F_MH ceiling break)
  - ROADMAP v5.0: Q3 IterB graduates from "research" to "available opt-in feature"; composability validation runs in Q1 (next milestone)
  - Spec PR #393: §IterB ReAct production-ready (was POC-stage)
- **NÃO FAZEMOS:**
  - Ship IterB default-on (MA -3.53pp trade-off; users must opt-in)
  - Conflate +4.82pp (vs H v2 weak baseline) with +2.01pp (clean ReAct lift) in GTM messaging
  - Claim "F_MH ceiling DESTROYED" (it's broken by +0.78pp on best backbone — real but modest)
  - Treat IterB + Wave C composability as additive without empirical 5-batch validation
  - Abandon Wave A/B/C single-stage knobs (they remain composable foundations for stacking with IterB)
- **Cross-links:** PR #419 (5-batch IterB Gemini-3), PR #414 (IterB harness), PR #406 + D73 (sibling IterC Self-Ask F_HL), PR #395 + D69 (Wave A/B/C ceiling), PR #377 (Phase H v2 baseline), PR #397 + D70 (Gemini-3-flash backbone), D72 (F_MH paradox resolution context), arxiv:2210.03629 (ReAct paper Yao et al. 2022), memory `[[q3-iterB-fmh-ceiling-broken-2pp]]`, `[[honest-cross-baseline-framing]]`, `[[preflight-must-validate-both-backbones]]`, `[[tmux-survived-zero-socket-drops]]`, `[[reused-fresh-clone-symlink-pattern]]`.
- *Origem:* sessão 2026-05-30 20:02-22:29 UTC — Q3 IterB POC 5-batch results vs both baselines; PR #419 merged a0ddaae via squash + admin override (npm audit pre-existing astro/starlight transitive vulns unrelated).

#### D75 — Wave 2 Phase 1.5 retrieval-stage composability CLOSED on Gemini-3-flash (D74 projection partially refuted)

- **Context:** Wave 2 Phase 1 R0 sanity (PR #423) + Phase 1.5 re-baseline AC (PR #424) + MQ (PR #425) on Gemini-3-flash 5-batch CLEAN (n=3,121, batches 004/005/010/011/016 — same as PR #419). All three single-stage retrieval-knob standalones FAIL gate +1.5pp F_MH:
  - KG path: F_MH **-0.01pp** (R0 PR #423; 95% CI [3.00, 9.04])
  - AC threshold=5: F_MH **+0.81pp** (PR #424; CI [4.62, 9.03])
  - MQ standalone: F_MH **+1.21pp borderline 0.29pp short** (PR #425; CI [4.99, 9.48])
  - **3-knob sum +2.01pp = 24% of D74 pessimistic projection +8.43pp**
- **Cross-backbone transfer pattern (NEW empirical insight):** ~24-40% transfer rate from gpt-4.1-mini to Gemini-3-flash for retrieval-stage knobs (KG 0% / AC 40% / MQ 34%). Wave A knob lifts measured on gpt-4.1-mini are NOT backbone-invariant.
- **MQ MA backbone flip sub-finding:** MQ on Gemini-3-flash PRESERVES MA composite +0.12pp + MA_U +3.10pp (strongest MA gain Wave 2). On gpt-4.1-mini MQ regressed MA -1.38pp. Multi-axis backbone-conditional behavior — paper-worthy.
- **Architectural lock (load-bearing for paper §5 v5):** PR #419 IterB adapter deliberately short-circuits Wave A knobs via explicit guards at `eval/evermembench/adapter_nox_mem.py` lines 2736 (MQ) / 2906 (KG) / 3063 (rerank) `if not iterb_used_path:`. Composability NOT possible via env vars AS-IS. Wave 2 Phase 2 Capstone (PR #426 draft) patches 2/3 guards (KG + rerank; MQ kept — subsumed by ReAct sub-queries).
- **Decisão:**
  - **Wave 2 retrieval-stage composability path CLOSED.** Single-stage knob stacking on Gemini-3-flash bounded at ~+1.2pp ceiling per knob, aggregate ~+2pp.
  - **IterB ReAct (+2.01pp clean, D74) remains the only validated F_MH lever on Gemini-3-flash.**
  - **Phase 2 Capstone (PR #426 in flight tmux `wave2-capstone-7a1cadf2` PID 2194486 ETA 24-36h)** tests orchestration-stage composability via 2-guard removal patch. Will decide D76 on completion.
  - **Paper §5 v5 reframe required:** composability matrix moves from "projected" to "empirically measured per backbone". Honest negative-result section.
- **Rationale:**
  - 3 independent retrieval-stage knobs all show ~24-40% transfer — NOT noise, structural backbone-conditional behavior.
  - Hypothesis: Gemini-3-flash native context utilization (window + attention + filtering) saturates the knob compensation that Wave A was designed for on gpt-4.1-mini. Compensation mechanisms for weaker backbones diminish on stronger backbones.
  - Same lesson generalizes to future SOTA backbones (Claude Opus 4.7, GPT-5, Gemini 4): retrieval-stage knobs require per-backbone re-baseline before composability claims.
  - Architectural lock (explicit `iterb_used_path` guards) means D74 composability projection assumed both backbone-portability AND architectural composability — neither held by default.
- **Aplicação operacional:**
  - GTM messaging: D74 "composability projection ~33-41% gap closure" REMOVED — replaced with honest "empirically bounded by knob transfer rate × architectural composability". Specific projections reframed as per-backbone measurements.
  - README §F_MH ceiling break: Wave 2 caveat block added (research integrity over inflated claims).
  - Paper §5 v5 (rebuild pending Mon AM): honest negative-result composability section + dual-baseline transfer rate table + architectural lock discovery as scientific contribution.
  - Future spec authoring: when designing new orchestration-stage mechanisms, document upfront whether they short-circuit or compose with existing knobs.
  - D74 composability bullet annotated with R0 caveat (see line 1287 D74 section above).
- **NÃO FAZEMOS:**
  - Claim composability matrix lifts on Gemini-3-flash without 5-batch re-baseline per knob on that backbone.
  - Re-attempt R0/AC/MQ standalone composability on Gemini-3-flash without different mechanism class (orchestration-stage, synthesis-stage, profile-chunk).
  - Switch backbone trade to gpt-4.1-mini just to recover composability lifts — D70 ship opt-in Gemini-3-flash GTM position is load-bearing and not negotiable for this purpose.
  - Inflate Wave 2 NO-REPLICATE as "scientific contribution" while suppressing the architectural lock — both must be reported.
  - Treat capstone (PR #426) outcome as predetermined. ANY of 4 outcomes (DEFAULT / OPT-IN / CLOSED / INTERFERENCE) is valid honest finding.
- **Cross-links:** PR #423 (R0 KG), PR #424 (AC re-baseline), PR #425 (MQ re-baseline), PR #426 (capstone draft in flight), PR #379 (KG path gpt-4.1-mini original +2.81pp), PR #381 (AC gpt-4.1-mini original +2.01pp), PR #385 (MQ gpt-4.1-mini original +3.61pp), PR #397 + D70 (Gemini-3-flash backbone), PR #419 + D74 (IterB only validated Gemini F_MH lever — composability projection partially refuted), memory `[[kg-path-backbone-dependent-no-replicate-gemini-3-flash]]`, `[[wave-2-phase-1-5-ac-mq-no-replicate-gemini-3-flash]]`, `[[iterB-architectural-lock-short-circuits-wave-a-knobs]]`, `[[wave-2-composability-matrix-plan]]`, `[[single-knob-lifts-are-backbone-conditional]]`, `[[honest-cross-baseline-framing]]`.
- *Origem:* sessão 2026-05-31 13:25-18:30 BRT — agents `a813d2410595bb291` (R0) + `ac84ec72cc649d2c8` (AC) + `a9bddaeef071a268e` (MQ) + harvester `a822874b3f87602fc` (PRs #424+#425) + capstone setup `ad607d7734881c5f5` (PR #426 draft). Wave 2 Phase 1 + Phase 1.5 closed. Phase 2 Capstone in flight (D76 pending).

#### D76 — Wave 2 Phase 2 Capstone ABORTED (Hostinger infrastructure throttling, INDETERMINATE outcome)

- **Context:** Wave 2 Phase 2 Capstone (IterB ReAct + KG + rerank composability test, PR #426 draft) dispatched Sun 2026-05-31 17:40 BRT on Hostinger VPS $NOX_VPS_HOST. Two reboots + multiple resume attempts + yaml patches (search timeout 120s→600s, concurrency 3→1) + bash cost-tracking fixes (commit dcc1e34) + .env ONNX thread caps (ORT/OMP/MKL/OpenBLAS=2) + taskset CPU pinning + openclaw-gateway+warmup disable applied. Despite all mitigations:
  - Hostinger CPU steal oscillated 8.5% → 97% → 21% → 51-71% (sustained host-level throttling, anti-abuse scanner triggered)
  - Batch 005 ran ~23h after final yaml patch with **0 questions completed** of 50
  - Queries (e.g. F_SH_Top005_040/041/042) reached retry 19/20 with 300s delay each
  - Mathematical impossibility: 20 retries × (600s timeout + 300s delay) = 5h max per query × 50 questions × 4 batches = 1000h ceiling under sustained throttle
  - **48h elapsed total** (Sun 17:40 → Tue ~17:55 BRT) with only batch 004 analysis.txt preserved (completed pre-second-reboot)
  - **~$20-25 spent** on retry burn without producing aggregable 5-batch data
- **Decisão:**
  - **CAPSTONE ABORTED, OUTCOME INDETERMINATE.** Bench technically incomplete (1/5 batches, n=49 of n=3,121). NOT statistically valid for 5-batch gate. NOT publishable as orchestration composability finding.
  - **Wave 2 CLOSED via Phase 1.5 findings + architectural lock discovery.** Single-stage retrieval-knob composability proven non-portable to Gemini-3-flash backbone (D75). IterB ReAct (D74) remains the sole validated F_MH lever. Composability projection from D74 reframed as "theoretical and architecturally blocked by design."
  - **Capstone batch 004 (n=49) preserved on disk** for future re-run if/when stable infrastructure available. Workdir: `/root/.openclaw/evermembench-runs/capstone-iterB-triple-004-1780260019/analysis.txt`.
  - **PR #426 abandoned as draft** with abandon comment + cross-link to D76. NOT merged. Branch preserved as `wave-2/capstone-iterB-triple-7a1cadf2` for future revisit.
  - **Paper §5 v5 rebuild prioritized** (Task #102) — incorporate D75 + D76 + architectural lock + 3-knob NO-REPLICATE pattern as honest scientific contribution.
- **Rationale:**
  - Hostinger steal 51-97% sustained makes ONNX rerank (CPU-bound bge-reranker-v2-m3) impossible to complete batches under cost budget. Not a code problem, an infrastructure problem.
  - Three independent mitigation rounds tried — pinning, capping, restarting, yaml patching, rebooting. None bridged the gap.
  - Continuing to retry would burn budget without producing decision-grade data. Pragmatic shutdown protects research credibility.
  - Wave 2 Phase 1.5 + architectural lock + IterB D74 deliver substantial publishable findings (~5 new insights). Capstone would have added 1 more (13th SOTA-tier dim or honest negative result) — non-load-bearing for paper §5 v5.
  - Honest negative-finding framing of capstone abort STRENGTHENS paper as research integrity proof: "we tried, infrastructure constraints, here is what we learned."
- **Aplicação operacional:**
  - PR #426 comment with link to D76 + abandon explanation + batch 004 partial data note
  - Task #102 paper §5 v5 rebuild incorporates D75 + D76 + architectural lock discovery + 3-knob backbone-conditional pattern as section
  - GTM messaging: 12 SOTA dims canonical (no 13th). Composability matrix presented as honest empirical study (per backbone × per knob measured matrix replacing original projection table).
  - ROADMAP v5.1: capstone moved to "deferred to future stable infrastructure" parking lot. Q1 priority shifts to HyDE bench (different mechanism family, PR #415 deferred) + Claude Sonnet 4.6/Opus 4.7 backbone bench (needs key rotation).
  - Memory crystallized: `[[capstone-aborted-hostinger-throttling-indeterminate]]` (this finding) + `[[ort-num-threads-cap-during-capstone]]` (mitigation playbook) for future infra contingency reference.
- **NÃO FAZEMOS:**
  - Re-run capstone on Hostinger without verified host SLA upgrade (dedicated CPU plan or migration to different provider with steal SLO)
  - Claim 13th SOTA-tier dimension from capstone (batch 004 alone is not 5-batch valid)
  - Present composability matrix in paper as "completed" — must be honest about retrieval-stage scope only
  - Conflate "infrastructure abort" with "scientific failure" — these are categorically different (D75 documents real scientific finding; D76 documents infrastructure constraint)
  - Burn more budget retrying capstone in current Hostinger environment
- **Cross-links:** PR #426 (capstone draft, abandoned), PR #423 (R0 KG NO-GO), PR #424 (AC NO-GO), PR #425 (MQ NO-GO), PR #419 + D74 (IterB only validated lever), PR #397 + D70 (Gemini-3-flash backbone), D75 (Phase 1.5 closure prerequisite), memory `[[capstone-aborted-hostinger-throttling-indeterminate]]`, `[[ort-num-threads-cap-during-capstone]]`, `[[iterB-architectural-lock-short-circuits-wave-a-knobs]]`, `[[wave-2-phase-1-5-ac-mq-no-replicate-gemini-3-flash]]`, `[[wave-2-composability-matrix-plan]]`.
- *Origem:* sessão 2026-05-31 17:40 BRT → 2026-06-02 ~17:55 BRT (~48h elapsed). Agents: `ad607d7734881c5f5` (original capstone), `ac838a0621554c73b` (resume 1), `a495bbebb6426e016` (resume 2 + yaml patch), manual cleanup direct. Two Hostinger VPS reboots. Three resume attempts. Final abort decision Tue 2026-06-02 ~17:55 BRT after batch 005 confirmed 0/50 questions completed in 23h.

---

#### D77 — Reempacotar o índice vec0: recomendado, com envelope de segurança; execução pendente do Toto

- *Data:* 2026-08-28 (medição), decisão de executar **em aberto**
- **Contexto.** A shadow table do vec0 aloca em chunks fixos de 1024 vetores
  (12.582.912 B = 1024 × 3072 × 4). Medido: **103** chunks alocados para **69.261**
  vetores válidos, quando **68** bastariam ⇒ 34% dos slots vazios, 420 MB de
  alocação morta na shadow (1,64 GB somando o vivo e 3 backups diários).
- **Decisão de método antes de decidir o mérito.** Duas sessões (esta e
  `openclaw-vps-de`) chegaram independentemente a "é cosmético, 1,7% de disco" e
  **nenhuma das duas quis afirmar ganho de performance a partir de aritmética de
  tamanho**. Slot vazio tem bit zerado no `validity` e não custa cálculo de
  distância; a pergunta aberta era se os **bytes** ainda são lidos. Fomos medir.
- **Resultado (medido em cópia, produção intocada):**

| braço | mediana | n |
|---|---|---|
| fragmentado (103 chunks, 1.236 MB) | 668,2 ms | 60 |
| reempacotado (68 chunks, 816 MB) | **446,8 ms** | 60 |

  **−33,1% de latência por busca semântica (−221 ms).** A hipótese de I/O previa
  ~34%. O reempacotamento fechou ao chunk (103 → 68 exatos) em 19,5 s.
  Artefato: `paper2-interventional/measurement/out/bench-vec0-2026-08-28.json`.
- **Verificação de que o ganho não custa correção.** 10 de 12 sondas devolveram
  resposta idêntica; as 2 divergentes são **inteiramente** dentro de blocos de
  empate exato (distância `0,000000`), e a correspondência é perfeita — divergem só
  as sondas cujo bloco de empate excede o `LIMIT 10` (130 e 15; as outras dez têm 1
  a 6). Onde há 130 chunks a distância zero, qualquer 10 é resposta correta.
- **✅ EXECUTADO 2026-08-28 22:30–22:35 UTC** (Toto: *"faz o rebuild"*). Resultado:
  103 → **66** chunks, arquivo **1.637,8 → 1.189,8 MB** (−448 MB), 69.261 → 67.187
  vetores, e **latência 409,3 ms em produção = −38,7%** — maior que os 33,1%
  previstos, porque o descarte dos 2.074 sem-map removeu vetores que eram varridos
  pelo `MATCH` e descartados só no `JOIN`. Verificado por estado observável;
  `ops_audit` registra `success | affected=67187`. Duas lições da execução: **(a)**
  `ALTER TABLE RENAME` em tabela vec0 retorna sucesso e **destrói** o índice
  (shadow tables ficam com o nome antigo) — descoberto em cópia; **(b)** `VACUUM`
  **é** necessário DEPOIS do repack, porque o `DROP` deixou 317.209 páginas livres e
  o arquivo havia crescido para 2.432 MB. Isso não contradiz o item 2 abaixo:
  `VACUUM` não recupera o vazio *dentro* do blob, só as páginas livres.
- **✅ 2ª EXECUÇÃO 2026-09-30 01:21–01:23 UTC** (Toto: *"faz o reempacotamento"*),
  depois das duas limpezas de duplicatas exatas de 29/09 (ops_audit 317 e 318) terem
  deixado **68** chunks para **51.810** vetores (25% de slots vazios). Resultado:
  68 → **51** chunks, 816 → 612 MB, 0 sem-map descartados, arquivo 1.314 → **1.068 MB**
  após `VACUUM`; `ops_audit` 320 `success | affected=51810`; snapshot pré-op em
  `/var/backups/nox-mem/pre-op/rebuild-vec0-index-main-20260930012102-*.db`. Checks:
  `quick_check ok`, map == rowids == 51.810, 0 map sem vetor, compiled == frontmatter
  == 239; canário OK logo depois. **Latência KNN (k=10, 30 queries fixas, 3 de
  aquecimento descartadas):** medianas **469 / 434 ms** antes (2 rodadas) contra
  **334 / 403 / 344 / 358 / 391 ms** depois (5 rodadas) ⇒ **~−20%** (mínimos 386–420
  → 303–333 ms). Medida menos limpa que a de 28/08: antes/depois em vez de A/B
  intercalado no mesmo arquivo, com a API e o watcher religando e load ~2,5.
  Executado com API e watcher **parados** e a trava de manutenção, na janela xx:21–29
  sem health-probe/canário: a `/api/search` lê o banco principal, e o DROP/CREATE da
  tabela vec0 ocorre fora de uma transação única.
- **Recomendação: FAZER**, porque os três argumentos agora são medidos e não
  supostos — latência (−33,1%), espaço (420 MB / 1,64 GB) e limpeza dos **2.074**
  vetores fora do map, classe que **nenhum** guarda atual alcança (regra 9).
- **NÃO FAZEMOS sem este envelope:**
  1. snapshot atômico via `withOpAudit()` **antes** — o vec0 é a **única** cópia
     dos embeddings neste sistema (regra 10), então erro custa 69.261 embeddings
     pagos ao Gemini;
  2. `VACUUM` **não serve** e não deve ser tentado: não existe um único chunk
     totalmente vazio (o vec0 já devolve esses), o vazio está *dentro* de 69 chunks
     parciais e é invisível para o SQLite;
  3. conferência pós-op por `/api/health.vectorCoverage` (`embedded == total`,
     `orphans == 0`) **e** pelo baseline de ocupação por chunk, não por log de
     startup — a lição do drop-in de systemd que desligou a flag em silêncio;
  4. janela sem `vectorize`/`prune-orphan` concorrente (`flock` da manutenção).
- **Por que não é urgente:** o índice está **correto** (canary OK, 67.187/67.187
  embedded, 0 orphans pela definição do health) e o desperdício **não recorre** —
  `prune-orphan` apaga 0/dia em 4 rodadas e `vectorize` embeda 0 em 6, sem cron de
  `reindex`. Logo o ganho **persiste** depois de feito, e esperar não o degrada.
- **Cross-links:** `paper2-interventional/VEC0-REEMPACOTAMENTO-2026-08-28.md`,
  regras 9/10/11 do `CLAUDE.md`, `docs/INCIDENTS.md#2026-08-27` (os 2.074).

---

### 2026-09-09 — Enquadramento do Paper 2: método na manchete, contraste como piloto declarado (D76)

**Decisão do Toto** (09/09, 16:01 BRT), sobre a única frente que dependia dele.
Detalhe completo em `paper2-interventional/ENQUADRAMENTO-2026-09-09.md`.

- **Manchete:** o **método** — taxonomia dos defeitos de instrumento, teste de
  suficiência de guarda, protocolo de mutação.
- **Contraste pré-registrado:** apêndice, como **piloto subdimensionado declarado**,
  com ponto estimado, intervalo e `n` por braço na mesma linha, e a frase explícita de
  que **não é evidência de ausência de efeito**.
- **Números recontados** de `ASSIGNMENT-SERVING.json` (sha `8957cc5fe8696204…`):
  registrado 117/39/39/39 em 234 epochs; entregue **9 controle × 11 tratamento** em 20
  (w=0:9 · 2,0:6 · 4,0:4 · **7,5:1**). Nos 18 inteiros: 8 × 10 (0:8 · 2,0:6 · 4,0:3 ·
  **7,5:1**). Parciais: 09-01 tratamento w=4,0 (22,38 h) e 09-20 controle (13,86 h).
- **Por quê:** com `n=1` no topo da dose-resposta, reportar o contraste como resultado
  seria reportar um nulo que é **artefato de poder** — a família de defeito que este
  próprio trabalho documenta.
- **NÃO FAZEMOS:** redesignar e reiniciar (~8 meses). O desenho não falhou por acaso
  estatístico, falhou por instrumento; reiniciar antes de consertar o instrumento compra
  a mesma falha mais caro.
- ⚠️ **A conferir:** o único epoch w=7,5 é **2026-09-06**, mesma data do defeito de
  seleção do replay. Associação a verificar antes de o paper apoiar peso nele.
- ✅ **2026-09-10 — conferido.** 09-06 servido **inteiro** (672); não houve perda de
  epoch. Pertencimento movido pela dose: `w=2` 2,83–5,21% (n=4), `w=4` 3,49% (n=1),
  `w=7,5` **5,65%** (n=1) ⇒ **não há dose-resposta a ler** com esses n. Não é saturação
  nem efeito.
- 🔴 **Duas instrumentações divergem por desenho, e é isso o achado:** o guarda
  `p2-saturacao-da-dose` dá `mexem_servido=0` para o epoch 09-08 sob
  `semantica=contrafactual-sob-a-designacao-ATUAL`; o log do serving do mesmo epoch
  registra **20**. Quem inferir saturação do contrafactual lê um zero que o serving não
  produziu — replay do braço n=1 perde 100% do sinal registrado.
- ⚠️ **Correção do número:** alocado 9×11, **servido 8×11**. O epoch **2026-09-02
  (controle) nunca foi servido** — 252 registros por `ts`, **zero** por chave `epoch`.
  Parciais servidos são **três**: 09-01, 09-03 (441/672) e 09-20.
- 🔴 **2026-09-10 — a delimitação da janela também estava errada, e por outro mecanismo.**
  O artefato de janela elegível classificava por **relógio** (active × designados frescos)
  e reportava como **exposição servida**: `2026-09-02` saía `inteiro` com `exposto_h=24.0`
  tendo servido **zero** briefs, e a faixa de inteiros literalmente **começava** nele
  (`inteiros_de: "2026-09-02"`). Corrigido pela sessão par (PR #497), verificado aqui:
  **15 inteiras + 3 parciais + 1 vazia**. Três mecanismos: o defeito morava no **nome do
  campo** (`exposto_h` lê-se como entrega); a classe errada vinha da **ausência** do dado
  (`inteiro` era o default — regra 9 com sinal invertido); e não faltava medição, faltava
  **cruzamento** (o fato do 09-02 estava medido ao lado desde 08/09). Registro em
  `DEVIATIONS-FOR-PAPER.md` §10.26 (PR #498).
- ⚠️ **Resíduo no conserto, medido aqui:** o campo `servidos` do censo novo **não filtra por
  `modo`** — para 09-01 conta 672 e declara entrega `cheio`, quando 630 foram em `active`
  (w=4,0) e 42 em `shadow` (w=2,0). O veredito do epoch segue `parcial` pela perna do
  relógio, logo a perna de **entrega** erra no único epoch de modo misto da janela.

---

### D-2026-09-14 — Não reiniciar o `nox-mem-api` até o ensaio fechar; realinhamento vem do `desliga-dose`

**Contexto.** O serving lê, desde `2026-09-03 17:23`, um inode já podado (fd 26 →
`e20260903T060001Z.db (deleted)`, §10.10). O one-shot que realinharia isso em
`2026-09-10 09:00Z` foi **apagado do crontab** em `2026-09-09 17:44:52Z`, ~15 h antes de
disparar, e nunca rodou (ver `docs/INCIDENTS.md`, seguimento de 14/09). Na descoberta, o
corpus servido estava congelado havia 11 dias.

**Decisão.** Não reiniciar. O realinhamento passa a ser o `systemctl restart` que o
`desliga-dose-p2.sh` (cron `43 9 21 9 *`) já faz em `2026-09-21 09:43Z`, depois do epoch
de 09-20 fechar. O script aborta antes de reiniciar se a cópia preservada do corpus
servido não existir — a pré-condição que protege o artefato já está escrita.

**Por quê.** Reiniciar no meio partiria os 18 epochs em **dois regimes de corpus**. Com o
fd pinado, o ensaio inteiro é servido do mesmo inode: a defasagem é conhecida, datada e
declarável, e é **um confound a menos**. Os 19 designados estão no pool servido
(`coorte` GREEN: `nunca_servidos=0`, `fresh_slots=2`), logo a dose tem como morder.

**O que NÃO fazemos, e por quê:** nada de `systemctl restart` manual, nada de repontar
`current.db` e nada de rodar `session-distill` esperando efeito no serving — o processo
não relê o symlink. Se o serviço cair sozinho, o realinhamento acontece num momento
arbitrário; o `gatilho-corpus-alinhado.sh` detecta, e o corpus servido já está salvo em
`/var/lib/nox-mem/p2/corpus-SERVING-REAL-e20260903-recuperado.db`.

**Custo aceito e mitigado.** Uma semana de RED fixo é o regime em que um RED **novo** não
é lido. Mitigação no PR #539: os dois gatilhos que leem `current.db`
(`composicao-do-canal`, `saturacao-da-dose`) rebaixam RED→YELLOW quando o serving lê
outro inode, preservando a contagem na linha e declarando `alinhamento_do_serving=` /
`rebaixado=`. Fail-closed: `indeterminada` mantém RED. `corpus-alinhado` segue RED, que é
o guarda cujo veredito é literalmente verdadeiro.

---

### D-2026-09-21 — Desfecho do ensaio P2 executado; guardas aposentados a partir do report VIVO, não do staged

**Contexto.** O `desliga-dose-p2.sh` (cron `43 9 21 9 *`) correu em `2026-09-21 09:43:05Z`
e desligou a dose: drop-in arquivado, unit reiniciado, `NOX_P2_OUTCOME=shadow` conferido no
**env do processo**. O `fd` do serving realinhou para o epoch do dia — o que **fecha** o
incident de 03/09. A aposentadoria dos seis guardas, porém, **abortou**:
`APOSENTADORIA-ABORTADA report-divergiu`, porque o `morning-report.sh` fora editado por nós
em 10/09 para ganhar a perna do recibo do evento terminal (§10.28).

**Decisão.** Aposentar os guardas **hoje**, refazendo a edição **a partir do report vivo**
em vez de instalar o `morning-report.p2-aposentado.sh` pré-gerado em 09/09.

**Por quê.** O staged é anterior à perna de 10/09; instalá-lo comentaria os seis gatilhos
**e apagaria o único canal que reporta o desfecho do ensaio**. A pré-condição de sha que
abortou o one-shot não era burocracia — o valor estava no alvo, não no aplicador. Segundo
motivo: a linha informativa do staged trazia `18 epochs inteiros + 2 parciais`, números
**projetados** em 09/09; o realizado, recontado sobre `p2-serving.ndjson` por janela
`[09:00Z,09:00Z)`, é **17 inteiros + 2 parciais, com `09-02` vazio**. Publicar projeção
como medição num artefato que só passa a ser lido depois do fim é o defeito de §10.26.

**Fazer agora, e não depois.** A perna de 10/09 conta **RED** quando o recibo não começa
por `GREEN`; o nosso dizia `YELLOW … APOSENTADORIA-ABORTADA`. Sem a aposentadoria, o report
de 22/09 abriria com `🚨 1 RED` — vermelho honesto e auto-referente, que só se apaga
fazendo o trabalho.

**O que NÃO fizemos.** Não apagámos as seis chamadas: ficam **comentadas** com marca
`#APOSENTADO-2026-09-21`, preservando a calibragem dos tetos que o bloco de regra acima
referencia, e entra **uma** linha `⚪` que não conta como RED nem YELLOW — a ausência
aparece em vez de virar silêncio (§10.10). Não apagámos o recibo YELLOW: o `.txt` é o canal
do report e foi reescrito, mas o anterior ficou no `desliga-dose.ndjson`, append-only.

**Reversão.** Backups datados em `/root/.openclaw/paper2/aposentadoria/`
(`morning-report.sh.bak-20260921T133214Z`, `crontab.bak-20260921T133214Z`). Estado final
verificado por dry-run: `✅ all green`, exit 0, contra exit 2 antes.

**Pendência criada, não resolvida:** o `morning-report.p2-aposentado.sh` continua em disco e
agora está **duplamente obsoleto**. Ou se apaga, ou se marca como não-instalável — aplicador
staged que sobrevive ao seu alvo é armadilha para a próxima sessão.

---

### D-2026-09-21b — Errata ao `D-2026-09-21`; painel de adjudicação corrido; DeepSeek é SUBSTITUTO, não 4.º voto

> Este log é **append-only**: a entrada `D-2026-09-21` fica como está. O que vale é isto.

**Errata de facto.** O `D-2026-09-21` diz *"17 inteiros + 2 parciais, com `09-02` vazio"*.
**É 16 inteiros + 3 parciais + 1 vazio.** `09-20` é **parcial por relógio** (13,86 h/24) na
`SPEC-ANALISE-2026-09-10.md` l.32/92, porque os designados expiram às 22:51:23Z **dentro** do
epoch. Eu classifiquei por volume de entrega (672/672 registos) em vez de por exposição, que
é a régua pré-registada — e `09-20` ser `w=0` não anula o offset, porque a spec conta
exposição e não dose. A tabela da spec omitia `09-10` (escrita com o epoch ainda aberto);
com ele as inteiras são 16. Detalhe em `DEVIATIONS-FOR-PAPER.md` §10.31.

**Painel corrido.** 1.195 episódios — estrato A em censo (395 `is_error`) + 800 do estrato B
pela regra de hash de `PILOT-PROJECTION.md` l.105-134, `SEED_B` derivada da seed de
calibração publicada. Painel de 3 famílias do PREREG §682 (`glm-5.2`, `grok-4.5`,
`gemini-2.5-pro`), prompt `5b22f02c…`, **cobertura 100%** após retry do `xai`. Vereditos
fora do repo: `~/.paper2-verdicts/ensaio-20260921-PRIMARIO-3fam.jsonl`
(sha `ccff1a1458b1d739…`) e `…-SENSIB-deepseek.jsonl` (sha `c7ae6714b07fe8c4…`).

**Decisão sobre a 4.ª família, corrigida.** O Toto autorizou sentar o DeepSeek. A forma
como eu a implementei — 4.º voto em todos os episódios — gera 28 empates 2-2 onde três
votos nunca empatam, e a escolha de reverter para três **depois** de contar esses empates é
post-hoc pela própria `SPEC-ANALISE` §9. **Fica:** DeepSeek como **substituto** apenas onde
faltam 3 vereditos substantivos (a função que o PREREG §695 lhe dá), nunca como voto
adicional. O conjunto de 4 é publicado como **sensibilidade declarada**, com a leitura de
2-2 nomeada (`pilot_replay.py` l.145: empate ⇒ `not_failure`, viés para o nulo).

**Por que a decisão original não se sustenta como estava.** Justifiquei-a com «zero
inversões», que é **tautologia** — acrescentar um voto a painel ímpar sob maioria estrita
nunca inverte, só mantém ou empata. A métrica real é **97,0% de concordância** (1111/1145)
com a maioria das três.

**Braço por designação.** O censo do `D-2026-09-21` derivava o braço da moda do `w` em
`active` — conditioning pós-randomização. A fonte é `ASSIGNMENT-SERVING.json` (seed do
beacon, round 31774052). Confrontados: **0 divergências em 19 epochs**; composição 8
controlo / 11 tratamento inalterada. Muda a premissa, não o número.

**Origem destas correções:** revisão adversarial de duas famílias em 2026-09-21 — Kimi
(recibo `exit 0`, `.remember/adversary-receipt-kimi-2026-09-21T151031-81638.txt`) e uma
segunda leitura. Seis achados, todos a afirmações minhas.
---

### D-2026-09-21c — TypeSafe Jev (System One) avaliado e recusado para o caminho de retrieval

**Contexto.** O Toto trouxe `typesafe.ai` — modelo **Jev**, primeiro "System One model":
recebe um `state` e **perguntas tipadas** (`Choice`, `Score`, `Noul`) e devolve
probabilidade calibrada, sem gerar texto. Preço **$0,042/Mtok** de input, output grátis;
64k de contexto (32k pro `state` + maior pergunta); `jev-1.13.0`; acesso público aberto
**no mesmo dia**. Rerank é um *uso*, não o produto. A pergunta era se ajuda o nox-mem.

**Decisão: não entra.** Nem como reranker, nem como terceira perna do RRF, nem agora.
Registrado como item **31** do inventário NÃO FAZEMOS, com trigger de três pernas.

**A evidência, de dois benchmarks independentes com resposta crua publicada.**

`anessbelbati/jev-rerank-bench` — 8 datasets EN, 1.617 questões pontuadas, ~$61 de API,
medições a partir de 2026-09-16, `jev-latest` reportando 1.13.0:

| setup | nDCG@10 | top-1 | latência | $/1k q | AUROC "nada aqui" |
|---|---:|---:|---:|---:|---:|
| Jev rubric 4 níveis, 30 numa chamada | 0,692 | 74% | 422 ms | 0,45 | 0,75 |
| Cohere Rerank 4 Pro | 0,691 | 73% | 844 ms | 2,51 | **0,78** |
| ZeroEntropy zerank-2 | 0,682 | 72% | 1,8 s | 0,22 | 0,74 |
| Jev yes/no **por par** (o padrão do cookbook oficial) | 0,670 | 70% | **8,2 s** | 0,81 | 0,73 |
| BM25 (piso) | 0,486 | 45% | — | 0 | 0,58 |

`zhuyansen/jev-search-rerank-eval` — Agent Skills Hub (33.047 itens), 164 queries zh/en,
9.831 pares com relevância graduada, $2,60 a corrida inteira:

| comparação | rótulos finais | **sob juiz independente** |
|---|---:|---:|
| `jev-score(bge-m3@30)` − `bge-m3` | +0,012 [−0,013, +0,037] | **−0,028** [−0,052, −0,004] |
| `rrf(bge-m3, jev@30)` − `bge-m3` | +0,090 [+0,077, +0,104] | +0,064 [+0,052, +0,077] |

**Por quê não, em ordem de peso.** (1) O ganho de ranking **não existe** contra o que já
é padrão de mercado, e quatro rerankers de famílias distintas empatados entre 0,682 e
0,692 indicam teto de **pipeline**, não de modelo. (2) Sozinho **perde** de embedding
denso sob juiz que ele não ajudou a rotular, com intervalo que não cruza zero. (3) O
proxy multilíngue aponta contra: −6,4 pontos em francês, e o nosso corpus é PT-BR — foi
exatamente por PT-BR que fomos atrás do `bge-reranker-v2-m3` em maio (D01-v2). (4) Pilar
A: reranker hospedado vê a **query**, não só o chunk — divulgação maior que a dos
embeddings que já saem. (5) Custo de oportunidade contra o TMLR.

**O que era tentador e não bastou.** Jev é ~2× mais rápido e ~5× mais barato que o Cohere
Pro, e contra o **nosso** reranker opt-in (MiniLM-L-6-v2, **+3,7 s p50 warm em CPU**) seria
~9× mais rápido sem RAM nenhuma — o que dissolveria o bloqueio de infra que matou o D01-v2
por OOM (15 GB RSS numa VPS de 15 GB). Velocidade e custo, porém, não eram o gate; o gate
era qualidade e Pilar A, e nenhum dos dois passou.

**Duas frentes ficam no parking lot, não recusadas pelo mérito.** (a) **MA-protection**
(`specs/2026-05-28-ma-protection-rerank.md`, parado desde maio): um cross-encoder pontua
similaridade tópica e **não pode** ser instruído a não rebaixar uma preferência declarada
do usuário — foi isso que produziu o −3 a −4 pp em MA_C/P/U no Phase G. Uma `Noul` pode,
em prosa literal, e o failure mode #1 do Jev ("responde a pergunta que você escreveu, não
a que você quis dizer") vira aliado quando o critério **é** a spec. (b) **`kg-confirm`
semântico e exaustivo**: 17.934 relações × ~200 tok ≈ $0,15, julgamento single-hop que
evita os failure modes de data e indireção. As duas voltam pela perna (a) do trigger.

**Três coisas medidas que valem guardar mesmo sem adotar nada.**

1. **O padrão recomendado pela doc oficial é o pior da lista.** Eles prescrevem um par por
   request "para manter os scores comparáveis"; medido, par-a-par dá 0,670 a **8,2 s** e
   30-numa-chamada dá 0,692 a **422 ms** — mesma qualidade, 20× menos wall-clock. Prescrição
   de vendor não substitui medição.
2. **Probabilidade calibrada não entrega abstenção de graça.** A intuição é forte e é falsa:
   AUROC de "nada relevante" dá Jev 0,72–0,75 contra Cohere **0,78**.
3. 🔑 **Circularidade do juiz tem nome, método e magnitude.** A mesma comparação lê **+0,053**
   sob rótulos do próprio Jev, **+0,012** sob rótulos misturados e **−0,028** sob rótulos de
   outro modelo — a diferença entre "ganhou" e "perdeu", produzida só por quem rotula. O
   método é re-pontuar **todo** sistema sob três conjuntos de rótulos e só contar a alegação
   que sobrevive ao conjunto de que o modelo sob teste **não participou**. Isso vale pra nós
   sempre que um LLM rotular a nossa própria eval, e **independe** de qualquer adoção do Jev.

**Corroboração externa de graça pro Paper 1 §5.** O §5 já enquadra rerank como trade-off de
4 dimensões, não universal-win. Quatro rerankers independentes empatados dentro do ruído é
datapoint externo que sustenta esse enquadramento — **sem corrida nova**. ⛔ E nada disso
encosta em `rc4`, que é lastro congelado do §6.

**O que NÃO foi feito.** Nenhum código, nenhuma dependência, nenhuma chave, nenhuma corrida.
A avaliação foi por leitura das duas fontes + a página oficial de failure modes
(`model-jaggedness/jev-1.13`, revisada 2026-09-17). Se algum dia reabrir: o arm que a
evidência favorece é **`rrf(hybrid, jev@30)`** — fusão, não reordenação — com 30 candidatos
numa chamada e `jev-1.13.0` **pinado**, nunca o alias `jev-latest`, que reintroduziria o
confound de versão que custou o §6.3.2 na corrida do mem0.

---

### D-2026-09-21d — Sete workflows desarmados: SDK morto e três publicações armadas num repo público

**Medido antes de decidir.** Dos **22** workflows ativos, só **11** correram nos últimos 30
dias. Dos que não correm, cinco tinham terminado em **falha** e ficado assim: `CodeQL`
(22/06), `Docker` (30/06), `Visual Regression` (30/06), `SDK — .NET` e `SDK — Rust`
(26/08). Vermelho crónico é o regime em que um vermelho **novo** não é lido — a mesma razão
que motivou a aposentadoria dos guardas do P2 em `D-2026-09-21`.

**O SDK está morto, por três sinais independentes:** `sdk/` não é tocado desde **2026-05-24**
e esse commit é `fix(ci): unrot SDK Build & Publish workflow (6-day chronic failure)`; são 5
commits em 6 meses; e **não é citado em nenhum documento vivo** (`HANDOFF`, `ROADMAP`,
`DECISIONS`, `CLAUDE.md`). É herança da fase do `openapi.yaml`/WAVE-L, sem relação com o
nox-mem de hoje.

🔴 **O que isto fecha, e é o motivo real:** três workflows publicavam em **registries
públicos** — `nuget push`, `cargo publish`, `npm publish` — disparados por `push` em
`sdk/**`, caminho que **existe** (680 KB). As guardas estavam corretas (linha comentada,
`if: … && false  # remove && false to enable`, exigência de tag `v*`) e `gh secret list` vem
**vazio**, logo não havia risco ativo. Mas era proteção que dependia de ninguém «limpar o
código morto» — um `&& false` num comentário. Desarmado o gatilho, a proteção deixa de
depender de disciplina.

**Desarmados (7):** `SDK — .NET`, `SDK — Go`, `SDK — Java`, `SDK — Rust`,
`SDK Build & Publish`, `Docker — Build + Push + Smoke Test`, `Visual Regression — P5 Viewer`.

**Mantidos armados (4 dos que não correm):** `CodeQL` e `Release` aceitam só
`workflow_dispatch`; `Deploy Validator` correu com **sucesso em 01/09**; `Perf Regression
Gate` filtra em `staged/**`, que é vivo. Estão mudos por não serem tocados, não por estarem
podres.

**Forma escolhida:** `gh workflow disable`, não `git rm`. Os ficheiros ficam no repo e a
reversão é `gh workflow enable "<nome>"`. Apagar exigiria commit e `git revert` para desfazer.

**O que NÃO foi tocado:** os 82 artefactos de Actions (**268 KB** no total) ficam — o maior
é `gitleaks-results.sarif` com 190 KB e todos expiram por retenção. Não há espaço a poupar
ali; o problema nunca foi armazenamento.

⚠️ **Pendência que este trabalho não resolve:** o único *required status check* é
`Secret Scan (gitleaks)`, e ele corre com `continue-on-error` — ou seja, **nada gateia** o
merge neste repo. Registado, não corrigido; é decisão separada.

### D-2026-09-21e — Análise ITT fechada, Paper B aberto, e os dois manuscritos revistos por 5 vozes

**O que foi decidido, e o que apenas foi medido.** Esta entrada cobre o dia de análise que
se seguiu ao fecho do ensaio. As decisões de estimando estão em `DEVIATIONS-FOR-PAPER.md`
§10.32 e §10.33 e foram tomadas **antes** de qualquer número da família H1 existir; o resto
aqui é medição e correção.

#### 1. `Opportunity` = a AÇÃO (lock de 2026-07-29); H1b sai da lista de hipóteses

Dois locks do pré-registro definem o estimando de forma incompatível. Mantivemos o de
julho, porque o §420 regista que `r̂`, `p̂0` e o ICC foram **todos** computados sob ele e a
construção travada era a que *"keeps every locked number valid"*. Consequência declarada:
sob esse lock **H1b = 1,0 por construção** — é trivial, não inavaliável, e chamá-la de
inavaliável (como fizemos na 1.ª redação) faz uma trivialidade definicional soar como dado
em falta. O que se perde é a **pergunta** que H1b carregava, que o próprio PREREG chama
*"the substantive one for this paper"*.

#### 2. O denominador travado fica, com a sensibilidade ao lado — e o que isso custa

`span_por_sessao` mede `max(ts) − min(ts)`, isto é **ociosidade**. Um epoch (`09-14`) com
7,13 h vindas de uma sessão de três episódios carrega 56% da exposição do braço de
tratamento. **Não trocámos o denominador**: seria mudar definição travada depois de ver o
resultado. ⚠️ Mas isso corta nos dois sentidos, e a 1.ª redação não o dizia: `r̂`, o ICC e o
`N` do `sizing.py` vêm da **mesma** medida, logo a alegação de subdimensionamento assenta
numa quantidade que esta decisão mina. Direção desconhecida.

#### 3. O resultado

**H1c: 0,0696 contra 0,0896, diferença −0,0199, IC [−0,0560; +0,0086]** — contém zero nas
três pernas (travada, sensibilidade **pré-comprometida**, sensibilidade post-hoc). É o que
a `SPEC-ANALISE §3` previra com MDE saturado. A re-randomização registada concorda
(p = 0,1603).

🔴 **Mas as duas medidas de incerteza contradizem-se**: a spec diz que nem a eliminação
total é detectável, e o IC **exclui** a eliminação total (−0,0896) por 0,0335 — precisaria
de largura ≥ 0,0896 e tem 0,0646. Reportadas as duas, com o defeito de cada uma nomeado, e
**nenhuma adjudicada**. Este estudo não tem medida fiável da própria incerteza.

#### 4. 🔑 `N = 234` era inviável por construção — o achado maior do dia

Os 19 designados vivem em `memory/entities/lessons/%` (sub-pool global, janela de 30 d),
`source_date` NULL, e `created_at` é um **valor único**: `2026-08-21 22:51:23`. Expiram
juntos em `2026-09-20 22:51:23` ⇒ **20 dos 234 epochs, 8,5%**. Depois disso a intervenção
não é fraca, **não existe**: o chunk não entra em `fetchFreshCandidates`, e o boost endereça
por id. Por 214 epochs, tratamento e controlo seriam a mesma intervenção.

⇒ O ensaio **não parou cedo**; correu todo o intervalo em que podia agir e fechou 51 min
antes da expiração. O subdimensionamento é propriedade do **registro**, não da janela.
Mesma forma da colisão do H1b, num objeto maior — e cada número está certo isolado: a
aritmética do `sizing.py` é fiel, a janela de 30 d é default documentado, e **nunca foram
lidos um contra o outro**.

⚠️ Isto foi medido em **09/09** e ficou numa memória com a decisão em aberto. Só chegou ao
manuscrito porque uma voz adversarial perguntou de fora.

#### 5. Duas análises REGISTADAS que não tinham sido corridas — agora corridas

| | estado antes | agora |
|---|---|---|
| re-randomização (PREREG §5, 10.000 redesenhos) | substituída por bootstrap **sem declarar** | corrida; controlo 300/300 padrões distintos reproduz a spec. **Contradiz o bootstrap em H1a** |
| controles de instrumento (SPEC §5) | nenhum reportado | positivo **11/11**, dual negativo **8/8**, sobre a janela completa |

O terceiro controlo (replay sham) fica **declarado não executado**: exige re-executar o
mecanismo. A nossa tentativa de o fazer por contagem sobre o log deu «FALHA» e a falha era
do teste — `ids_tratado` é pós-dose, e a SPEC §5 já rotulava esse candidato de tautológico.
**Não executado e falhado são estados diferentes**; só um é sobre o sistema.

#### 6. Revisão adversarial: 5 vozes, 4 válidas

DeepSeek, Grok e GLM no Paper B; Kimi no Paper A — todas com recibo `exit: 0`. **Codex
devolveu parecer inválido**: quatro citações que não resolvem contra o ficheiro, incluindo
*"não há seção §4.3.1"* (existe, l. 596). Registado com a evidência em
`REVISAO-ADVERSARIAL-2026-09-21.md`, porque «a voz não achou nada» e «a voz não leu» são
coisas diferentes.

No Paper A, o Kimi achou o que cinco revisões e dois censos não tinham achado: o **2,66%
que abria o abstract** divide numerador histórico por denominador vivo (vivo/vivo dá
2,43%), e o §8.3 dizia que o estudo pré-registado *"não rodou"* três semanas depois de ele
fechar.

#### 7. Os guardas, consertados na raiz

- `claims_check.py` fazia `100 * cum['brief'] / corpus` — **recomputava fielmente a conta
  errada**. Recomputar protege contra o texto envelhecer, nunca contra a fórmula estar
  errada de origem.
- `censo-de-universos-no-paragrafo.py`, escrito **para** esta família, não a apanhou:
  compara universos **declarados** de números **adjacentes**, e a mistura dentro de um
  quociente tem um rótulo só.
- `auditoria-da-cadeia.py` não lia `MANUSCRIPT-B.md` ⇒ os artefatos do Paper B apareciam
  como órfãos. «Ninguém cita» e «não olhei para quem cita» tinham a mesma saída.
- `backup-lastro-p2.sh` imprimia hash vazio como hash ⇒ **ausente** lia-se como
  **divergente**. E a sua 1.ª versão re-sincronizava **antes** de verificar, o que tornava
  impossível detectar corrupção pré-existente.

#### 8. Lastro

14 → 17 artefatos, 154 MiB, irreproduzíveis. Perna local **12/0 verificada no destino**.
🔴 **Perna off-machine declarada NÃO VERIFICADA** — `NOX_LASTRO_HOST` ausente do ambiente,
logo o lastro existe hoje em **uma máquina**. Declarar, nunca omitir: «não copiei» e
«copiei e está bem» não podem ter a mesma saída.

**O que fica pendente e bloqueia depósito:** o replay sham, e a cópia off-machine.

---

### D-2026-09-23

**Decisão do Toto, 2026-09-22 22:36 BRT: o Paper A vai a depósito primeiro; o B depois.**

Reafirma a decisão de 28/08, que o A-vs-B de 21/09 tinha reaberto. Tomada **depois** de o
sham resolver, e com o dado que faltava: o terceiro controle pré-comprometido não é
questão de CPU.

**O que a sustenta:**

| | |
|---|---|
| o A não depende do sham | está completo desde 01/09 |
| o B carrega contradição aberta | o `§5` passa o controle positivo em 6/6 epochs (2,83%–5,65%) e o replay devolve `churn=0` nos **132** estados correspondentes, com `w=100.000` inclusive |
| custo evitado | 82h (desenho de 21/09) a 165h (com controle positivo) — dispensadas por 3 min de sonda |

⚠️ **O sham fica declarado NÃO EXECUTADO no Paper B, agora com a razão medida:** REAL=0 e
shams=0 por construção ⇒ `p = 21/21 = 1,0` sem medir nada. É **teste sem poder**, não
resultado nulo, e a distinção tem de estar no texto — escrever «não houve especificidade»
seria afirmar o que o instrumento não pode ver.

⚠️ **Não é a minha recomendação que decide.** Eu recomendei o B em 21/09 e o A em 22/09;
as duas eram recomendações, e o que fica registado aqui é a escolha dele.

Artefatos: `paper2-interventional/out/NOGO-replay-sonda{2,3}-2026-09-23.json`.
Detalhe e errata: `docs/HANDOFF.md`, entradas de 2026-09-22/23.

---

### D-2026-09-30 — Higiene do corpus: o que sai, o que fica, e o critério

**Contexto.** Em 29–30/09 o banco de produção passou de **66.878 para 43.255** chunks em três
operações aprovadas pelo Toto, cada uma com dry-run, snapshot pré-op (`withOpAudit`) e checks
pós-op (total, `compiled == frontmatter`, vetores, FTS).

| op | critério | apagados | ops_audit |
|---|---|---|---|
| duplicatas no mesmo arquivo | mesmo `source_file` + mesmo `chunk_text` | 6.720 | 317 |
| duplicatas entre arquivos | mesmo texto em arquivos diferentes, **só cópias que não voltam** | 8.239 | 318 |
| importação estática de abril | `shared/imports/Claude/skills/` + 2 cópias dos planos do memoria-nox | 8.682 | 322 |

**O critério que decide se uma cópia pode sair:** ela **volta** se o arquivo existe numa pasta
que o watcher ou o reindex releem (`memory/`, `shared/`, `agents/<6>/` exceto `sessions/`),
porque `ingestFile` apaga e reinsere todos os chunks do arquivo. Apagar uma cópia assim só
dura até a próxima ingestão. Saíram apenas cópias de `sessions/`, de arquivos que já não
existem no disco, e de `events/`/`tools/`. Em cada grupo ficou ao menos uma cópia — a
contagem de textos distintos (50.961) foi conferida igual antes e depois da 318.

**Sempre protegidos:** entity sections (`compiled`/`frontmatter`/`timeline`) e linhas
referenciadas por `brief_log`, `p2_verdict`, `kg_relations.evidence_chunk_id` ou pelos
goldens (`eval_queries.expected_chunk_ids`). Na 322, 34 chunks ficaram por isso.

**Fica, por decisão do Toto (não reabrir):**
- `memory/mac-docs/PESSOAL` e `BANCOS` — os arquivos de origem já não existem no disco, mas
  o conteúdo continua na memória dos agentes, de propósito.
- o resto de `shared/imports/` (3.095 chunks do restante de `Claude/`, 1.218 de outros
  projetos) — pode ser contexto útil; é decisão de conteúdo, não de higiene.
- os **579 grupos** de texto repetido em arquivos vivos (691 cópias extras, 1,3% do banco,
  90% em `shared/imports/`) — impacto pequeno, e a busca já junta textos quase idênticos.

**NÃO FAZEMOS:**
- `DELETE` de cópia cujo arquivo está vivo numa pasta observada — ela volta.
- Remover arquivo do disco esperando que o chunk suma — o watcher **ignora** deleção; o banco
  precisa de operação própria.
- Reempacotar o vec0 quando o ganho previsto é pequeno: depois da 322 o índice caiu sozinho
  de 51 para 47 blocos (o vec0 devolve os que esvaziam por inteiro) e reempacotar para 43
  daria ~8%, que não paga parar a API.

**Onde está o detalhe:** `docs/HANDOFF.md` (2026-09-29/30), `D77` (reempacotamento de 30/09),
`docs/INCIDENTS.md#2026-09-29`. Scripts de cada operação ficaram em `/root/` na VPS
(`nox-dedupe-same-file-*`, `nox-dedupe-cross-file-*`, `nox-purge-imports-*`).


### D-2026-10-14 — `compact` pausado; 182 arquivos restaurados; evidência do KG reapontada

**Contexto.** Investigando por que 753 relações do KG perderam o chunk de evidência (início da
expiração em 2026-10-24, primeira deleção no `kg-prune` de 2026-10-26), o cruzamento com os
snapshots da VPS de Pesquisa mostrou que 610 delas vinham de arquivos que **ainda existem em
disco**, mas que no banco tinham virado **um único resumo** `[Compacted N entries …]`. Causa: a
Fase 4 do `nightly-maintenance.sh` roda `nox-mem compact` todo domingo. Ele pega chunks
`daily`/`team`/`other` com mais de 30 dias, grava 1 resumo de LLM por arquivo e **apaga os
originais**, sem olhar `retention_days`. Medido: 10.204 chunks → 210 resumos desde abril,
acelerando (20 arquivos/semana em outubro). Nenhuma linha deste arquivo adotava isso como
política; a regra 6 só exigia snapshot antes de rodar.

**Decidido pelo Toto (2026-10-14):**
1. `compact` pausado pela flag `/root/.openclaw/DISABLE_COMPACT` (openclaw-vps#45; o script do
   repo foi sincronizado com o da VPS, que também tinha mudanças de 07/09 fora do git).
2. Os 182 arquivos compactados que ainda existem em disco foram reingeridos: os resumos saíram e
   os originais voltaram (43.284 → 49.511 chunks). `ops_audit` 354.
3. Evidência do KG reapontada por texto exato no mesmo `source_file`: **681 relações**.
   `ops_audit` 355. Sobraram 85 sem evidência (68 sem texto recuperável, 12 extraídas dos
   próprios resumos, 5 com texto que mudou), que seguem o decaimento normal.
4. NÃO FAZEMOS #32.

**Execução e validação:**
- A reingestão rodou **sem** `GEMINI_API_KEY` no processo, para o ingest não embedar inline
  com `RETRIEVAL_QUERY` (defeito do `ingest.ts:182`, item 2 do ROADMAP v6). O `vectorize` em
  lote embedou os 6.817 chunks como `RETRIEVAL_DOCUMENT`: 0 erros.
- Pós-op: 49.511/49.511 embedados, 0 órfãos, `compiled == frontmatter == 239` (pré-op 239),
  KG 15.620/17.753 intacto.
- ⚠️ O `ops_audit` 354 terminou `failed`, apesar do trabalho feito: `ingestFile` fecha o handle
  compartilhado do `getDb()`, e o `UPDATE` final do `withOpAudit` encontrou a conexão fechada.
  A linha foi fechada à mão com a explicação. **Qualquer op que chame `ingestFile` dentro de
  `withOpAudit` cai nisso**; o remap rodou num segundo processo (`ops_audit` 355, `success`).
- Snapshots pré-op: `/var/backups/nox-mem/pre-op/restore-compacted-1014-*` e
  `kg-evidence-remap-1014-*` (retenção 7 d). O snapshot pré-compact de 2026-10-11 foi
  preservado na VPS de Pesquisa em `/var/backups/nox-mem/compact-preop-preservado/` (sha256
  igual nas duas pontas).
- Scripts: `/root/nox-restore-compacted-2026-10-14.mjs`, `/root/nox-kg-remap-2026-10-14.mjs`;
  medições em `/root/medicoes/2026-10-13-tasktype/`.

**Complemento (mesma madrugada, aprovado pelo Toto: «recuperar»):** 27 dos 28 arquivos sem disco
(`memory/mac-docs/PESSOAL/VERRE`) voltaram do `nox-mem-pre-vacuum-20260428-1204.db` da VPS de Pesquisa:
3.443 chunks reinseridos com id novo e metadados originais, texto passado pelo filtro de privacidade atual
(5 redações; os originais são de antes do A1), resumos removidos. `ops_audit` 357. O 28º (waiver da Nuvini,
compactado em 27/04) não tem backup anterior e ficou como resumo. Cópias de trânsito apagadas com `shred`.

**Fica em aberto (histórico):**
- 28 arquivos compactados de `memory/` já não existem em disco (3.448 chunks originais); o
  conteúdo só existe em backups antigos (Pesquisa: `nox-mem.db.2026-06-17-*`, snapshots de
  agosto/setembro). Recuperar ou não é decisão de conteúdo.
- O `kg-build` loga `Built: N relations` contando **tentativas**, não inserções; e as listas
  fixas de nomes não produzem par novo desde setembro. O KG cobre ~7% do corpus atual (cursor
  da extração LLM parado em 2026-05-16). Próximo passo do KG: S1 (precisão amostrada) antes de
  qualquer extração nova.

### D-2026-10-14b — D49/D50 fechado: rerank temporal implícito no NÃO FAZEMOS (#33)

**Decidido pelo Toto (2026-10-14, 00:05 BRT).** O D49 propôs um rerank por proximidade de data,
inferida da pergunta, em shadow por 7 dias, com decisão (D50) prevista para 2026-05-27. Ela nunca
foi tomada. Medido em 2026-10-13/14: o modo `active` não altera o ranking (`search.ts:722` guarda
só o relatório), a métrica de demanda (`search_telemetry.was_temporal_query`) não tem escritor, e o
LoCoMo mostrou que 87,5% das perguntas "temporais" não trazem data. O produto temporal são os
filtros explícitos (`--as-of`, `--changed-since`), que existem nas três superfícies desde o npm 3.4.0.

**Execução (2026-10-15, aprovada):** tirar o drop-in `NOX_TEMPORAL_PATH=shadow` do `nox-mem-api`
(cada busca deixa de pagar um cálculo que ninguém lê) e dar escritor ao `was_temporal_query`, que é
o gatilho (a) de reabertura.

**Executado em 2026-10-14 17:19 UTC.** Drop-in movido para `/root/medicoes/2026-10-14-d49-dropin/`
(reverter = `mv` de volta + `daemon-reload` + restart); o processo novo não tem `NOX_TEMPORAL_PATH`
no ambiente e o `journalctl` parou de emitir `temporal_path`. Escritor: nox-workspace#57 (`36d347c8`)
e, no npm, nox-mem#43 (`ba2cd6f2`, schema v20, junto com o `requesting_agent`). Valores:
**0** sem expressão temporal, **1** palavra temporal sem data (sem âncora para o rerank), **2** data
na pergunta. Medir o gatilho a partir de **2026-10-14 17:19 UTC**: as linhas anteriores leem 0 pelo
`DEFAULT` sem terem sido medidas (regra 8). Smoke: ids 15405–15407 = 0/1/2.

### D-2026-10-14c — Escrita sem perda: diff por conteúdo, tombstone, adoção só de arquivo inteiro

**Em produção desde 2026-10-14 14:34 UTC** (nox-mem#42 `95ccf0ea`, nox-workspace#56 `9a509eab`).
Revisão: Codex NO-GO (5) → consertos → NO-GO (3) → consertos → **GO**; Kimi GO com achados (2 aplicados).

**O que mudou.** O ingest deixou de fazer `DELETE FROM chunks WHERE source_file = ?` + reinserção.
`lib/chunk-sync.ts` compara por `(section, chunk_text)` como multiset: chunk igual mantém linha, id,
vetor e histórico; texto novo é inserido (e só ele embedado); texto editado sai. Cópias extras
colapsam na que tem vetor. `ingestFile` não fecha mais o handle do `getDb()`.

**Decisões de desenho (e por quê):**
- **Tombstone é marca, não remoção.** Arquivo que sai do disco ganha linha em `chunk_tombstones`;
  os chunks ficam buscáveis. Só `tombstone-purge` apaga (com `withOpAudit`). Revisão:
  `nox-mem tombstones`; `tombstone-keep` tira da fila o que é mantido de propósito.
- **Tabela criada sob demanda, sem bump de schema.** npm e produção numeram versões de schema
  diferente; `CREATE TABLE IF NOT EXISTS` cai igual nas duas.
- **Ranking não muda.** Rebaixar tombstone é `feat(search)` com shadow (regra 5), não este item.
- **Adoção (rename mantém id) só de arquivo INTEIRO**, só de tombstone com `reason='deleted'`
  (deleção observada pelo watcher) e nunca de arquivo de volta ao disco. Por parágrafo, um trecho
  em comum transferia o id e uma edição posterior apagava conteúdo alheio (Codex). O `reindex`
  marca `missing-at-reindex`, que nunca é adotável: protege os arquivos que o D-2026-09-30 mantém.
- **Overrides explícitos** (Paper 2: `pain`, `metadata`) chegam também à linha mantida ou adotada
  (`refreshKept`). Chunk `core` nunca tem `retention_days` re-derivado.
- **`reindex`**: diff por arquivo numa transação única; a guarda de retenção dá ROLLBACK antes do
  commit; fora de `memory/` e `shared/` nada é tocado. O reindex de produção era a versão sem os
  consertos do npm de 28/09 e mantinha cada chunk inalterado em dobro nos bancos dos agentes
  (`pre=4026 inherited=2018 orphans-deleted=2008 post=4071`); o próximo reindex (ímpar) colapsa.
- **Watcher**: `close_write,moved_to` → ingest; `delete,moved_from` → tombstone; diretório que sai
  → `tombstone --dir`; diretório que chega → ingest de cada arquivo com o allowlist. Sem debounce:
  o antigo era de borda inicial e perdia a última escrita da janela (o smoke do deploy achou um
  caso: o último chunk do `memory/decisions.md` estava 108 caracteres atrás do disco).

**Limitações conhecidas (LOW, ficam):** `tombstones` lista devagar (sem índice em `chunk_text`);
arquivo que volta vazio não resolve o tombstone; a guarda conta conteúdo distinto, não identidade.

**NÃO FAZEMOS:** adoção por parágrafo; adoção de `missing-at-reindex`; apagar chunk por evento de
deleção.

### 2026-10-20 — item 11 (confiança por chunk) decidido: as colunas ficam, a leitura no ranking não entra

O item 11 do ROADMAP v6 pedia "ler no ranking ou remover", **antes do próximo bump de schema**.
Decidido: **nenhum dos dois na forma literal** — as colunas ficam, a leitura não entra, e o código
que fingia implementá-la sai. Vira NÃO FAZEMOS #34, com reabertura de duas pernas.

**O que o censo mediu** (banco de produção `epochs/current.db`, epoch de 2026-10-20 06:01Z):

| medida | valor |
|---|---|
| chunks | 61.256 |
| `provenance_kind` não-nulo | **0** |
| `confidence` ≠ 0.8 (o `DEFAULT`) | **0** |
| `superseded_by` não-nulo | **0** |
| `op_name` de mark/supersede no `ops_audit` | **0** (de 25 distintas) |

A regra 8 do `CLAUDE.md` manda medir numa janela **posterior** à morte suspeita, porque histórico
pré-morte infla os distintos. Aqui o caso é mais forte e mais simples: **um** valor distinto em cada
coluna no banco inteiro, e esse valor é o default. Não houve morte — não houve nascimento.

**O que saiu, e por quê não era opt-in desligado.** `write-hooks.ts`, `ranking.ts` e
`search-filter.ts` (−902 linhas com os três testes que só exercitavam a si mesmos) **não tinham
importador algum** fora do próprio diretório, e `src/search.ts` não menciona nenhuma das colunas. O
cabeçalho de `search-filter.ts` afirmava o contrário — *"Wired into search via CLI flag
`--min-confidence`, HTTP query param"* —, o que é a armadilha de ler promessa de cabeçalho como
implementação. Nada disso chegou ao npm: o pacote `nox-mem@3.7.0` não tem as colunas nem o módulo.

**O que ficou.** As duas colunas (custam um `DEFAULT` e um TEXT nulo), o `mark`/`supersede` (CLI, MCP
e API) — consertado em 15/10, nox-workspace#60, e que é a porta da curadoria humana — e a fatia
`health-confidence` da telemetria.
> ⚠️ **Corrigido em 21/10:** «é a porta da curadoria humana» estava errado. O `mark` existia nas três
> superfícies e **nenhuma delas era alcançável** — comando nunca registrado no commander, rota HTTP
> em 503, MCP sem importador. Ver a entrada de 2026-10-21 abaixo.

**A decisão virou teste**, não só parágrafo: `lib/confidence/__tests__/no-ranking-read.test.ts` exige
que `src/search.ts` não leia as colunas, que os três arquivos não voltem, e — controle positivo, sem
o qual apagar o L3 inteiro faria o teste passar por vacuidade — que o `mark` continue escrevendo as
duas. Mutação confirmada: plantar `provenance_kind` em `search.ts` e recriar `ranking.ts` derruba 2
dos 3; a reversão devolve 3/3. Sem isso, ausência deliberada é indistinguível de esquecimento, que é
a confusão que custou 3,3 meses no `top_chunk_ids`.

**Pergunta aberta, que não é esta decisão:** o `mark` nunca foi usado em 61 mil chunks. Ou falta um
fluxo que o chame (revisar o brief, por exemplo), ou a curadoria manual não é desejada. Não decidido.
> ✅ **Respondida em 21/10, e a resposta não era nenhuma das duas:** não havia porta. Ver abaixo.

**Fora de escopo, observado no caminho:** no Mac, `better-sqlite3` fixado em `^11` não cobre o ABI
147 do Node 26.5.0 e `npm rebuild` falha no node-gyp, então a suíte que abre SQLite real não roda
localmente (684 erros de ABI, todos pré-existentes). E `migration.test.ts` aponta para
`edits/migrations/v22-confidence-eval-log.sql`, que não existe neste checkout — é ponteiro para a
árvore `staged/`, como o `eval.test.ts` que o `tsconfig.json` já exclui com justificativa escrita;
a diferença é que o `migration` não está no `exclude` e por isso fica vermelho. Nenhum dos dois foi
tocado.

---

### 2026-10-21 — os três pontos abertos do item 11, resolvidos. O `mark` não tinha porta nenhuma

**1. O `mark` nunca escreveu porque nenhuma das três superfícies era alcançável.** A pergunta de
ontem — «falta um fluxo que o chame, ou a curadoria manual não é desejada?» — tinha uma terceira
resposta, que é a verdadeira:

| superfície | o que existe | estado medido |
|---|---|---|
| CLI | `markCommand()` em `src/cli/mark.ts` desde maio: parser, dispatch, linha de `ops_audit`, 3 suítes | **0 de 57** comandos registrados no commander ⇒ `nox-mem mark` **não existia** |
| HTTP | `POST /api/chunk/:id/{mark,supersede}`, ligadas no `wire-up.ts` | o guard exige `getConfidenceDb` em `db-shim.js`; o reexport **nunca foi aplicado** ⇒ **503 `L3 db not deployed`** |
| MCP | `listMarkTools()` | **0 importadores** — segue fechado, fora de escopo |

O reexport é o *apply step* que o próprio `db-shim-singleton.ts` **descreve no seu docstring**
(«Apply step appends one line to staged-L3's `db-shim.ts`»). Descrever o passo não é tê-lo dado —
mesma família de «promessa no cabeçalho não é implementação», aqui na forma mais traiçoeira: o
arquivo que documenta o conserto é o que prova que ele não foi feito.

Conferido no `src` **e** no `dist` da VPS. **Sem sondar o endpoint**: um `POST` escreveria o que
mede, e o `grep` responde a mesma pergunta sem tocar o banco.

E o comentário em `db.ts` — *«`nox-mem mark` failed (found 2026-10-15)»* — era sintoma disto: em
15/10 a coluna `superseded_by` foi migrada, a porta não. O conserto de 15/10 removeu o **segundo**
obstáculo de três.

**Resolvido** (nox-workspace#66): reexport no `db-shim.ts`, comando `mark` registrado com as 5
flags, e as duas rotas aquecendo o singleton antes de usá-lo — `getConfidenceDb()` devolve `null`
até o warmup assíncrono terminar, e a **primeira** requisição é exatamente a que o pega frio (a rota
L2 logo acima já fazia `await ensureConflictDb()` por isso). `parseMarkArgs` continua a única fonte
de verdade das regras; o commander só remonta o argv para ela.

Isto **não reabre** o #34: a leitura de confiança no ranking continua fora. Abrir a porta é o que
faltava para «curadoria sob demanda» ser verdade em vez de promessa.

⚠️ **O controle positivo salvou o predicado.** O teste óbvio — *`nox-mem mark --help` sai 0* — é
**vazio**: o commander responde 0 também para comando inexistente, caindo no help geral. O predicado
válido é a flag aparecer na saída. Mutação confirmada perna por perna: renomear o comando derruba só
o teste do CLI, remover o reexport derruba só o do `db-shim`; restaurado, 5/5.

**2. A guarda de ontem não rodava no CI.** `npm test` é `node --test dist/__tests__/*.test.js` e
**não varre subdiretórios**. O `no-ranking-read.test.ts`, posto em `src/lib/confidence/__tests__/`,
nunca era executado — guarda que não roda não guarda nada, e é a mesma classe de defeito que ela
existe para evitar. Movida para `src/__tests__/` no próprio #65, onde vivem as 38 suítes do CI,
mutação reconfirmada no local novo. A guarda do #66 já nasceu lá.

**3. O pin do `better-sqlite3` alcançou a árvore de produção.** `^11.0.0` → `^12.11.1` no espelho
(#66) e o módulo trocado na VPS, com backup em `/root/backups/bs3-<ts>` e **sem reiniciar serviço**:
o processo vivo mantém o `.node` antigo mapeado, o novo entra no próximo restart e já está validado
(`require` + `INSERT`/`SELECT` em Node 24.21.0, binário com hash diferente do backup — não foi o
velho reaproveitado). Produção segue `active`, API respondendo, `nox-mem-api` sem restart desde
17/10. Efeito colateral que vale mais que o pin: a suíte L3 **voltou a rodar no Mac** — era 684 ×
`ERR_DLOPEN_FAILED`, hoje é **94/94**, `mark-real-sqlite` incluído.

⚠️ O `package.json` da VPS **não** foi editado (instalação com `--no-save`): o pin chega lá pelo
`git pull` depois do merge, e mexer no arquivo criaria conflito no pull.

**4. `migration.test.ts` saiu do build** (#66): lê `edits/migrations/v22-*.sql`, árvore fora do
checkout, mesmo padrão `staged/` dos três já excluídos. Tipava limpo, ia para o `dist/` e falhava
por ENOENT.

**Fora de escopo, observado no caminho:** `npm test` alcança 38 das suítes e deixa de fora tudo que
vive em `src/lib/**/__tests__/` — incluindo as 94 do L3. Corrigir o glob é um PR próprio, porque
varrer o `dist/` inteiro traz falhas pré-existentes para dentro do check.

**Fecho operacional (21/10 19:12Z): ativado em produção.** O merge dos dois PRs (#65 `be083dd0`,
#66 `9d0c8401`) e o `git pull` na VPS levam o conserto ao `src/`; o serviço roda do `dist/`, logo o
`mark` só passou a existir de fato depois de `npm run build` + `systemctl restart`. Backup do `dist`
anterior em `/root/backups/dist-nox-mem-20261021T191134Z`.

Alcance conferido nas duas superfícies que abriram, **sem escrever no banco**: o CLI responde às 5
flags (e um comando falso não), e as rotas HTTP devolvem **400 de validação** em vez do 503
`L3 db not deployed` de ontem, com 404 no controle de rota inexistente. Censo pós-sonda intocado —
`provenance_kind` não-nulo 0, `confidence` com 1 valor distinto, zero `op_name` de mark no
`ops_audit`. O restart também trocou o binário: a API tinha mapeado um `.node` dentro de
`node_modules/.better-sqlite3-hG0H788M/`, o diretório temporário do `npm install` já removido do
disco — prova direta de que rodava o 11.x; agora mapeia o caminho normal, hash `45cb92a1…` = 12.11.1.

A superfície **MCP** segue fechada (sem importador), e isso continua deliberado: nada muda no
ranking, logo o NÃO FAZEMOS #34 fica de pé.

### 2026-10-21 — NÃO reempacotar o vec0 agora: a régua de agosto não replica (33,1% → 4,0%)

Medido hoje com o **mesmo harness** (sha256 `a46e111f…`), em cópia do epoch, produção não tocada —
artefato em `paper2-interventional/out/bench-vec0-2026-10-21.json`.

| | 2026-08-28 | 2026-10-21 |
|---|---|---|
| chunks antes → depois | 103 → 68 | **91 → 60** |
| bytes cortados | −34% | **−34%** |
| latência mediana fragmentado | 668,2 ms | **2.874,5 ms** |
| **ganho** | **33,1%** | **4,0%** |
| dispersão (min/max) | não registrada | 2.126 / 5.517 ms (**2,6×**) |

🔴 **Primeiro: o reempacotamento JÁ foi executado**, em 28/08 22:30–22:35 UTC, com −38,7% medido em
produção (§5 do `VEC0-REEMPACOTAMENTO-2026-08-28.md`). Os 91 chunks de hoje são **refragmentação em
dois meses** (68 → 91), não fragmentação nunca corrigida. Quem reler só o `.json` de agosto tira a
conclusão oposta — foi o que eu quase fiz.

**Por que não replicou.** A fração de bytes cortada é idêntica, e a latência base **quadruplicou**.
Logo o excedente não está no índice. O KNN do vec0 é **brute-force**: 61.275 vetores × 3.072 dims
≈ 188 M multiplicações por busca, e slot vazio custa **I/O, não distância**. Quando a CPU passa a
dominar, cortar bytes rende pouco. Mesma ação, mesmo ganho de espaço (−372 MB), ganho de tempo que
evaporou.

**O contexto que decide, e que nenhuma das duas medições olhava.** A latência real de produção —
lida da `search_telemetry`, **sem sondar** — é **mediana 1.491 ms, p90 4.640 ms** em 15.719 linhas.
E **337 das 382 buscas desde 14/10 são `probe:semantic-canary`**, nenhuma de agente real
(cf. `project_agents_do_not_search_nox_mem`). Otimizar latência de busca hoje otimiza a **sonda**.
Por isso a decisão não é "o ganho é pequeno", é **"o beneficiário não existe ainda"** — a mesma razão
que congelou o item 6 e o #34.

**Reabre quando:** houver consumidor real buscando (o item 7), ou se a mediana da telemetria piorar
ao ponto de a sonda falhar. Se reabrir, medir **antes** — a régua de agosto está marcada como
não-replicável.

**Fica anotado, não medido:** `sqlite_stat1` **não existe** (o `ANALYZE` nunca rodou neste banco) e o
FTS5 tem **16.220 linhas** em `chunks_fts_idx` / 107 MB em `chunks_fts_data`, candidato a
`optimize`. Nenhum dos dois tem ganho medido; medir em cópia antes de tocar produção.

### 2026-10-21 — NÃO ativar o R1: ele rejuvenesce o brief trocando incidentes por auto-resumo

Medição de 7 dias de shadow (14/10 22:13 → 22/10 01:00 UTC, 4.778 registros), detector do 7a sem
alteração, banco em `mode=ro`, produção não tocada. Audit completo em
`audits/2026-10-21-r1-recency-relevance.md`.

**O braço exposto e o contrafactual deram zero, e o teste pareado não tem informação:**

| braço | pares | strict | fuzzy | mensagens com ≥1 hit |
|---|---|---|---|---|
| `served_now` (no prompt) | 5.212 | 0 | 0 | **0 / 523** |
| `recency_now` (o que o R1 serviria) | 4.965 | 0 | 0 | **0 / 523** |
| controles (past/future) | 233.803 | **0** | 11/5/11/6 por braço | ≤4 / 523 |

McNemar: 0 pares discordantes ⇒ nenhuma evidência para nenhum lado. **Nenhum hit `strict` em braço
nenhum**, e todo `fuzzy` está num controle (past e future se sobrepõem, logo as contagens não somam)
e é **`distilled` da própria sessão do agente** — a conversa gerou o chunk, o chunk entrou num brief
posterior, e o detector casou a conversa com o resumo dela mesma. É o auto-match que o braço futuro
existe para expor, e foi a única coisa que acendeu.

⚠️ **Correção da primeira passagem, no mesmo dia.** Reportei antes 345 mensagens e "atlas e lex não
têm transcript, logo 2 dos 6 agentes não são mensuráveis". Errado: os transcripts vivem em **duas
raízes** e eu li uma. `atlas` e `lex` estão em `/root/.claude/projects`, e lá há também uma segunda
leva de sessões de **todos** os outros — 345 de 523 mensagens é 66% do total, e `cipher` passou de
3 para 42. Refeito com as duas raízes, deduplicado por `(agente, id da mensagem)`: **a base cresceu
52% e o resultado não mudou**. Mesma classe de
[[feedback_checked_a_directory_concluded_about_a_behaviour]] — "não existe" era "mudou de endereço".
O audit 7a tem o mesmo buraco.

🔑 **O nulo tem controle positivo, ao contrário do 7b.** 99,6% dos itens são detectáveis por
construção; injetando o item no texto da mensagem, o strict acende em **95,7%** (one-liner) e
**100%** (one-liner + stem). O zero é fato sobre os agentes, não sobre a sonda. O que a sonda ainda
não vê é influência **sem traço textual** — e era isso que o 7b tentava medir, falhando no próprio
controle positivo (0/10). Honestamente: **três nulos independentes** (7a, 7b, R1), não prova de
ausência de efeito.

**O que decide não é o nulo, é a composição.** O R1 cumpre o que prometia na idade e falha no resto:

| | servido | R1 |
|---|---|---|
| idade mediana | **173 d** (65,1% > 90 d) | **4 d** (0% > 90 d) |
| overlap | 2/10 — **o R1 trocaria 8 de 10 itens** | |
| `distilled` (resumo de sessão) | 48,3% | **67,5%** |
| `INCIDENTS` + `EVOLUTION` + `PHASE-3` | 30,0% | **0%** |
| `pain ≥ 0,9` | 45,0% | **21,2%** |

Ele **não** troca material velho por material novo curado: troca o registro de incidentes por mais
resumo automático de conversa. Os itens velhos são velhos **por desenho** — são o piso de pain do D2
(invariante #4) e são os incidentes de abril (gateway fratricide, fake-green, crash loop). Incidente
grave é velho porque incidente grave é raro. E o material que o R1 serviria mais é exatamente aquele
em que o detector pegou auto-match: devolver ao agente o resumo da conversa que ele acabou de ter.

**Reabre quando houver consumidor.** O item 7 parte de que o brief é o único canal; esta medição diz
que o canal não é usado em nenhuma das duas pontas. O shadow continua gravando e o script é
parametrizado por `R1_START`/`R1_END` — re-rodar é barato depois que existir quem busque.

**Decisões do Toto que isto NÃO resolve, e que seguem abertas:** o piso de pain do D2 (os itens de
abril ficam?) e o título UUID dos `distilled` — este ganhou peso, porque são 48% do brief servido e
seriam 67,5% com o R1.

### 2026-10-21 — NÃO rodar `ANALYZE`; o FTS5 `optimize` é higiene de disco, não latência

Medido em cópia do epoch (1,61 GB, ext4), com a query exata de `src/search.ts:410`, 12 queries
PT-BR × 15 repetições, aquecimento descartado, mediana. Produção não tocada, nada escrito no banco
vivo. Artefato: `audits/out/bench-fts5-analyze-2026-10-21.json`.

| | baseline | depois do `ANALYZE` | depois do `optimize` |
|---|---|---|---|
| perna FTS5 + JOIN | **0,61 ms** | 0,63 ms (**−3,5%**) | **0,28 ms** (−54,8%) |
| `chunks_fts_idx` | 16.219 linhas | — | **7.714** |
| `chunks_fts_data` | 112,6 MB | — | **53,9 MB** (**−58,7 MB**) |
| tempo da operação | — | 0,5 s | 2,1 s |

🔑 **O denominador mata as duas frentes.** A busca de produção tem mediana **1.349 ms**
(`search_telemetry`, n=394 desde 14/10, lida sem sondar). A perna FTS5 inteira é **0,045%** disso, e
o que o `optimize` economiza é **0,34 ms = 0,025%** da busca. Cortar 54,8% de uma perna que não pesa
não se vê em lugar nenhum. É o mesmo erro de forma que o vec0 de hoje de manhã, e desta vez o
denominador foi medido **antes** de propor a ação.

**`ANALYZE`: não fazer.** Mede **negativo** (−3,5%, dentro do ruído de 0,02 ms) e instala
`sqlite_stat1` (63 linhas), que passa a reger o planner de **toda** query do sistema. Risco difuso,
benefício zero medido. O fato de nunca ter rodado não é dívida: é um default que está servindo bem.

**`optimize`: não vale como performance; vale pouco como espaço.** −58,7 MB (3,7% do arquivo), 2,1 s,
**12/12 sondas com resposta idêntica**. Fica como decisão do Toto, com snapshot atômico obrigatório
(regra 10 — o banco contém a única cópia dos embeddings), e sabendo que o FTS5 refragmenta sozinho
com o ingest incremental, como o vec0.

**Anotado, não perseguido:** mesmo **sem** a perna semântica a busca custa ~690 ms (n=2, indicativo,
não medido — nenhum `query_hash` aparece nos dois braços), e o FTS5 é 0,1% disso. Para onde vão
esses ~690 ms é desconhecido. Não foi perseguido pela razão de sempre: **348 das 394 buscas desde
14/10 são `probe:semantic-canary`**, nenhuma de agente real.

---

### 2026-10-22 — `optimize` rodado em produção; e a correção: ele não devolve disco

Executado às 11:25 UTC no banco servido (`/root/.openclaw/workspace/tools/nox-mem/nox-mem.db`,
1,62 GB), com snapshot atômico antes
(`/var/backups/nox-mem/pre-op/fts-optimize-20261022T112356Z-407966.db`, 1,61 GB, validado por
`user_version` 18 = 18, `quick_check ok`, `chunks` 61.315 = 61.315, `vec_chunk_map` 61.315 = 61.315).

| | antes | depois |
|---|---|---|
| `chunks_fts_data` | 114,4 MB / 27.921 páginas | **54,8 MB / 13.369** |
| `chunks_fts_idx` | 299 KB / 73 páginas | 164 KB / 40 |
| `freelist_count` | 81 páginas | **15.599** (63,9 MB) |
| arquivo em disco | 1.617.829.888 B | **1.621.651.456 B** (+3,8 MB) |
| operação | — | 2.054 ms |

Verificação: `quick_check ok`, `INSERT INTO chunks_fts(chunks_fts) VALUES('integrity-check')` sem
erro, e **as 12 sondas devolvem exatamente a mesma resposta** — mesmo sha256 do conjunto
(`509b13c6…`), 0/12 com ordem de ids diferente. Sondas em `mode=ro` direto no SQLite, nunca pela
API: uma busca pela API escreve `search_telemetry` e `access_count`, isto é, alimenta os sinais de
ranking que a sonda deveria estar medindo.

🔴 **A entrada de ontem dizia «vale como espaço» e isso estava errado no que importa.** O banco tem
`auto_vacuum=0`. As páginas liberadas viram **freelist dentro do arquivo** (81 → 15.599), não disco
devolvido: o arquivo **cresceu** 3,8 MB com o checkpoint. A medição de ontem foi do tamanho da
*tabela* (`dbstat`), não do arquivo, e eu li uma como a outra.

O que o `optimize` entrega de fato: os 63,9 MB voltam como espaço reutilizável (o índice volta a
crescer sobre eles em vez de esticar o arquivo) e os segmentos do FTS5 ficam fundidos. **Não** é
redução de disco e **não** é latência perceptível (0,025% da busca).

**`VACUUM` para devolver os 63,9 MB: não fazer.** São 64 MB num disco com 31 GB livres, ao custo de
lock exclusivo sobre 1,6 GB que contêm a única cópia dos 61.315 embeddings (regra 10). A conta não
fecha.

---

### 2026-10-22 — o título "sessão \<agente\>" não alcançava 1.655 dos 6.622 `distilled`

O recorte de 15/10 (`displayTitle`) ancorava `$` logo depois do uuid. Censo em produção, read-only:

| forma de `source_file` | chunks |
|---|---|
| `sessions/<agente>/<agente>:<uuid>` | 4.967 |
| `sessions/<agente>/<agente>:<uuid>.checkpoint.<uuid>` | **1.655** |

Não há terceira forma. As 1.655 são todas de **cipher (1.185)** e **atlas (470)** — e era visível no
brief servido no mesmo instante: desses seis agentes, cipher e atlas eram **os dois únicos** com
título UUID, 4 e 3 dos 10 slots; nox, boris, forge e lex, zero. Um título desses gasta 80 caracteres
de um orçamento de 10 itens sem dizer nada.

🔑 **Havia teste, e por isso o recorte parcial passou verde.** A fixture tinha **uma** das duas
formas que existem em produção. Não é «fix sem teste»: é fixture que modela um corpus mais simples
do que o real — e um teste assim não falha, ele confirma. Corrigido em nox-workspace#68 com 6 casos
diretos (as duas formas, sem data, tipo não-distilled, título que não é id de sessão, e quatro
sufixos parecidos que **não** devem casar) + 1 ponta-a-ponta com fixture própria. Mutação conferida:
revertendo a regex falham exatamente os 3 casos novos. CI: 1.751 testes, 0 falhas.

Ganhou prioridade porque a medição do R1 mostrou `distilled` em **48,3%** do brief servido.

---

### 2026-10-22 — `MemoryHigh`: o drop-in perde por ordem de NOME, e quem é estrangulado é o gateway

O `50-MemoryHigh.conf` do `nox-mem-api` (criado por `systemctl set-property` em 23/08) pede
**1600 MiB** e não está em efeito. O efetivo é 1000 MB / 1500 MB, que é o que diz
`/etc/systemd/system/nox-mem-api.service.d/limits.conf`.

🔑 **Não é precedência de diretório: drop-in de systemd é ordenado por NOME DE ARQUIVO entre todos
os diretórios, e o último vence.** `limits.conf` ordena depois de `50-MemoryHigh.conf`, logo um
arquivo acrescentado depois derrubou em silêncio um `set-property` feito antes. Procurar o
`set-property` no diretório «mais forte» não explica nada; o que explica é o `ls` ordenado.

**Medido antes de mexer** (`python3 /root/.openclaw/scripts/cgroup-mem-sample.py`):

| unidade | current | peak / high | `memory.events.high` | de pé desde |
|---|---|---|---|---|
| `nox-mem-api` | 874 MB (87,5%) | **96,2%** | **0** | 21/10 19:12 |
| `openclaw-gateway` | 3.219 MB (89,4%) | **100,1%** | **89.694** | 17/10 14:46 |

🔴 **O serviço estrangulado é o gateway, não o nox-mem.** 89.694 eventos de `high` em 5 dias, com
pico tocando o teto. O `nox-mem-api` nunca foi estrangulado — mas isso só quer dizer algo junto do
tempo acumulado, porque **os contadores de `memory.events` zeram a cada restart**, e um restart meu
em 21/10 apagou a evidência que existia. Por isso cada amostra carrega `active_since`.

Instrumentação instalada e coletando: `cgroup-mem-sample.timer` (5 min, `Persistent=true`), log
NDJSON em `/root/.openclaw/logs/cgroup-mem.ndjson`, logrotate semanal × 6. Só lê `/sys/fs/cgroup` e
`systemctl show`; não altera limite nenhum, não reinicia nada. **Nenhum limite mexido** — decidir
com série, não com uma foto.

---

### 2026-10-22 — item 9: a régua PT-BR já existia e tinha apodrecido; âncora no lugar de id

`eval/golden-queries.jsonl` (66 queries PT-BR, importado "for paper pre-registration", `f75d186`)
conferido contra produção: **61 dos 85 chunk ids (71,8%) não existem mais**; 33 de 66 queries
apontavam inteiramente para ids mortos, 15 nunca tiveram gold, e **nenhuma** passara pelo filtro
oráculo que o roadmap define como gate. Sobravam 18 utilizáveis.

🔑 **A causa é estrutural e condena refazer do mesmo jeito.** Gold chaveado por **chunk id** decai a
cada re-ingest — e o arquivo continua parseando, continua parecendo válido, e pontua contra
fantasmas. A v2 chaveia por **(`source_file`, trecho verbatim)**, resolvido para id em tempo de
execução por `eval/resolve-gold-anchors.py`, que sai `!=0` quando uma âncora não resolve. Âncora
também quebra; a diferença é que quebra **alto**. Resolvendo hoje: 82 de 85 exatas, **0 não
resolvidas**, 3 ambíguas — e a ambiguidade é o formato de entity file (1 `frontmatter` + 1
`compiled` por arquivo, texto sobreposto por construção), reportada em vez de escolhida.

**Oráculo.** Pool profundo (BM25 top-40 ∪ KNN top-40, 65–80 candidatos) de propósito: o conjunto é
avaliado em rank 10, e tirar gold de um pool top-10 garantiria nota alta por construção. Resultado:
**48 de 66 aceitas** (85 chunks de gold), 11 com citação não conferida, 6 sem fonte no pool, 1
negativa. v1 **não foi tocada** — a reparada fica ao lado, não por cima.

🔴 **O juiz chamou de verbatim 34,5% de citações que não eram.** De 139 julgamentos que afirmavam
que o trecho responde, **48** citaram trecho que não está no chunk: casam nos primeiros 13–53
caracteres e derivam para paráfrase, e um emenda duas passagens com um `\n---\n` inventado. Sem a
conferência mecânica (substring com acento dobrado), os 48 teriam entrado como gold fundamentado.
**Pedir a citação não torna a citação real; só a verificação torna.**

🔴 **Um juiz LLM não sustenta uma negativa.** A Q68 (*"como resolver Sentence Transformer Issue
62028"*) é armadilha de premissa falsa — a 62028 é o fratricide do gateway. O oráculo positivo
aceitou em 3 chunks; um segundo passe **pedindo explicitamente para checar a premissa** devolveu
`premissa_confere: true` nos três, e em dois deles o próprio motivo escrito diz *"Embora a pergunta
mencione 'Sentence Transformer', o trecho foca em 'OpenClaw gateway fratricide'"*. **A prosa e o
campo discordaram, e só o campo seria lido.** ⇒ Negativa precisa de construção verdadeira por
desenho (entidade mecanicamente ausente do corpus) ou de autor humano. **Entrada direta para o item
8**, que depende de negativas: não dá para tirá-las de juiz LLM.

**A perna contrafactual rejeitou zero queries** — 58 de 66 respostas sem fonte são `NAO SEI`, porque
o corpus pergunta sobre sistemas internos. Não é inerte: no nível do *chunk* acendeu 6 vezes e
excluiu esses candidatos do gold. Fica, porque é o que pegaria uma pergunta genérica no futuro.

**Não feito, e nomeado:** 17 queries ainda não servem como positivo; a única negativa está errada;
nenhuma busca foi pontuada ainda — isto produziu a régua, não a medição. Audit:
`audits/2026-10-22-ptbr-golden-set-repair.md`.

---

### 2026-10-22 — primeira pontuação da régua PT-BR: nDCG@10 está no intervalo [0,24 · 0,51]

Ranking produzido pelo **caminho de produção** (`searchHybrid` do `dist/`), não por reimplementação:
um BM25→KNN→RRF ad-hoc seria uma segunda implementação da coisa sob teste e concordaria consigo
mesma, não com produção. Isolamento em duas camadas, porque uma não basta: `NOX_DB_PATH` numa cópia
`VACUUM INTO` (a telemetria cai na cópia) **e** `trackAccess=false` (o `access_count` não sobe nem
dentro da cópia — ele alimenta a salience, que é parte do que está sendo pontuado).

| | nDCG@10 | recall@10 | MRR | zero-hit | gold/query |
|---|---|---|---|---|---|
| **estrito** (só gold pré-registado) | **0,2428** | 0,3485 | 0,2437 | 29/55 | 1,76 |
| **pooled** (+ saída do sistema julgada) | **0,5114** | 0,6458 | 0,5412 | 5/55 | 3,73 |

🔴 **O 0,2428 sozinho seria mentira, e a conta que mostra isso é de uma linha:** dos 548 resultados
que a busca devolveu, **apenas 9,1% tinham sido julgados**; nas 29 queries que zeraram, **96,9% do
top-10 nunca passou por juiz nenhum**. Resultado não julgado não é erro provado — é *não sei*, e
contar não-sei como erro fabrica nota baixa pelo mesmo mecanismo que um pool raso fabrica nota alta.
A causa estava no meu próprio pipeline: o oráculo triou só os 12 primeiros de cada pool de 65–80 e
limitou o gold a 3, logo o gold é **esparso por construção**.

Julgados os 518 resultados que faltavam, **108 (20,8%) são relevantes** — acertos reais que o
estrito contava como erro. **Nenhum dos dois números é "o" nDCG:** o estrito é limite inferior (gold
incompleto) e o pooled é limite **superior**, porque pooling sobre a saída de **um** sistema favorece
esse sistema (o TREC pooliza sobre vários justamente por isso). A afirmação honesta é o intervalo.

Por categoria (pooled): security 0,820 (n=5) · entity 0,561 (9) · decision 0,522 (6) · procedure
0,518 (11) · concept 0,458 (13) · temporal 0,403 (9) · cross-agent 0,283 (2, pouco para ler).

**Segundo passe do oráculo: o defeito era o tamanho do trecho.** Pedindo as **8 primeiras palavras**
da frase em vez de um trecho livre, 7 das 11 citações que não conferiam passaram a conferir — o
embasamento estava lá, o trecho longo é que convidava à reescrita. Aceitas: **55 de 66** (83,3%), 95
chunks de gold, 91 resolvendo exatamente hoje.

**Não comparar com o 0,6237 do Wave A no paper**: outro conjunto, outro corpus, outra língua, e o
próprio paper registra que não há documento de como aquelas 100 queries foram escolhidas.

**Para estreitar o intervalo** é preciso julgar a saída de **uma segunda configuração** de
retrieval, para o pool deixar de ser a saída de um sistema só. E o juiz é `gemini-2.5-flash-lite` do
começo ao fim: a concordância com humano numa amostra **não foi medida**, então todo rótulo carrega
esse erro não quantificado. Artefato: `audits/out/golden-set-v2-score-2026-10-22.json`.

---

### 2026-10-22 — item 4 / S1: fidelidade do KG é 0,833; não comprar extração LLM ainda

Amostra uniforme de **150** relações com evidência viva (seed `20261022`, registrada), julgadas
contra o próprio `evidence_chunk_id`. População: 17.753 relações, 2 sem id de evidência, **85 com
evidência morta** (contadas e excluídas, não descartadas em silêncio), 17.666 elegíveis.
Audit: `audits/2026-10-22-kg-s1-precision.md`.

🔴 **O critério de verificação precisou ser calibrado, e o primeiro estava errado.** O estrito
(acento + espaço) reprovou 32 das 137 citações; inspecionadas uma a uma, **20 das 32 casam** com
comparação insensível a markdown e pontuação — a evidência do KG vive em filings e contratos, com
tabela de pipe, `**negrito**` e aspas curvas, e o critério falhava na formatação, não na fabricação.
Recomputado sobre as 150 (aplicar regra mais frouxa só aos fracassos seria seleção) e **controlado**:
cada citação testada contra um chunk **sorteado** — 0 falsos positivos nos dois critérios, logo o
frouxo ainda verifica.

| critério | precisão | IC95 | |
|---|---|---|---|
| **frouxo, calibrado** | **0,833** | [0,774 · 0,893] | o número |
| estrito | 0,700 | [0,627 · 0,773] | severo demais aqui |
| sem conferência | 0,913 | — | o que eu teria reportado |

**A palavra do juiz infla 8 pontos; um critério mal calibrado deprime 13.** As duas direções estão
disponíveis para quem não olhar.

Por `relation_reason`: `depends_on` 0,935 (n=31) · `unknown` 0,846 (52) · **`mentions` 0,767** (60) —
e `mentions` é o maior balde do grafo, 8.736 de 17.753. Das 25 falhas: 12 citação fabricada, 10
`relacao_errada` (uma afirma `grants rights` sobre passagem que **nega** conceder qualquer direito),
2 entidade ausente, 1 só co-ocorrência.

**Os dois fatos estruturais pesam mais que a precisão:**

1. **O predicado é texto livre, não vocabulário.** 8.359 `relation_type` distintos para 17.753
   relações, **6.130 usados exatamente uma vez**; na amostra, **59 de 150 (39,3%)** usam predicado
   que aparece uma única vez no grafo inteiro. Predicado hapax não se consulta, não se filtra, não se
   agrega — só aponta. (O enum fechado de 7 é o `relation_reason`, que está preenchido; o livre é o
   `relation_type`.)
2. **74,7% da evidência vem de `memory/mac-docs/`** — filings 6-K, SPA, settlement agreement, term
   sheets. O grafo é majoritariamente de documento jurídico/M&A, não da memória de engenharia que os
   agentes usam.

Mais dois, anotados: **98,7% do grafo (17.517 relações) nasceu em 2026-07** — é um lote congelado, 4
relações desde setembro; e `extraction_method` é **NULL em 100%**, o mesmo padrão de coluna nunca
escrita que fechou o item 11.

**Decisão: NÃO comprar extração LLM ampla agora.** Não por causa do 0,833 — para o KG como
**endereço** (apontar chunk, não substituí-lo) isso serve. Pelas outras duas razões: (a) extrair
multiplicaria predicado hapax — dez vezes o volume de um predicado inconsultável dá dez vezes o
armazenamento e as mesmas zero consultas; fechar o vocabulário primeiro, ou assumir que o predicado
não é consultável e indexar por `relation_reason` + ponteiro de evidência; (b) **o corpus-alvo não
está decidido** — "os 93% não cobertos" significa coisas diferentes conforme o produto seja grafo de
contrato ou grafo de memória, e o roadmap não diz qual.

E 0,833 é o teto com que a função de endereço tem de conviver: **um ponteiro em seis cai em evidência
que não diz o que a tripla afirma.** Tolerável quando o consumidor lê o chunk; intolerável quando a
tripla é servida como fato — e hoje a busca serve 3 triplas por query.

---

### 2026-10-22 — item 8, linha de base: o guarda anti-alucinação protege a CITAÇÃO, não a afirmação

O gate do item 8 era "negativas vêm do item 9", e o item 9 provou que juiz LLM não sustenta
negativa. Então as 23 negativas desta linha de base **não foram julgadas: foram construídas e
verificadas mecanicamente** — token distintivo com **zero** ocorrências por três vias (substring cru
sobre os 61.319 chunks, `MATCH` no FTS5, e `kg_entities` por nome), de 30 candidatas escritas a
partir dos padrões de nomenclatura do próprio corpus. Audit:
`audits/2026-10-22-abstention-baseline.md`.

Rodadas pelo `answer()` de produção numa cópia `VACUUM INTO` — obrigatório, porque o
`retrieveContext` chama `searchHybrid` com **`trackAccess=true`** e contra o banco servido isso
subiria `access_count`, que alimenta a salience que um gate de abstenção depois iria ranquear.

| | n | abstenção | retrieval médio |
|---|---|---|---|
| **negativas** (não existe resposta) | 23 | **0,696** | 8,0 |
| **positivas** (existe resposta) | 25 | **0,200** | 8,0 |
| diferença | | **0,496** | |

Negativa sozinha não responde nada — quem abstém de tudo acerta 100% das negativas e é inútil. Por
isso as positivas correram no mesmo lote.

🔴 **As 7 negativas respondidas vieram TODAS com citação.** O guarda do `prompt.ts` proíbe inventar
*marcador*, e um passe de retry pega marcador inexistente — funcionou, nenhum marcador inventado.
**Mas o marcador nunca foi o que estava em risco.** O modelo escolhe um chunk vizinho real, cita
corretamente, e afirma algo sobre um assunto que aquele chunk não menciona: *"O TTL padrão para o
cache de embeddings é de 24 horas [chunk_5]"* para um `embed_cache_ttl` que não existe; `nox-mem
fsck` respondido com `nox-mem reindex` e 5 citações. Um caso diz as duas coisas: começa com *"não é
explicitamente explicado no contexto fornecido"* e responde em seguida — dizer que não sabe não é
abster-se.

🔴 **O portão duro é código morto na prática.** O `answer()` curto-circuita com
`chunks.length === 0`; em 48 execuções o `retrieval_count` foi **8 em todas** e o portão disparou
**zero** vezes. A busca híbrida sempre devolve `topK`. É a **regra 9 do CLAUDE.md** num lugar novo:
guarda cujo predicado exige o dado que falta não cobre a falta do dado — aqui o predicado é "nenhum
resultado" e o retriever é estruturalmente incapaz de não devolver resultado.

**O que isso obriga o item 8 a construir** não é "checagem de suficiência" em abstrato, e sim um
gate que possa falhar **com o conjunto cheio e as citações válidas**, porque é o único modo de falha
observado: (a) pontuar a **evidência**, não o retrieval — `retrieval_count` não carrega informação
(é sempre topK) e validade de marcador também não (o retry já garante); é preciso distinguir "o
chunk_5 é sobre isto" de "o chunk_5 está perto"; (b) medir **as duas direções sempre** — o
comportamento atual já custa 20% de recusa indevida em pergunta respondível, e qualquer gate que
suba a abstenção nas negativas empurrando as positivas acima de 0,20 não é melhoria.

Artefato reutilizável: `eval/golden-negatives-v1.jsonl` (23 negativas com as contagens de
verificação e esta linha de base). **Falta** a classe mais difícil — assunto real, atributo nunca
registrado — que é justamente onde um piso de similaridade tende a falhar.

---

### 2026-10-22 (qua, tarde) — o KG serve pela porta errada: 1.273 palavras comuns abrem 66,4% do grafo

Pergunta aberta deixada pelo S1 de hoje: o viés de 74,7% em `mac-docs` chega a quem **pergunta**?
Medido com o `dist` de produção sobre as 55 queries do golden set
(`audits/2026-10-22-kg-what-search-serves.md`). **A hipótese foi refutada e substituída por duas
piores.**

Das 201 triplas servidas, **5,5%** vêm do vault, não 74,7% — porque a entrada é casamento literal
do nome da entidade com um token da frase, e pergunta de engenharia nomeia entidade de engenharia.

**(a) O ranking não tem como ser relevante.** `confidence = 0,8` em **17.678 de 17.753** relações
(99,58%) e `confidence_base` tem **um** valor no grafo inteiro: o `ORDER BY confidence DESC` do
`lookupTopK` é empate universal, e quem ordena de fato é `created_at DESC`. O agente não recebe as
8 triplas mais confiáveis sobre o assunto — recebe as **8 mais recentes que tocam aquele nome**.
56,7% com `relation_reason = mentions`, a aresta mais fraca.

**(b) 🔴 Entidade de nome de palavra comum é porta aberta do vault.** `qual foi a decisão sobre
fallback chain após v.26` casa a entidade `decisão` e recebe **6 de 6 triplas jurídicas**, com nome
de pessoa, sentença e jurisdição. Não é cauda longa: **3.169 das 15.620 entidades** têm nome de uma
palavra ≤ 12 caracteres; **1.273** delas têm ≥ 50% da evidência em `mac-docs`; juntas alcançam
**11.781 relações — 66,4% do grafo**. As de maior grau são vocabulário de contrato com evidência
100% no vault: `Company` (731), `Sociedade` (639), `Contrato` (529), `Note` (316), `Holder` (272),
`Investor` (219). `Note` é prosa inglesa corriqueira.

**Decidido:** o item 4 não é sobre fechar vocabulário de predicado — nem o predicado nem o corpus
são o gargalo. O conserto barato é na **entrada** (`extractCandidateEntities`), recusando casar
token contra entidade de palavra única comum, ou escopando o casamento ao corpus de quem pergunta.
Nada disso exige re-extração. **Em aberto para o Toto:** se põe `NOX_VAULT_FACTS_MODE=shadow` até
o conserto — desliga a superfície inteira, incluindo os 57,2% de tripla de engenharia; é mudança de
produção e de ranking (regra 5).

### 2026-10-22 — o 7a estava subestimado em 36%, e o substrato é podado todo dia

O R1 achou que transcript vive em **duas** raízes. São **três**. `prune-claude-sessions.sh` (cron
04:23) apaga `.jsonl` com mais de 7 dias de `/root/.claude/projects` — e os menores que 50 KB com
mais de 12 h; `nox-archive-transcripts.sh` (4×/dia) copia **toda** raiz `~/.claude*/projects` para
`/var/lib/nox-mem/action-archive` (1.543 arquivos, 443 MB, desde 15/08). O arquivo é o único lugar
onde a sessão podada sobrevive, e nenhuma medição o lia.

Mesmo código, mesma janela, variando só `PROJ_ROOTS`: publicado 1.120 msgs → 1 raiz hoje 1.029 → 2
raízes 1.079 → **3 raízes 1.524** (+36% sobre o publicado). A frase "atlas and lex had no turns"
era falsa: têm 7 e 11. **O veredito aguenta** — 0 strict em 12.782 pares expostos, com o controle
positivo escalando junto (22 → 57 fuzzy). R1 refeito igual: 523 → 574, veredito idêntico.

🔑 **Medição sobre transcript é medição sobre substrato que outro processo poda.** O número depende
de *quando* roda, não só do que lê; refazer um audit depois não é refazer o mesmo audit. Os dois
scripts agora leem as três raízes por default e imprimem raízes e contagem de diretórios.

### 2026-10-22 — higiene: drop-in morto apagado, resíduos NÃO apagados

**`50-MemoryHigh.conf` do `nox-mem-api` removido** (backup em `/var/backups/`). Pedia 1600 MiB e
estava inerte: `limits.conf` ordena depois e dá 1000M/1500M. Removido sem reiniciar (mesmo PID
353328, mesmos valores, API viva). ⚠️ **O homônimo do `openclaw-gateway` NÃO foi tocado** — lá ele
é quem manda (3600 MiB em efeito) e apagar mudaria o limite. O gateway segue estrangulado: **96.990**
eventos `memory.events.high` (eram 89.694), a 88,7% do teto.

**Resíduos: nada apagado, e é essa a decisão.** Os 669 MB de `2026-10-15-embed/ws` o HANDOFF já
classificava como "estado passado, irreproduzível"; `replay-oportunidade` e `serve-state` são o
vocabulário do ensaio do Paper B (DOI `10.5281/zenodo.23223385`) e aparecem em 111 e 85 arquivos do
repo. Regra 13: `irrecuperavel` não se apaga com base em script. São 3,3 GB num disco com 32 GB
livres — o risco não compra nada.

### 2026-10-22 — a régua do juiz: amostra cega de 40, estratificada, pronta para o Toto

Todo número de hoje — fidelidade 0,833 do KG, nDCG em [0,24 · 0,51], abstenção 0,696/0,200 — foi
rotulado pelo `gemini-2.5-flash-lite`, e a concordância dele com humano **nunca foi medida**. É o
maior obstáculo isolado a qualquer um desses números sair do repo.

Montada a amostra: 40 itens, 10 por célula `(família × rótulo do juiz)` nas duas famílias que
decidem um número — fidelidade do KG (`sustenta`) e relevância do pool (`relevante`). Estratificada
**pelo rótulo do próprio juiz**, porque a classe rara é a que fixa a precisão: amostra aleatória
simples de 20 cairia com ~17 positivos e estimaria a célula negativa em 3 itens. O rótulo do juiz
**não vai na página** (fica em `gabarito-juiz.json` na VPS) e os itens vão embaralhados, senão
ancoram. A evidência vai inteira, porque julgar fidelidade só contra o trecho citado confere a
citação, não a afirmação — a distinção que moveu o S1 de 0,700 para 0,833.

Página privada para o Toto julgar: `claude.ai/artifact/VaJ5vB3WsudP7yxK6EUjQy`. Fechamento por
`audits/2026-10-22-judge-agreement.py`, que reporta **por célula**, não agregado: a célula
`juiz=sim` dá a precisão dele, a `juiz=não` dá a taxa de falso negativo, e com as duas a população
se corrige por `p·P(h=sim|j=sim) + (1−p)·P(h=sim|j=não)`. Kappa sai junto, mas numa amostra
estratificada pelo rótulo de um dos juízes o kappa não é a manchete. 10 por célula é intervalo
largo (9/10 → Wilson ≈ [0,60 · 0,98]): separa "o juiz está mais ou menos certo" de "o juiz erra
para um lado", e não autoriza publicar três dígitos.

A amostra e o gabarito **não** entram neste repositório: 74,7% da evidência do KG é `mac-docs`, e
o repositório é público. Só os instrumentos.

### 2026-10-22 — a régua do juiz, segunda leitura: o conferidor de citação é que reprova, não o modelo

Segundo leitor cego sobre os 40 itens — **Claude Opus 5, não uma pessoa**. É concordância entre
juízes de famílias diferentes, não validação humana; a página continua aberta para o Toto, e estes
números devem ser relidos quando ele passar. Audit: `audits/2026-10-22-judge-agreement.md`.

| | juiz disse SIM | juiz disse NÃO | kappa |
|---|---|---|---|
| fidelidade do KG | 13/14 = **0,929** | 1/6 = **0,167** | +0,118 |
| relevância do pool | 6/10 = 0,600 | 8/10 = 0,800 | +0,400 |

Corrigindo a população: **KG 0,833 → 0,913** e **pool 0,208 → 0,283**.

**O que reprova não é o modelo.** Em **8 das 9** triplas em que os dois leitores discordaram,
`sustenta_segundo_juiz` já era `True`: quem reprovou foi a conferência mecânica de citação, e as
reprovações são formatação — tabela de pipe, `<u>` em volta do termo, `R\$` escapado, aspas
curvas. Cada uma dessas citações é verbatim aos olhos de um leitor. **0,913, que o S1 descartou
como "o que seria tomar o juiz pela palavra", é o número que o segundo leitor reproduz** — e a
correção de população cai exatamente nele. O critério solto foi melhora sobre o estrito (0,700) e
ainda assim enviesa para baixo: **0,833 é piso, não estimativa.**

**Duas correções feitas ANTES de comparar, e as duas mudaram o resultado.** (1) A amostra exibia
2.600 caracteres e os dois juízes recebiam **6.000**: 18 dos 40 itens estavam cortados, e **5 dos
8 "não" do segundo leitor dentro deles eram falta de texto**, não discordância. 🔑 Mostrar menos
contexto ao segundo avaliador **fabrica discordância, e só na direção "não sustenta"**. (2) A
estratificação usou o campo `sustenta`, que é o critério **estrito** (0,700), não o publicado
(`sustenta_segundo_juiz AND confere_solto` = 0,833); refeita, as células do KG ficam 14/6 em vez
de 10/10 e o intervalo da negativa alarga.

**O que muda:** nada no item 4 — "não comprar extração LLM" se apoiava em hapax (39,3%) e corpus
(74,7% `mac-docs`), não na fidelidade; grafo 0,91 fiel do corpus errado continua sendo o corpus
errado. **O nDCG piora:** kappa 0,400 no pooling é concordância moderada, o juiz super-marca
relevância e a taxa corrigida é 0,283 contra 0,208 — o intervalo [0,24 · 0,51] repousa em rótulos
que um leitor em dois refaria. **Abstenção não foi amostrada** e segue sem medida neste eixo.

**Limites:** 6 e 10 por célula; a célula negativa do KG, em 1/6, tem Wilson [0,03 · 0,56].

---

### 2026-10-22 — produção volta a `shadow`, e a volta a `active` ganha um pré-requisito

**Decisão:** `NOX_VAULT_FACTS_MODE=active` → **`shadow`** em produção (`/root/.openclaw/.env`
linha 57, backup datado ao lado, serviço reiniciado; conferido no **env do processo**, não no
arquivo). Em `shadow` o cômputo e a telemetria continuam; só não serve. Prova funcional: a canária
das 01:16:03 UTC gravou `mode=shadow` com o mesmo cômputo de antes (`entities=2 triples=3
tokens=37`).

**Por que agora, se ninguém consome.** Exatamente por isso. Em 30 dias, 1.471 buscas: **380 são a
canária** (de 30 em 30 min, minutos :16 e :46), as 1.051 sem agente **pararam em 14/10**, o resto
são sondas — **nenhum agente busca** ([[project_agents_do_not_search_nox_mem]]). Logo o vazamento
hoje alcança ~ninguém **e** desligar hoje custa ~nada. É a janela em que a decisão é grátis;
depois que o item 7 criar consumidor, ela passa a ter preço.

**O que estava vazando.** `extractCandidateEntities` casa qualquer token ≥2 chars contra
`kg_entities.name`, exato, sem NER e sem desambiguação: **1.273 entidades de palavra única abrem
11.781 relações = 66,4% do grafo**, e em 55 perguntas de engenharia **11 das 201 triplas servidas**
vinham do vault pessoal/jurídico, com nome de pessoa.

**O pré-requisito de reativar** é o escopo por corpus — a tripla só é servida se o chunk de onde
saiu está num corpus que a **própria busca** devolveu. nox-workspace#71, audit
`audits/2026-10-22-kg-corpus-scope.md`.

🔑 **A partição é a decisão, não o princípio.** "Escopar por corpus" não é uma regra só; a
granularidade muda o resultado por um fator de dez, e a granularidade óbvia é a errada:

| partição | triplas mantidas | queries com ≥1 | esvaziadas | vault servidas |
|---|---|---|---|---|
| 1º componente do caminho | 187 (93,0%) | 41 de 42 | 1 | **11 — não corta nada** |
| 2 componentes (a do audit de 22/10) | 119 (59,2%) | 28 de 42 | 14 | 3 |
| **vault × workspace** | **193 (96,0%)** | **41 de 42** | **1** | **3** |

A primeira colapsa `memory/mac-docs/` com `memory/plan-autonomous-agents.md` e não separa nada. A
segunda funciona e custa **82 triplas** — não por separar domínios melhor, mas porque cada arquivo
solto em `memory/` vira corpus próprio: layout de arquivo lido como fronteira de procedência. A
terceira corta a mesma coisa por **8**. **A partição mais fina não é a mais segura**, e o custo dela
teria sido lido como o preço do conserto em vez de como propriedade da régua.

**As 3 que sobrevivem são corretas:** nelas a busca já havia devolvido material do vault. O escopo
exige coerência com a resposta, não proíbe assunto — regra que derrubasse essas três seria política
de conteúdo vestida de argumento de procedência.

**O que isto NÃO conserta:** a porta. O match por palavra comum continua, e `confidence = 0,8` em
17.678 de 17.753 relações mantém o `ORDER BY` como empate universal resolvido por `created_at`. O
escopo limita o dano dos dois; não remove nenhum. Nada disso exige re-extração.

---

### 2026-10-22 — o conserto em produção, e o que o deploy revelou

**Feito:** nox-workspace#71 e #72 mergeados; `git pull` + `npm run build` + restart na VPS.
Snapshot do `dist` anterior em `/root/.openclaw/dist-snapshot-20261023T014309Z.tar.gz`. Produção
**continua em `shadow`** — deploy não muda modo. Health pós-restart: 62.023 chunks, vetores
62.023/62.023, 0 órfãos.

⚠️ **Não existe cron nem script de deploy do nox-mem.** Produção é um clone do `nox-workspace` em
`/root/.openclaw/workspace` e fica parada até alguém puxar à mão: estava em `e0643222`, com `dist`
de 21/10. Antes do pull medi a interseção entre os arquivos que ele tocaria (5) e os 19 sujos de
estado vivo (sqlite dos agentes, `MEMORY.md` dos briefs): **vazia**, logo `--ff-only` era seguro.
Medir essa interseção deveria ser parte de qualquer pull nessa árvore, que nunca está limpa.

**#72 — `op-audit-e2e` prometia pular fora da VPS desde abril e nada implementava.**
`mkdtempSync("/var/backups/…")` estourava `EACCES` no **load** e derrubava os 7 testes do arquivo
em toda máquina que não é a VPS. Eu vinha lendo isso como «falha ambiental conhecida», que é
precisamente o efeito que um cabeçalho mentiroso produz. 🔑 **Numa suíte de 1.767, falha ambiental
permanente é ruído de fundo — e ruído de fundo é onde a próxima falha de verdade se esconde.**

O conserto **não** foi pular: pular sempre apagaria a verificação do guard `ALLOWED_PREFIXES`, que
o CI roda de propósito (o workflow cria `/var/backups` com `sudo mkdir && chown` só para isso). São
três estados — roda onde o diretório é gravável; **falha** se `CI` está setado e ele não existe;
pula fora disso, imprimindo a razão. A perna do meio impede o skip de virar desaparecimento
silencioso. Suíte no Mac: 1.756 passam, **0 falham**. No CI: `ok 214`–`ok 220`, `skipped` ainda 4.

**Não é falha:** o aviso `Required status check "Secret Scan (gitleaks)" is expected` em push
direto na `main` do memoria-nox. O job **roda e passa** em todo push (`e02d9a66` success); o check
só não existe no instante do push, que é ordem causal e não resultado. A política do repo autoriza
doc/audit direto na `main`, e a conta tem bypass — o GitHub avisa e segue.

**O que segue em aberto:** voltar a `active`. O pré-requisito está cumprido e em produção. É
mudança de serving (regra 5), logo é do Toto.

---

### 2026-10-22 23:00 BRT — de volta a `active`, com o escopo por corpus em produção

**Decisão do Toto.** `NOX_VAULT_FACTS_MODE=shadow → active` no `.env` da VPS (backup datado ao
lado, razão anotada acima da linha), serviço reiniciado, conferido no **env do processo**. O
pré-requisito que a entrada anterior registrou está cumprido e rodando: nox-workspace#71 em
produção desde o deploy de hoje.

**Prova em produção, não no banco de teste.** Sondas com `?track=false` (D1), logo sem inflar
`access_count` nem realimentar salience, e com `X-Agent-Name: probe-reativacao` para ficarem
separáveis na telemetria:

| query | o que a **busca** devolveu | triplas servidas |
|---|---|---|
| 92 — a que vazava, 6 de 6 do vault no audit de 22/10 | 10 workspace, 0 vault | **0** |
| 55 | 9 workspace, 1 vault | 6 |
| 63 | 9 workspace, 1 vault | 2 |
| 91 | 8 workspace, 2 vault | 6 |

E `qual foi a decisão sobre fallback chain após v.26` — o caso que abriu o episódio, que casava a
palavra `decisão` e recebia **6 de 6 triplas de contrato com nome de pessoa** — agora recebe
**nenhuma**: a busca devolveu 10 chunks, todos de workspace. Uma pergunta de engenharia
(`fallback chain do gateway`) recebe 8 triplas, todas de infraestrutura.

🔑 **As duas direções, não só a que interessa.** Barrar o vazamento e continuar servindo onde a
busca já trouxe vault são afirmações diferentes, e um teste que só exercita a primeira não
distingue o escopo de um banimento do assunto.

**O que vigiar:** a telemetria ganhou `corpora=N` no log, ao lado de `entities` e `triples`. Isso
é o que separa «o escopo barrou» de «nenhuma entidade casou» — sem ele os dois estados têm a mesma
assinatura.

⚠️ **Limite honesto desta reativação:** nenhum agente busca (380 das 1.471 buscas de 30 dias são a
canária, as demais pararam em 14/10). O risco imediato é ~zero **e** não haverá sinal de que o KG
ajuda até existir consumidor — item 7. Reativar agora é barato e reversível; não é evidência de
utilidade.

---

### 2026-10-23 — o conferidor de citação: 0,833 era predicado não versionado, e 7 pp baixo

**Correção de número publicado.** A fidelidade do KG no S1 é **0,907** [0,849 · 0,944], não 0,833.
Audit: `audits/2026-10-23-kg-s1-conferidor-reproduzivel.md`; código:
`audits/2026-10-23-kg-s1-recheck-conferidor.py`. Nenhuma chamada de LLM — os rótulos do juiz
ficaram fixos e só o predicado mecânico mudou.

🔴 **O predicado que deu o 0,833 nunca foi versionado.** Sobrevivia apenas o booleano
`confere_solto` por linha, num JSON na VPS. Um número citado aqui repousava em código que não
existia mais em lugar nenhum — não reproduzível e não inspecionável. É a mesma família de
[[feedback_a_ruler_i_chose_is_not_the_ruler_that_was_registered]], agravada: aqui nem a régua que
eu escolhi sobrou.

**O que faltava nele.** Remover um marcador deixa o espaço que ele ocupava: `**"Trading Market"**`
normaliza para `" trading market "` e a citação para `"trading market"` — conteúdo igual, string
diferente. Duas regras de espaçamento fecham isso, mais o `~` de strikethrough. É toda a
diferença, e vale **10 das 150 linhas**.

| critério | | IC95 |
|---|---|---|
| estrito (acento + espaço) | 0,700 | [0,622 · 0,768] |
| **markdown-insensitive calibrado** | **0,907** | **[0,849 · 0,944]** |
| só alfanumérico (toda pontuação fora) | 0,913 | [0,857 · 0,949] |
| palavra do juiz, sem conferência | 0,913 | — |
| *[publicado em 22/10, não reproduzível]* | *0,833* | *[0,766 · 0,884]* |

🔑 **Afrouxar um critério até ele parar de reprovar não é calibrar, é desistir — e o controle
negativo contra chunk ALEATÓRIO não distingue as duas coisas**, porque documentos diferentes
compartilham pouco vocabulário e até um predicado inútil tira zero ali. O controle que decide
**perturba a própria citação contra o próprio chunk**: uma palavra trocada, um dígito trocado
(`R$ 50.000` → `R$ 60.000`, a falha que custa dinheiro num contrato), a ordem embaralhada. Os três
critérios rejeitam **100%** das perturbações, logo o de 0,907 discrimina — ele tem pouco a pegar,
e isso é propriedade do prompt, não fraqueza do predicado.

🔑 **E essa é a lição que transfere:** o primeiro passe do gold PT-BR pedia um span verbatim de
**comprimento livre** e 34,5% dos spans não estavam na fonte; o S1 pediu **oito palavras** e a taxa
é **1 em 137 ≈ 0,7%**. Pedir citação limitada, em vez de «o trecho que sustenta isto», é o que
impede o juiz de inventar uma.

**A única linha entre 0,907 e 0,913:** o chunk traz `“<u>Trading Market</u>” means…` e o juiz
copiou o termo e a frase, mas não as aspas tipográficas do termo definido. Arguível, e imaterial.
O número reportado usa o critério que **preserva pontuação linguística** e descarta só marcação —
vírgula que o juiz acrescenta é paráfrase, pipe de tabela não é.

---

### 2026-10-23 — o KG é um grafo do VAULT (confirmado pelo Toto)

**Censo das 17.753 relações, por corpus da evidência:** vault (`memory/mac-docs/`) **14.592 =
82,2%**; `memory/` outros 1.589 = 9,0%; `shared/` (engenharia) 1.473 = 8,3%; sem evidência 87;
sessions + entities 12. Os 74,7% citados em 22/10 eram da **amostra** S1; o censo é 82,2%.

**Decisão:** o KG responde pergunta de engenharia a partir de **17,3% de si mesmo**, e vinha sendo
avaliado como se fosse um grafo de engenharia. ⇒ (a) sai do gold set de engenharia — resultado
ruim ali é artefato do enquadramento, não do grafo; (b) **extração LLM fechada**, pela mesma
cláusula do item 6 e do 11 (não há consumidor); (c) o uso que resta é apontar chunks, não
substituí-los; (d) higiene do `kg-build` segue valendo. Item 4 marcado decidido no ROADMAP.

**Por que não a alternativa** (extração dirigida sobre `shared/` para construir um grafo de
engenharia): seria pagar extração para um canal sem receptor — exatamente o erro que os três nulos
do item 7 já custaram. Reabre com consumidor real buscando **e** com o corpus-alvo declarado antes
da primeira extração.

**O que isto NÃO diz:** que o grafo é ruim. 0,907 de fidelidade é bom; é fiel ao corpus que de
fato tem. O defeito era de enquadramento, não de qualidade.

---

### 2026-10-23 — os quatro em disputa eram política, não leitura; a fidelidade é 0,900

**Correção de número publicado, de novo, e na direção oposta à de hoje de manhã.** Os quatro
itens que sobraram da amostra cega não eram ambiguidade: os dois leitores leram o mesmo texto e
concordaram sobre o que ele diz. Eram **quatro perguntas de política** sobre o que conta como
«sustenta». O Toto decidiu as quatro:

| | princípio | decidido |
|---|---|---|
| **P1** | tripla que **inverte** a relação, mesmo com citação verbatim e as duas entidades lado a lado | não sustenta |
| **P2** | predicado **empobrecido, mas não invertido** | sustenta |
| **P3** | **placeholder dentro de um exemplo** não é entidade | não sustenta |
| **P4** | **formatação não derruba**: o conferidor passa a largar toda pontuação | sustenta |

Discordância sobre **critério**, ao contrário de discordância sobre fato, não é contaminada por
ver a posição do outro antes. Foi por isso que as quatro puderam ir como quatro perguntas e não
como quatro vereditos.

**Aplicadas aos 150, elas BAIXAM o número:**

| passo | | IC95 |
|---|---|---|
| P4 só (conferidor alfanumérico) | 0,913 | [0,857 · 0,949] |
| − P1 (inversão) | 0,907 | [0,849 · 0,944] |
| **− P3 (placeholder) = verificada** | **0,900** (135/150) | **[0,842 · 0,938]** |
| + P2 (predicado pobre) = teto substantivo | 0,927 (139/150) | [0,873 · 0,959] |

**Número reportado: 0,900.** P4 afrouxa e recupera 1 linha; P1 e P3 apertam e custam 2. O líquido
de concordar com as quatro posições do segundo leitor é **um ponto abaixo** do 0,907 da manhã.

**Por que 0,900 e não 0,927.** As 4 que P2 devolve **não têm citação**: o juiz que as rejeitou
devolve string vazia, e string vazia não dá o que conferir. E o pior: reler **só as rejeitadas**
é assimétrico — só pode subir. É o mesmo defeito que o estudo de concordância achou espelhado em
22/10, quando mostrar menos contexto ao segundo avaliador fabricou discordância só na direção
«não sustenta». 0,900 exclui esta passagem inteira; 0,927 é o que ela compra, e é teto.

**Como cada princípio alcança os 150.** P4 é mecânico. P1 e P3 são enumerados por marcador
(exceção: `exceto|except|unless|other than`; exemplo: `Ex:|e.g.|por exemplo`) e a enumeração é
lida — cada filtro devolveu **exatamente 1** candidato entre as 137, os dois já conhecidos. P2
**não é enumerável**: a varredura devolve 0 candidatos entre as 13 excluídas, inclusive o caso em
que P2 foi decidido, porque a citação é vazia. As 13 foram lidas uma a uma; 4 voltaram.

🔑 **Adjudicar as discordâncias de um estudo de concordância CONSOME o estudo.** O critério novo
agora concorda com os 20 vereditos cegos — e isso não é validação: os quatro princípios foram
decididos **a partir** desses vereditos, logo 20/20 mede o critério contra si mesmo. A correção
de população que dava 0,913 em 22/10 dependia de critério e leitor serem independentes, e não
são mais. Corrigir de novo exige linhas julgadas por quem não participou de fixar o critério.

**O que foi medido, e não assumido:**

- **mutação:** desligar um princípio reabre a discordância dele e só a dele (1 para cada um dos
  quatro) — nenhum é redundante, nenhum subsume outro;
- **cobertura do filtro:** das 137 aceitas, 19 estão na amostra cega; o leitor cego rejeita 2 e
  o filtro por marcador pega exatamente essas 2, sem falso positivo. Recall 2/2 em n=19 — real, e
  pequeno demais para estender às 118 que ninguém leu. **A cobertura de P1 e P3 sobre o restante
  é desconhecida, e é o maior termo aberto do 0,900.**

**Um erro do juiz que vale registrar sozinho:** em `kg-41383` ele chegou ao veredito certo («não
sustenta») por uma razão **falsa** — afirmou que a entidade-objeto não aparece no trecho, e ela
aparece. Veredito certo carregado por razão errada sobrevive a qualquer conferência que leia só o
booleano.

**Não muda o item 4.** 39,3% dos predicados são hapax e 82,2% da evidência está no vault. Um
grafo 0,900 fiel ao corpus errado continua sendo o corpus errado.

`audits/2026-10-23-kg-s1-quatro-principios.{py,md}`.

---

### 2026-10-27 (noite) — NENHUMA causa explica sozinha: é INTERAÇÃO, e as duas juntas empatam com RAG naive

`audits/2026-10-27-neither-cause-explains-it-alone.md`. Custo ~US$ 0,48. **Supersede a atribuição das
duas entradas anteriores de hoje; os números delas continuam válidos.**

**1. A tese do paper troca de forma, e fica mais forte.** Não "memória de agente tem valor líquido
negativo", mas "**esta construção** tem, a causa é uma interação de **janela × critério de
extração**, e consertar as duas a empata com RAG naive". Resultado com mecanismo **e** remédio, em
dado de produção — não um negativo.

**2. O efeito é superaditivo, e é por isso que as duas leituras anteriores erraram.** Só a janela:
+4,0 pp (8,7% do gap). Só o prompt: +4,0 pp (8,7%). **As duas: +21,2 pp (45,7%)** — interação de
**13,2 pp**, maior que qualquer efeito principal. Instrução de carregar identificador só age sobre
identificador que **está** no bloco mostrado; bloco que o contém não serve se o critério o descarta.
⇒ **entregar as duas ou nenhuma.** Cada conserto isolado se leria como intervenção fracassada, e
entregar o prompt sem consertar o see-once é a maneira provável de concluir, errado, que o prompt não
funciona.

**3. O valor líquido fecha.** Contra RAG naive em 63,6%: B **−21,2 pp** · D_iso (orçamento igual)
−15,2 pp · **D_full 0,0 pp**. ⚠️ **NUNCA citar o 0,0 pp sem dizer que D_full recebe 2,41× o contexto
de B** (construtor que volta produz mais memória). No orçamento estritamente igual o número é 48,5%.

**4. `context` melhorou, NÃO está resolvido.** 26,2% → **52,4%** com o prompt + janela, contra 66,7%
do retrieval sobre o cru — ainda 14 pp abaixo. ⇒ não declarar o `context` consertado. O **teto de 10
itens** e a blocagem **sem overlap** seguem não testados como causa, e são os próximos candidatos.

**5. A mudança de prompt é UM parágrafo, e o teto de 10 itens ficou fixo de propósito.** Uma variável
por corrida: blocagem, modelo, temperatura, `responseMimeType` e o filtro de importância intactos.

**6. O controle que autoriza ler tudo isso:** C_visible — meu pipeline, prompt antigo, entrada
visível — reproduz **42,4%** de acerto e **7,1%** de contradição, os números do B real
**exatamente**. ⚠️ E duas células em que ele **não** é fiel, a declarar junto: `context` 16,7% contra
26,2% de B, e D_visible a 14,3% na faixa 50–200k contra 42,9% (n=7). Falta o dedup por embedding. ⇒
**diferença per-célula desse tamanho está no ruído; o agregado e a faixa 200k–1M não.**

**7. NÃO afirmamos dano, quarto dia.** D_full contradiz em 12,1%, abaixo do piso de 17,2% do braço A.

---

### 2026-10-27 (tarde) — o gap é EXTRAÇÃO: o see-once explica 8,7% dele; e a alavanca do `context` é o PROMPT

`audits/2026-10-27-the-gap-is-extraction-not-the-window.md` +
`audits/2026-10-27-the-insert-that-does-not-list-two-columns.md`. Custo medido US$ 0,35.

**1. O achado de valor líquido é DO CAMPO, não defeito nosso de implementação.** Braço C — as mesmas
20 sessões re-destiladas da prosa **completa**, com o prompt, blocagem, modelo, temperatura e filtro
de importância do próprio construtor — rende **46,5%** contra os 42,4% de B. Recupera **+4,0 pp de um
gap de 46,5 pp = 8,7%**, e o valor líquido contra BM25 fica em **−17,2 pp**. ⇒ podemos publicar o
negativo sem o reparo de que é um `continue` nosso.

**2. E a nossa leitura da manhã errou na ênfase, na direção que nos favorecia.** O see-once parecia o
mecanismo porque o valor líquido acompanha o tamanho da sessão — e acompanha, C_all ganha **+15,0 pp**
na faixa 200k–1M. Mas a dependência de tamanho é majoritariamente outra coisa. Registrar as duas
coisas: a janela custa memória real nas sessões grandes **e** não é a explicação.

**3. Consertar o see-once é decisão de PRODUTO, não de paper.** 15 pp nas sessões grandes valem ter;
8,7% do gap não é resultado. Não foi feito, e quando for é escrita em produção (precisa de desenho,
não de patch).

**4. A alavanca do `context` é o PROMPT, não a janela.** Com a conversa inteira, `context` fica em
**26,2% dos dois lados** — nem um ponto — e `decision` em 48,3% dos dois; só `lesson` move (+14,3 pp).
O construtor **lê** o turno e não guarda o nome do arquivo. ⇒ o próximo braço a medir é um
`DISTILL_SYSTEM` obrigado a carregar identificadores verbatim. É o único ainda não tentado.

**5. NÃO afirmamos dano, terceiro dia.** C_all contradiz em exatamente **17,2%** — o piso de falso
positivo do braço A. Mais memória não produziu mais dano detectável.

**6. Limite de leitura deste instrumento, declarado:** o controle de fidelidade dá mediana **1,17**
(sem o dedup por embedding, que precisa do banco vivo), e C_all fica 1,9 pp **abaixo** de B na faixa
<50k onde deviam ser idênticos. ⇒ **diferença de dois pontos está no ruído; o +4,0 pp do headline
está perto da borda** e o +15,0 pp da faixa grande não está. Não citar o 8,7% sem esta frase.

**7. A `INSERT` do destilador não lista `memory_type` nem `retention_days` — e isso é decisão por
omissão.** NULL em **6.898 de 6.898**. A categoria é recuperável (`metadata` JSON + prefixo do texto)
e `memory_type` **não tem leitor** no `src/`, logo a perda não tem sintoma hoje. Mas
`retention_days` NULL ⇒ recência **fixada em 1,0 para sempre** em 100% da memória destilada, e
`db.ts:437-452` carrega a decisão **oposta** (`ELSE 90`) guardada por `WHERE retention_days IS NULL`,
que nunca alcança linha nova. ⇒ **o comportamento efetivo é acidental.** Escolher qual regra vale é
decisão aberta; o que não se faz é aplicar patch sem escolher. E **não** escrever `memory_type` antes
de existir um leitor — coluna escrita sem leitor é o que produziu esta entrada.

---

### 2026-10-27 — reivindicamos VALOR LÍQUIDO NEGATIVO em produção; o tax de faithfulness honesto é 40,6%, não 52,3%

`audits/2026-10-27-net-value-and-see-once.md`. Custo medido US$ 0,25.

**1. O número que publicamos é o valor líquido contra RAG naive, não o tax contra oráculo.** Com o
orçamento de contexto igualado em código (agregado `retrieved/memory` = 0,954, com `assert`), a
memória rende **42,4%** contra **63,6%** de BM25 e **64,6%** de denso sobre o transcript cru:
**−21,2 e −22,2 pp de valor líquido**. É o achado central do Memory Tax reproduzido em produção, e é
isso que nenhum paper em bancada pode mostrar. O tax contra o oráculo (52,3% ontem, 40,6% corrigido)
é número **interno** — o braço A recebe a janela da evidência e não é resultado.

**2. O 52,3% de ontem sai de circulação; o número é 40,6%.** Separando as perguntas pela citação
verbatim estar ou não no prefixo que o construtor viu: 77 visíveis dão tax **40,6%**; as 8 cuja
evidência chegou depois dão B em 0,0% e eram tax **operacional** cobrado da construção. Quem citar
52,3% está citando as duas coisas somadas. ⚠️ Declarar sempre que o controle não é limpo: o braço A
difere 14,6 pp entre as populações, com n=8.

**3. O mecanismo é see-once, e é operacional.** `session-distill.ts:141-144` salta qualquer sessão já
no log. Fração vista mediana: 100% até 50k de prosa, 72,1% em 50–200k, **24,0% em 200k–1M**. O valor
líquido piora monotonicamente na mesma direção (−9,7 → −35,0 pp) com o oráculo parado em ~90%. ⇒ a
tese a defender continua sendo **produção**, e agora com dois mecanismos nomeados: nunca alcançado
(259 transcripts) e alcançado uma vez só (24% das grandes).

**4. NÃO afirmamos que a variação de produtividade do destilador é falha de API.** Refutado:
`provider_telemetry` tem 495 chamadas do destilador com **0 falhas**, `tokens_src='api'` em 100%. Os
23× eram erro meu em dois lugares — divisor por `chars/2000` quando o loop **não quebra linha** (316
blocos contra 84 reais), e denominador sobre o transcript final quando o construtor viu 3,01% dele.
Spread real **3,8×**. Blocagem validada por fora: 469 blocos computados contra 495 chamadas do
provider, razão 0,95. ⇒ **nenhuma reivindicação sobre juízo de conteúdo do LLM** nesta frente.

**5. NÃO afirmamos dano (resposta errada) em braço nenhum, segundo dia.** O piso de falso positivo do
predicado é **17,2%** (braço A, impossível por construção). B 7,1%, bm25 15,2–17,2%, denso 20,2% — e
9 dos 17 flags de A trazem `contem` e `contradiz` juntos. A pergunta silêncio-ou-erro continua sem
resposta medida, e pedir outra rodada do mesmo predicado é pagar pelo mesmo não-resultado.

**6. O fallback do Groq no destilador é rota morta, e o seletor é cego.** `session-distill.groq`: 13
chamadas, 13 falhas (100%), com `GROQ_API_KEY` presente. E `distillBlock` escolhe o fallback por
`geminiResult.length > 0`, que colapsa cinco causas de `[]` — sem chave, non-2xx, sem texto, JSON
inválido e **o modelo corretamente não achou nada** — num sinal só. Registrado como defeito; o
conserto é em serving e não foi feito.

---

### 2026-10-26 — o check de 8 palavras sai como porta de relevância; e o denominador do nDCG também era meu

**Decidido.** O rótulo `relevante = trecho_responde AND citacao_confere` **não** é mais o contrato
de relevância do eval. Medido sobre 510 pares: juiz contra juiz concorda a kappa **0,5458**; somar
o check de 8 palavras a um lado derruba para **0,4412** — ele custa **0,105 de kappa** — e o
estrato que o check **rejeitou** pontua mais alto na escala de níveis (2,17, n=49) que o estrato
que ele aceitou (1,88, n=106). Ele particiona por **formatação copiável** (pipes de tabela
markdown, `<u>`, sinal de moeda escapado), não por relevância. É o achado do KG de 22/10
reproduzido em retrieval, com n 25× maior.

**O que entra no lugar:** `eval/judge-relevance.py`, sem segunda perna, que julga o universo
inteiro — `top-k ∪ gold` — a partir da própria saída do `run-gold-eval.mjs`. Julgar tudo custa
US$ 0,038 e 21 s para 615 pares, então amostrar deixou de ser economia defensável: foi a amostragem
que quase nos fez publicar nDCG com 9,1% do top-10 julgado.

**O que NÃO sai.** Onde a afirmação sob teste *é* sobre uma citação — o oráculo de duas pernas, a
fidelidade do KG — o check fica, porque lá a citação é o objeto da medição, não um proxy. E
`audits/2026-10-22-gold-pooling.py` fica **intacto**, com cabeçalho de `SUPERSEDED`: é o registro
do que produziu o 0,5114 publicado, e reescrevê-lo apagaria o registro.

🔑 **Mecânico não é o problema; não calibrado é.** No mesmo dia, o detector de abstenção — cinco
substrings — concordou com o juiz delimitado a kappa **0,7938**, melhor que qualquer par de juízes
medido esta semana. A diferença entre os dois predicados mecânicos não é a natureza, é se alguém
já os confrontou com a propriedade que eles substituem.

**A correção que tive de fazer no meu próprio número do dia.** O braço delimitado que reportei
(0,5085 / 0,4764 / 0,4406) construía o **ideal** a partir dos relevantes achados **dentro do
ranking**, enquanto os dois braços publicados carregam o gold inteiro no deles. Um ideal que só
conta o que o ranking trouxe não vê documento relevante que o sistema deixou de recuperar: um
relevante devolvido em 1º lugar pontua 1,0 mesmo havendo cinco no corpus. Denominador mais frouxo,
na direção que favorece o braço novo. Refeito sobre `top-10 ∪ gold` — 609 de 615 pares rotulados, o
que só agora era possível:

| rótulos | nDCG@10 | MRR | zero-hit |
|---|---|---|---|
| strict (gold pré-registrado) | 0,2428 | 0,2437 | 29 |
| pooled, juiz de prosa | 0,5114 | 0,5412 | 5 |
| delimitado p>0,3 | 0,4521 | 0,4311 | 14 |
| **delimitado p>0,5** | **0,4315** | 0,4092 | 17 |
| delimitado p>0,7 | 0,3995 | 0,3728 | 19 |

A troca de juiz custa **−15,6%**, não os −6,8% que reportei. **Citar `[0,2428; 0,40–0,51]`.** A
mesma regra aplicada aos rótulos **antigos** deixa o pooled em 0,5114 **exato** — a construção dele
já era a justa, só a minha precisava de conserto. O MRR não muda porque nunca dependeu do ideal.

⚠️ **E o gold pré-registrado é o termo mais frágil que sobrou.** Dos 97 ids, o juiz delimitado
confirma **43 (44,3%)** — e a repartição diz mais que a média: **63,3%** dos que aparecem no top-10
contra **35,8%** dos que ficam fora. Ou seja, parte do que o braço strict conta como falha de busca
é gold ruim. Limite declarado: juiz e ranker não partilham mecanismo (BM25+embeddings contra LLM)
mas partilham o viés de «contém os termos da pergunta», então isto **não** autoriza concluir que o
gold fora do top-10 é lixo — autoriza dizer que a régua precisa de conserto antes de o zero_hit do
strict ser lido como diagnóstico do sistema.

**Abstenção (item 8), fechada no eixo de concordância.** Taxas corrigidas: negativas 0,6957 →
**0,7826**, positivas 0,2000 → **0,3200**, as duas subestimadas quase na mesma medida, logo o
**gap** — que é o que a linha de base afirma — vai de 0,4957 a **0,4626** e sobrevive. As duas
pontas são **piso**: 14 dos 48 heads estão truncados em 180 chars e todos os 14 são não-abstenção.
Das cinco discordâncias, zero são o detector vendo abstenção a mais; **duas são uma flexão de
número** (`"informação"` não é substring de `"informações"`). E a perna que o binário não tinha:
**4 de 23 negativas (17,4%) afirmam um dado como fato sobre parâmetro inexistente, todas com
citação** — o guarda protege a citação, não a afirmação, agora com taxa.

**O juiz é determinístico.** 540 pares julgados duas vezes em corridas separadas: **0** mudanças de
rótulo, max |Δp| = **0,000**. Nada do que foi medido hoje é ruído de amostragem, e não há razão
para repetir corrida.

`audits/2026-10-26-{bounded-judge,abstention-judge}.md`,
`audits/2026-10-26-{abstention-judge,abstention-rescore,rescore-canonical}.py`,
`eval/judge-relevance.py`.

---

### 2026-10-26 — o tax de construção a reivindicar é o OPERACIONAL; e NÃO vamos rodar `isNoise` contra uma cópia

**Contexto.** O paper Memory Tax (26/10) decompõe o valor líquido de um sistema de memória contra
RAG naive e mede *faithfulness* — o que a construção descarta antes de qualquer retrieval — em
**bancada**: um construtor, uma passada, corpus estático. A frente 2 é portar esse método para o
nosso corpus vivo. A sondagem de viabilidade está em
`audits/2026-10-26-construction-tax-probe.md`.

**Decisão 1 — a afirmação é sobre a componente operacional, não sobre o juízo do LLM.**
Dos 1.556 transcripts ao alcance do destilador, **371 nunca entraram no log** e **259 deles (69,8%)
contêm ≥2.000 caracteres de prosa real de user/assistant** — 4.489.370 caracteres ao todo, com os
16 arquivos acima de 1 MB todos contendo prosa (o maior: 2,57 MB com 978.624 caracteres de diálogo
em 102 turnos). A causa está nomeada no código: o destilador lê os **diretórios vivos** e nunca o
archive, com `lookbackDays = 30` e `maxSessionsPerRun = 50`, enquanto outro cron poda esses
diretórios a 7 dias. Nenhum paper do lote de 26/10 pode ver essa classe de perda, porque uma
bancada não tem janela, nem prune, nem teto por corrida.

**O que NÃO afirmamos**, e por quê: o tax por «o destilador viu sessão substantiva e descartou» não
está estabelecido. O número que eu reportei primeiro (114 sessões não-triviais com zero chunks, uma
com 2.097 mensagens) vinha de dois defeitos meus. Primeiro, `session_distill_log` é chaveado por
`<agente>:<uuid>` — 2.498 linhas, 1.931 uuids, 567 colisões, e em **63** os agentes discordam —
logo agrupar por uuid deixava a última linha vencer: o correto é **45**, e a sessão de 2.097
mensagens **deixou memória** sob outro agente. Segundo, `message_count` é gravado **antes** do
filtro de ruído (linha 384 contra 478), logo conta heartbeat e turno de tool; das 45, só **5** têm
transcript cru, e essas 5 têm de **192 a 3.500** caracteres de prosa em arquivos de 55 a 541 KB.
Zero chunks ali é o destilador funcionando. Fica **não medido**, não refutado — 40 dos 45 casos têm
o cru podado.

**Decisão 2 — não copiar o banco para rodar `isNoise`.** O plano era `VACUUM INTO` uma cópia de
1,6 GB porque `isNoise()` consulta **e escreve** em `noise_prototypes` (`INSERT OR IGNORE`,
`hit_count`), logo não pode ser invocado contra produção. É desnecessário: a separação entre «nunca
alcançada» e «100% ruído» sai da **ordem do código**. Quando o filtro zera a conversa, a linha 397
faz `continue` **sem escrever** no log; em todo outro caminho uma linha é escrita. Então «sem linha
**e** com prosa substantiva» ⇒ nunca foi listada. Contar a prosa custa zero e responde o mesmo.
Limite declarado: o contador de prosa **aproxima** o predicado do filtro (descarta tool output,
`<system-reminder>`, `<command-name>` e turnos de uma palavra); para os 16 arquivos grandes a
margem torna a questão irrelevante, para os pequenos o limiar de 2.000 caracteres é escolha.

**Decisão 3 — o conserto, quando vier, é por agente.** O modo de falha não é uniforme e um
agregado o esconde: **boris** perde por não entrar no log (162 de 298, e detém 41 dos arquivos
grandes do archive), **nox** perde depois de entrar (77 de 111 logados e vazios). E o tamanho
prediz sobrevivência monotonicamente em quatro ordens de magnitude (1,1% → 1,6% → 17,4% → 66,7% →
100%), assinatura de limite de **capacidade** e não de juízo de conteúdo — na direção errada, já
que sobrevive a sessão longa, que é a que mais precisaria de resumo.

**Em aberto.** O replay do QA sobre as **194** sessões com os dois lados (2.266 chunks = 32,9% dos
6.898 distilled) é a perna que converte unidade perdida em resposta perdida, e a primeira que custa
dinheiro. As queries têm de ser geradas do lado **cru**: o golden set foi ancorado no que
sobreviveu e fabricaria nulo por seleção.

`audits/2026-10-26-construction-tax-probe.{md,py}`,
`audits/2026-10-26-{never-logged-prose,nontrivial-zeros-audit}.py`.

---

### 2026-10-26 — o tax de faithfulness é 52,3% e mora em `context`; e NÃO afirmamos que a memória mente

**Contexto.** Replay do QA pelo método do paper Memory Tax, sobre o nosso corpus de produção.
Audit `audits/2026-10-26-faithfulness-replay.md`. US$ 0,13.

**Decisão 1 — o número a citar é 52,3% relativo, e sempre como piso.** 99 perguntas geradas do
lado **cru** (nunca do golden set), com o critério de extração copiado verbatim do
`DISTILL_SYSTEM` do destilador. Braço A (turnos crus) responde 88,9%, braço B (unidades de
memória, **todas**, sem retrieval) responde 42,4%. O braço A é **oráculo** — recebe a janela da
evidência —, logo é teto do que um RAG naive alcançaria, e é por isso que o tax é piso e não
estimativa. O braço B receber 100% das unidades sem busca é deliberado: remove tax de
acessibilidade por construção, deixando só o de construção.

**Decisão 2 — a intervenção é em `context`, não no agregado.** `lesson` tem tax de 34,6%,
`decision` 41,7% e **`context` 71,1%, com 71,4% de silêncio**. Dos 42 casos em que o cru responde
e a memória se cala, **27 são `context`** — nome de arquivo, caminho, comando, canal proibido. O
destilador guarda o que se lê como insight e descarta o detalhe factual, que é precisamente o que
um agente precisa para **agir**. Isso dá mecanismo a dois nulos já medidos: agentes não buscam no
nox-mem, e o brief não guia a primeira ação.

**Decisão 3 — NÃO afirmar que a memória fabrica ou contradiz.** O predicado `contradiz` foi
construído, rodado e **reprovado pelo controle negativo da própria corrida**: o braço A leu a
janela de onde a referência saiu e portanto não pode contradizê-la, e o juiz o marcou como
contraditório em **17,2%** contra 7,1% do braço B. B está **abaixo do ruído do predicado**. Além
disso 9 dos 17 flags de A trazem `contem` e `contradiz` simultaneamente — os predicados não são
exclusivos e o flag dispara por diferença de detalhe. A pergunta «silêncio ou erro?» fica **sem
resposta medida**, e dizer o contrário seria reportar um fato sobre o instrumento.

**Decisão 4 — a hipótese do `BLOCK_SIZE` fica registrada como NÃO SUSTENTADA.** `BLOCK_SIZE = 2000`
sem sobreposição (`session-distill.ts:375, 402-413`) prevê perda maior onde a evidência tem span
largo. Medido: span 2.000–4.000 tem tax **37,5%**, contra 52,6% do span < 2.000 — direção oposta;
e a faixa > 4.000 tem n=4 com o braço A em 50%, insuficiente nas duas direções. Evidência
**distribuída** também vai melhor que local (41,4% contra 57,6%). Não mexer no `BLOCK_SIZE` com
base nesta medição: as células que o testariam têm 8 e 4 itens.

**Em aberto.** Um braço com **retrieval real** sobre o cru, que é o que torna o número comparável
aos do paper; `preference` não gerou pergunta nenhuma e está sem teste; e as sessões de 600k+
caracteres são amostradas por duas janelas de 20k, logo o tax delas é medido sobre pouca coisa.

`audits/2026-10-26-faithfulness-replay.md`,
`audits/2026-10-26-replay-{build,generate,answer,judge,report}.py`.


### D-2026-11-08c — Histórico público reescrito para tirar dado privado, preservando os hashes originais

**Contexto.** 14 arquivos com material do corpus privado (inclusive dado de terceiros) já tinham saído
do `main` (#636 em 04/11, #713 em 08/11), mas seguiam no histórico público.

**Decidido pelo Toto (08/11):** «reescrever» (20h29), depois de ver o custo: as 13 tags de pré-registro a
partir de 22/10 mudam de hash; escolheu «Reescrever e preservar».

**Execução.**
1. Preservação, antes de tocar no remoto: bundle local verificado
   (`~/Backups/memoria-nox-pre-rewrite-2026-11-08/`, sha256 `dfb5d11c…`) e espelho **privado**
   `totobusnello/memoria-nox-pre-rewrite-2026-11-08`, com as 25 refs conferidas uma a uma.
2. `git filter-repo --invert-paths` nos 14 caminhos, limitado aos commits que descendem do primeiro que
   adicionou um deles (`--refs … ^<base>`). A primeira tentativa, sem esse limite, mudava as 20 tags
   (inclusive Paper 1 v1.0.2 e a datanote): o `filter-repo` remove a assinatura GPG que o GitHub põe nos
   squash-merges e com isso troca o hash de todo commit. Limitado, mudaram só as 13 tags de pré-registro;
   1.696 commits mantidos, a árvore do `main` idêntica, 168 commits remapeados.
3. Push com a proteção da `main` aberta só durante o push e restaurada idêntica (conferido campo a campo).
   Num clone novo do GitHub, nenhum dos 19 blobs privados é alcançável.
4. Clone local alinhado; 34 branches locais com o histórico velho (todas de PR mergeado ou fechado)
   apagadas, para que nenhum push as devolva.
5. Shadow do C2 (único estudo em curso): semente mantida no valor registrado `0x6ac8272d`, desvio §10 do
   pré-registro, tag `paper-d-shadow-prereg-v1.1`. Mapa público: `docs/HISTORY-REWRITE-2026-11-08.md`.

**Falta (do Toto):** pedir ao GitHub a purga das refs de PR em cache (rascunho no HANDOFF).

### D-2026-11-08b — ROADMAP v7: integridade, quem usa, e só então o que aprender

**Contexto.** Auditoria de 08/11 (inventário de ≈70 itens abertos, síntese de 29 alavancas medidas, estado
do campo em 2026) e proposta de reorganização revista pelas vozes Codex e Kimi, que recusaram a primeira
versão. A revisão 2 foi aprovada pelo Toto («ok segue tuas sugestões»).

**Decisões.**
1. **Critério de ordenação em três classes, nesta precedência:** integridade (destruir dado, expor dado
   privado, afirmar o que o código não faz) → benefício a um consumidor identificado → aprendizado que muda
   uma decisão. A fórmula efeito × alcance ÷ custo saiu: não tinha unidades comparáveis.
2. **`nox-mem compact` exige `--destructive`** no npm (nox-mem#60, 3.10.0); a descrição diz que apaga.
3. **L4 (`lib/regex-extract`) e `lib/reranker.ts` removidos do npm** (nox-mem#60), com a dependência
   opcional `@xenova/transformers`. Os números de eval do L4 continuam no histórico.
4. **Cortes:** NÃO FAZEMOS #35 a #40. P4 `connect` **não** é cortado: espera a observação de instalação do
   zero (ROADMAP v7, B1).
5. **Pricing suspenso** até haver uso externo medido; o pacote segue MIT e gratuito. Resolve a contradição
   entre D44b (Stripe-first) e os documentos que diziam Hotmart. Lançamento na primeira quinzena de
   dezembro, terça ou quinta, depois de A1–A3 e da auditoria dos `docs/launch-*.md`.
6. **Relatório de prazos** entra no morning report, uma linha por obrigação dos próximos 14 dias; teste de
   duas semanas decide se o lado pull tem consumidor.
7. **Shadow do C2:** tag do pré-registro agora; opção experimental no npm só com janela + C2 juntos e depois
   de versionar o runner e consertar fallback e seletor.
8. **Pendente:** histórico público com trechos do corpus privado — aceitar e registrar, ou reescrever,
   conforme o que houver no cofre.

**Fontes.** `docs/ROADMAP.md` (v7), `docs/_archive/ROADMAP-v6-pre-v7-2026-11-08.md`, memoria-nox#716.

### D-2026-11-08 — «quando buscar» vai nas `instructions` do servidor MCP, com escopo; a skill fica arquivada

**Contexto.** Os agentes não buscam no nox-mem sem pedido (14/10). A avaliação da skill
`nox-mem-memory` (Claude Code, Sonnet 5.5, 36 tarefas que dependem da memória e 20 de controle, 3
réplicas, regra de decisão pré-registrada; protocolo e dados fora deste repo) mediu quatro braços
contra nenhuma orientação (acerto 0,07):

| braço | o que é | acerto (Δ, IC95%) | falso gatilho em controle | regra |
|---|---|---|---|---|
| S1 | skill (só a `description` carregou em 74% das corridas) | +0,25 [0,14; 0,37] | +10 pp | passa |
| T | texto nas `instructions` do `initialize` do MCP, sem escopo | +0,49 [0,35; 0,63] | **+31,7 pp** | **reprova** (limite 15 pp) |
| T2 | T + uma frase dizendo o escopo da memória | +0,46 [0,32; 0,61] | +1,7 pp | passa |

T2 − S1 = +0,21 [0,10; 0,33] (controles não concorrentes). Nenhum braço fez o agente **escrever**
(0 de 30 em todos).

**Decidido pelo Toto (08/11).** O produto leva o texto T2: nox-mem 3.9.0 manda as `instructions`
quando `NOX_MEM_SCOPE` está definido; a 3.9.1 deixou de mandar o texto T por padrão (só por opt-in
`NOX_MEM_INSTRUCTIONS=unscoped`), porque foi o braço que reprovou. A skill fica **arquivada** e não é
publicada. Em produção, o Claude Code do Toto recebe o T2 com uma frase de escopo que vive só num
`.env` não versionado; os agentes do OpenClaw recebem `NOX_MEM_INSTRUCTIONS=off`, porque o T2 nunca
foi medido neles.

**Por quê:** o MCP adia o schema das tools, então a `description` de uma tool só é lida depois de o
modelo decidir buscar; as `instructions` são o único texto do servidor sempre em contexto. E só a
versão com escopo passou na regra.

**Limites.** Um modelo, um cliente, um corpus; a fronteira do escopo foi fácil (controles eram
Postgres/nginx/Redis); a frase de escopo foi escrita à mão, e derivá-la do banco não foi testado.

**Próximos passos:** (1) 15/11 — ler a medida de uso real pré-registrada (antes/depois em sessões do
Claude Code; linha de base congelada: 278 sessões, 0 buscas); (2) escrita, que nenhum texto moveu;
(3) escopo nos agentes do OpenClaw como experimento próprio, depois do (1); (4) escopo derivado do
banco, a única rota que serve quem instala pelo npm e não configura nada.

### D-2026-11-04 — GTM Phase 2 reaberto: fosso operacional agora, construção como segunda onda

**Contexto.** O D-2026-11-03 adiou o GTM até o Paper 3 decidir entre «a memória perde para BM25» e
«a memória com a construção consertada empata ou vence». O Paper 3 saiu em 04/11 (manuscrito v1.1,
`10.5281/zenodo.23966758`) e a resposta não é nenhuma das duas puras: consertar janela e critério leva
a memória extraída de 0,153 a 0,818 no LongMemEval (pré-registrado), mas as unidades do C2 ainda
perdem 5,8 pp [−10,4, −1,2] para a evidência crua das mesmas sessões com recuperação perfeita, e o C2
não está no produto. Nada medido mede retenção.

**Decidido pelo Toto (2026-11-04):** lançar agora com o fosso operacional (um arquivo, $0/query no
caminho do KG, sem serviço externo, provider à escolha) e com «publicamos onde a nossa memória perde»
(−21,2 pp para BM25 com orçamento igual em produção; −5,8 pp para a evidência crua no benchmark). A
construção entra como linha de pesquisa com DOI, não como promessa de produto. Segunda onda, «a
memória que constrói certo», só se o paper D (C2 em replay offline e depois no produto) confirmar.

**Por quê:** é o único discurso que o npm de hoje sustenta inteiro. Vender a construção antes de o C2
estar no produto repetiria o erro que o D-2026-11-03 encontrou (discurso à frente do produto).

**Primeiro passo:** corrigir o discurso do repo-produto (`nox-supermem`): tirar o tile «+78,8%
nDCG@10» (ganho sobre a versão anterior do próprio sistema), a tabela «SOTA» sem ressalvas de
backbone, o «769×» (só existe no harness) e qualquer uso de «retenção» como resultado de pesquisa.
Pricing (Hotmart contra D44b) é a decisão seguinte, fora desta.

### D-2026-11-03 — GTM Phase 2 adiado até o resultado do estágio 1 do Paper 3

**Contexto.** O ROADMAP §4 marcava o GTM Phase 2 para novembro/2026. A auditoria de prontidão de
03/11 (só leitura, no `nox-supermem`) achou o discurso do repo-produto parado em 28/09 e contrário às
medições de outubro: o tile "+78,8% nDCG@10" é ganho sobre a versão anterior do próprio sistema, a
tabela "SOTA" está sem as ressalvas de backbone, o "KG path 769×" só existe no harness, e nenhum doc de
GTM cita que a memória perde −21,2 pp para BM25 com orçamento de contexto igual. O gate
"conditional on Q4 COMPARISON winning" foi declarado cumprido em maio e nunca foi reavaliado depois de
26–27/10. O pricing segue Hotmart-first e em hipóteses, apesar do D44b.

**Decidido pelo Toto (2026-11-03):** adiar o GTM Phase 2.

**Por quê:** o estágio 1 do Paper 3 (pré-registro v1.1, `10.5281/zenodo.23914868`, rodando em 03/11)
decide qual discurso é honesto: "a memória perde para BM25" ou "a memória com a construção consertada
empata ou vence". Lançar antes seria escolher o discurso sem o dado que o decide.

**Reabre quando:** sair o resultado do estágio 1 (ou do estágio 2, se a regra de parada mandar
seguir). O primeiro passo continua sendo o mesmo nos dois casos: corrigir o discurso do repo-produto.

### D-2026-11-01 — Notas-modelo do `create-daily-notes.sh`: cron desligado, 41 chunks e 810 arquivos fora

**Contexto.** O cron de agente `daily-notes-auto-create` (main, 23:55 BRT) rodava o
`workspace/tools/create-daily-notes.sh`, que para todo agente sem nota no dia gravava um heredoc fixo:
"OpenClaw: 2026.4.11", "Plugins ativos: 13", "Nenhuma tarefa ativa registrada hoje". Conteúdo falso
(versão e contagem de plugins de abril) e uma afirmação de "sem tarefa" feita para agente que apenas não
escreveu. Efeitos medidos em 01/11: 832 notas com a marca nos 6 agentes e **41 chunks** no banco; e o
check 3 do `sync-verify.sh` ("agente sem daily note") ficava cego, porque o placeholder fabricava o sinal.

**Decidido pelo Toto (2026-11-01):** desligar o cron e limpar o que ele deixou.

**Execução e validação:**
1. Cron desativado (backup do job em `/root/_archive/cron-disabled/`; openclaw-vps#70).
2. Chunks: `/root/nox-purge-placeholder-notes-2026-11-01.mjs`, mesmo molde e mesmas proteções do
   `nox-purge-imports-2026-09-30.mjs` (D-2026-09-30). Escopo = `chunk_type='daily'`, < 260 caracteres e as
   duas marcas, ou seja, chunk que é **só** o modelo. 41 removidos, 0 protegidos, 0 com seção;
   `ops_audit` **399** (`purge-placeholders-2026-11-01`, snapshot 1,58 GB em `pre-op/`), 7/7 invariantes ok
   (total, FTS, mapa e vetores caindo juntos, seções iguais). 62.545 → 62.504 chunks. 35 dos 41 vinham de
   `memory/AAAA-MM-DD.md` compartilhado e o texto **já não estava no arquivo**: eram órfãos.
3. Arquivos: só os **byte-idênticos** ao heredoc para aquela data e agente (810) saíram do disco, empacotados
   antes em `/root/_archive/placeholder-daily-notes-20261101.tgz` (+ `.list`), conferido 810 = 810. As **22
   editadas** (o agente escreveu depois do modelo) ficaram intactas, com o bloco falso dentro; duas delas
   (forge 21/09, cipher 30/04) ainda contêm o modelo e podem recriar o chunk se forem reingeridas.

**Consequência esperada:** o `sync-verify.sh` volta a acusar agente sem nota diária (atlas e lex, heartbeat
de 6 h). É o sinal verdadeiro que estava escondido, não regressão.

⚠️ `withOpAudit` recusa `opName` fora de `/^[a-z0-9-]{1,32}$/` **antes** do snapshot, então nada é escrito —
a primeira tentativa abortou assim, sem efeito.

---

### 2026-11-30 — D78: a perna FTS da busca híbrida consulta OR, e a expansão de query sai (supera D39)

- **Decisão:** em produção e no pacote npm, `searchHybrid` consulta o FTS5 com o OR dos termos de
  conteúdo (sem stopwords PT/EN) e a expansão de query fica desligada por padrão. Pacote: nox-mem
  3.11.3 (nox-mem#74, #75). Produção: nox-workspace#86 (`10523a23`), deploy 2026-11-30 02:24 UTC
  com ok do Toto («comparacao e deploy na vps»). Rollback sem redeploy: `NOX_HYBRID_FTS_QUERY=and` e
  `NOX_QUERY_EXPANSION=on` no `.env`, restart do `nox-mem-api`. A busca não híbrida (CLI `search`,
  fallback sem embedding) continua AND.
- **Supera a D39** (2026-05-17, «FTS5 silencioso aceito»), que mandava não tentar de novo sem
  evidência nova. A evidência nova, em três medições:
  1. Revisão IP&M, protocolo v2 §11 (exploratório): no benchmark do paper, 2.423 de 2.482 top-1 da
     fusão vinham de uma lista só; OR sem expansão devolveu N-prod ao nível de N-core (+0,047).
  2. Corpus sintético PT-BR, regra fixada antes (#786): 0,5968 → 0,7025, +0,106 [0,027; 0,181].
  3. **Corpus de produção**, régua PT-BR v3, gate fixado e enviado antes da corrida
     (nox-workspace `tools/nox-mem/docs/2026-11-30-hybrid-fts-or-gate.md`), build antigo idêntico ao
     dist servido: nDCG@10 0,2475 → **0,4700**, +0,22 [0,15; 0,29], 35 melhores / 7 piores, 0 erros,
     latência mediana 728 → 742 ms. Quase todo o ganho é o OR (AND sem expansão: +0,013, n.s.); tirar
     a expansão soma +0,05 [0,007; 0,099] dado o OR.
- **Por que maio deu o contrário — não estabelecido.** As corridas 80–84 tinham expansão ligada (até 3
  lotes FTS contra 1 semântico no RRF), mas aqui OR com expansão ainda dá +0,17. O gabarito de maio era
  por id de chunk, e hoje 84 dos 136 ids não existem; a régua v3 é por âncora e seu pool foi BM25-OR
  top-40 ∪ KNN top-40, então não pune o OR por construção.
- **Ressalva de 2026-11-30 (noite), a parte da expansão não está estabelecida.** O pool da régua v3 saiu só
  da consulta original, então chunk que só as variantes alcançam conta como erro. Julgados os 740 pares
  não gold do top-10 de B e C (regra fixada antes, juiz delimitado de 26/10): C − B vai de −0,051
  [−0,097; −0,005] para **−0,0005 [−0,039; +0,039]**. A expansão não mostra ganho e custa uma chamada
  Gemini por consulta, o que basta para ficar desligada; mas "piora" foi artefato do gabarito. Só a
  forma implementada foi testada (variante = mais uma lista FTS com o peso da semântica). Detalhe:
  `audits/2026-11-30-expansion-pooled-recheck.md`.
- **Artefatos:** `~/Backups/paper1-ipm-revision-2026-11-29/prod-gate-2026-11-30/` (out por braço,
  logs, gold resolvido); snapshot medido (`daily-main` de 2026-11-29 03:00 UTC) em
  `/var/tmp/nwcmp/snap.db.gz` na VPS de pesquisa.
- **NÃO FAZEMOS:** religar a expansão sem medir na régua v3 com ela; reportar os números de produção
  como estimativa do paper (o paper mantém 3.11.2 como braço pré-especificado; o conserto foi escolhido
  olhando as consultas do paper e entra como exploratório e versão posterior).

### 2026-12-14 — D79: os lastros dos estudos de dezembro ficam em cópia ÚNICA na VPS de Pesquisa

- **Decisão** (Toto, 14/12 14:09 BRT: «pode deixar copia unica na vps»): os lastros do LME_S (08/12), do leg-ablation
  (09/12), da confirmação BEAM (11/12) e o snapshot do Paper A de 04/11 ficam só na VPS de Pesquisa, em
  `/var/backups/nox-mem/{lme-s-full-2026-12-08,leg-ablation-2026-12-09,confirm-beam-full-2026-12-11}` e
  `/root/backups/mac-lab-2026-11-15/Backups/paper-a-snapshot-2026-11-04/`; as cópias do Mac (46 GB) foram apagadas.
- **Antes de apagar:** sha256 dos 67 arquivos de dados igual nas duas pontas (0 divergentes); os 9 arquivos que só
  existiam no Mac (scripts e recibos de cópia) foram levados à VPS e conferidos; nenhum job da VPS poda essas pastas.
- **Não inclui o lastro do Paper 1**, que voltou a ter cópia local em 15/12 (`backup-lastro.sh`, conferida no destino)
  além da remota.
- O snapshot do Paper A sustenta a releitura pré-registrada de 18/05/2027.
- **NÃO FAZEMOS:** apagar ou mover essas pastas sem nova cópia conferida por sha256. Os `copy_verify.sh` do repo apontam
  para caminhos do Mac que não existem mais (cabeçalho datado e falha rápida desde #833).

### 2026-12-19 — D80: o histórico do `access_count` é RECONSTRUÍDO pela telemetria no deploy do conserto

- **Decisão** (Toto, 19/12 ~11:50 BRT: «não é melhor fazer o item 2 ao invés do 1?», depois «sim, registra e escreve o
  script de reconstrução»; também no nox-mem, decision `access-count-history-rebuild-from-telemetry`): no deploy do
  conserto do `access_count` (nox-workspace#89 e nox-mem#83), o histórico de `access_count`/`last_accessed_at` é
  reconstruído a partir do `search_telemetry`, nem zerado nem mantido.
- **Por quê.** Medido em 19/12, só leitura, no banco vivo: 256.987 acessos acumulados contra 722 vindos das 125 buscas
  reais desde 2026-10-14 02:39:47 UTC (a primeira linha da telemetria com `requesting_agent` rotulado), em 460 chunks.
  O resto é artefato: as pernas contavam os candidatos antes da fusão, e buscas que não eram uso também contavam
  (ROADMAP B9). Com o histórico inflado, nenhum dos 20 chunks de maior saliência continua no top 20 depois de qualquer
  correção, e o termo de acesso (20% da saliência, log saturando perto de 1.000) não decai. Zerar apagaria o uso real
  desse período; manter deixaria o brief decidido pelo artefato.
- **Como:** `tools/nox-mem/rebuild-access-from-telemetry.mjs` (nox-workspace#89, `2b1cab2a`): cada busca real (não
  `probe:`) desde o corte dá um acesso a cada id do seu `top_chunk_ids`, uma vez por busca; `last_accessed_at` = o `ts`
  mais recente, em ISO UTC; os demais chunks ficam 0/NULL. Ensaio na cópia do `daily-main` de 19/12 03:00 UTC: plano de
  683 acessos em 425 chunks, execução em 1 s, idempotente, `quick_check` ok.
- **Ordem, só depois da janela do estudo F0 (17/01/2027):** cópia congelada da régua v4 → deploy do #89 → script (dry-run,
  depois `--executar --op-audit`). O protocolo da régua v4 diz que a cópia dela carrega o histórico inflado.
- **Fora desta decisão:** a faixa e a retenção dos 3.420 chunks em `core`, promovidos por `access_count >= 10` com
  `retention_days` NULL em 3.187 (só 125 tiveram busca real). Decisão separada, não tomada.
- **NÃO FAZEMOS:** podar o `search_telemetry` antes do deploy (a reconstrução depende das linhas desde 14/10); rodar o
  script antes do deploy do #89 (com `--op-audit` ele recusa um `dist` sem o conserto).

### 2026-12-19 — D81: a faixa `core` é rebaixada pela regra do próprio código no deploy da reconstrução (opção B)

- **Decisão** (Toto, 19/12 tarde, opção «B: regra do código» entre manter, regra do código e refazer do zero; também no
  nox-mem, decision `core-band-after-access-rebuild`): fecha o item que a D80 deixou de fora. Na mesma transação da
  reconstrução, cada chunk `core` com menos de 5 acessos reais reconstruídos e nenhum nos 60 dias anteriores vai para
  `working`, a regra do `evaluateTiers`. Se o `retention_days` dele for NULL, volta a retenção que a ingestão daria:
  o override do arquivo de origem (`<!-- retention: ... -->`) ou a tabela por tipo de `dist/retention.js`, com `distilled`
  mantido NULL (backfill v8 do `db.ts`). Quem já decaía mantém os dias.
- **Por quê.** Nenhum chunk nasce `core` (`getInitialTier` dá `working` ou `peripheral`): os 3.420 chegaram lá por
  `access_count >= 10`, com as contagens que a D80 declarou artefato, e a promoção zerou a retenção (nunca decaem). Pela
  reconstrução, só 3 têm 10 ou mais acessos reais. A faixa não mexe no ranking pelo `tier` (`TIER_BOOST` desligado no
  processo de produção), só pela recência 1,0 na saliência (peso 0,15, saliência `active`).
- **Números** (dry-run só leitura no banco de produção, 19/12, com `--agora 2027-01-17T15:00:00Z`): saem 3.389, ficam 31;
  2.782 voltam a decair, 375 seguem sem decair, 232 já decaíam; 36 pegam override do arquivo; 1.928 não têm mais arquivo
  de origem no disco (órfãos que o watcher não remove) e ficam com a tabela por tipo. Na simulação da saliência para a
  mesma data: top-20 igual, top-100 96/100, core no top-1000 de 95 para 55; queda média de 0,095 na saliência dos
  rebaixados. Efeito colateral aceito: o `already_expired` do relatório de saúde ganha ~2.370 (não é falha, 22/11).
- **Como:** `--rebaixar-core` no `rebuild-access-from-telemetry.mjs` (nox-workspace#89, `d4449a1f`), com 4 testes e 5
  mutações conferidas; roteiro no corpo do #89. É mudança de ranking: `tune(search):`, depois de 17/01, medida na cópia
  da régua v4 antes e depois.
- **A avaliação de faixas segue rodando** (corrigido no mesmo dia, 19/12 ~13h: a primeira versão desta entrada dizia que
  ela estava desligada; desligado está só o job do gateway). A fase 5 do `nightly-maintenance.sh` roda
  `nox-mem tiers evaluate` toda segunda às 23h. Na primeira segunda depois do deploy, com o histórico reconstruído,
  simulado em 19/12: 8.450 chunks `working` sem acesso e com mais de 30 dias vão para `peripheral` (sem efeito no ranking,
  `TIER_BOOST` desligado) e 62 decisões passam a entrar na revisão semanal de decisões do Nox (hoje 7). Os rebaixamentos
  `core → working` que ela fizer dali em diante não devolvem a retenção (assimetria do `evaluateTiers`, no fork e no
  pacote). O que fazer com a fase 5 e com a assimetria fica para decisão do Toto antes do deploy.
- **Decidido em 19/12 ~13h05** (Toto: «1. ok 2. consertar»): a fase 5 **segue rodando** depois do deploy (a revisão
  semanal de decisões volta a funcionar como foi desenhada, até 3 por semana); a assimetria foi **consertada** no fork
  (nox-workspace#89, `0bd6a1ad`) e no pacote (nox-mem#83, `cfa9582`): ao rebaixar `core → working`, o `evaluateTiers`
  devolve a retenção da ingestão, como o `--rebaixar-core` (override do arquivo, senão tabela por tipo; retenção já
  posta fica). No fork, `distilled → null` entrou no `retention.ts`, como já estava no pacote.
