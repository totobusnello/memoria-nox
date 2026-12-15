# memoria-nox — Evolução do nox-mem

> **"Pain-weighted hybrid memory with shadow discipline — yours by design."**
>
> **Q/A/P architecture** (pivot 2026-05-17). 3 pilares: **Quality** (números #1) / **Autonomy** (data sua, provider sua escolha, zero vendor lock-in) / **Product** (UX que ganha). + Lab (40% capacity, retrieval research). + GTM Phase 2 (gated, conditional on Q4 COMPARISON winning).
>
> Detalhes: `docs/ROADMAP.md`. v1 pré-pivot arquivado: `docs/_archive/ROADMAP-v1-pre-Q-A-P-2026-05-17.md`.

---

## Sat 2026-05-24 Closure Summary

**Delivered:** Q4 honest framing (#296) + preflight timeouts (#295) + A2 Tier 3 P2-P5 migration (#286, #294, #292-293, #291) + F10 Phase D (#291) + schema pins + 6 critical learnings consolidated.

**Sat learnings crystallized:**
1. Worktree sparse-checkout root cause → `/tmp/<task>-clone` pattern
2. Shared corpus_loader canonical pattern enforcement
3. Honest cross-system framing (mem0 concentration vs nox-mem coverage)
4. Blocking ops explicit timeout wrapper (run-sat-q4 fix)
5. SQLite PRAGMA key cannot retrofit to plaintext (migration via VACUUM INTO)
6. VACUUM INTO + ATTACH reverse pattern (better-sqlite3 limitation)

**Status:** Q4 run ready. Phase 2 gate methodology finalized (nDCG@10 + coverage threshold). Roadmap unchanged, capacity on track.

## Escopo deste repo
APENAS evolução do **nox-mem** (sistema de memória inteligente):
- Schema (chunks, FTS5, sqlite-vec, KG)
- Search (hybrid: BM25 + Gemini semantic + RRF)
- Salience formula (recency × pain × importance)
- Embeddings (Gemini 3072d)
- KG entities + relations
- Paper técnico
- Specs e decisões arquiteturais de memória

Quando produtizar (Hotmart/instalador/marketing) → migra pra `nox-supermem/`.

## NÃO pertence aqui (movido em 2026-05-01)

| Tema | Repo correto |
|---|---|
| OpenClaw upgrade, gateway, monkey-patch, RelayPlane, Max OAuth, fallback chain, channels/plugins/hooks da plataforma | `~/Claude/Projetos/openclaw-vps/infra/` |
| Captura WhatsApp/Slack, daily briefing, action items, reuniões iPhone | `~/Claude/Projetos/openclaw-vps/nox-secretary/` |
| Multi-agent personas (Atlas, Boris, Cipher, Forge, Lex), sessions, AGENTS.md, SOUL.md | `~/Claude/Projetos/openclaw-vps/infra/` |
| Produto comercial NOX-Supermem (tiers, Hotmart, marketing) | `~/Claude/Projetos/nox-supermem/` |

## Onde fica cada coisa

**Canônicos (ler nessa ordem pra retomar):**

| Conteúdo | Arquivo |
|---|---|
| Estado vivo + próxima ação | **`docs/HANDOFF.md`** ← começar aqui |
| Roadmap (o que vem, capacity, gates) | **`docs/ROADMAP.md`** |
| Decisões + NÃO FAZEMOS + razões | **`docs/DECISIONS.md`** |
| Regras críticas operacionais | **este arquivo** |
| Visão estratégica (longo prazo) | `docs/VISION.md` (v14) |

**Referência:**

| Conteúdo | Arquivo |
|---|---|
| Histórico de versões (v1.0 → v3.6d) | `docs/EVOLUTION.md` |
| Incident log (memoria-only) | `docs/INCIDENTS.md` |
| Convenções detalhadas | `docs/CONVENTIONS.md` |
| Specs técnicos | `specs/*.md` |
| Audits de schema/search/KG | `audits/*.md` |
| Paper técnico (Paper 1) | `paper/paper-tecnico-nox-mem.md` / `.docx` |
| Planejamento Paper 2 (Interventional Memory) | `paper2-interventional/` (começar pelo `README.md`) |

**Histórico arquivado:**

| Conteúdo | Arquivo |
|---|---|
| Plans antigos (25 arquivos) | `plans/_archive/` |
| Handoffs antigos | `handoffs/_archive/` |

## Estado atual nox-mem (atualizado 2026-12-14; blocos de schema/KG abaixo com a data de cada medição)

**Atualização 2026-12-14** (fontes: `docs/HANDOFF.md` entradas de 05–14/12 e as notas de memória do projeto):
- **Versão:** pacote npm `nox-mem` **3.11.6** (latest, 2026-12-09; clamp de k no vec0 a 4096 + `NOX_FUSION_KEY` opt-in). Produção roda o fork `nox-workspace`; o código do pacote vive no repo `nox-mem`, não aqui (este repo é o laboratório: paper, eval, specs).
- **Busca:** híbrida com OR e expansão desligada desde 3.11.3 (em produção desde 2026-11-30, +0,22 na régua v3); saliência lê a tabela canônica de retenção (3.11.4, 2026-12-07).
- **MCP:** as `instructions` T2 (escopo) foram restauradas em produção em 2026-12-13 (nox-workspace#88); estavam perdidas desde 2026-11-17 (cache do shim).
- **Estudo F0 de utilidade da memória:** em andamento (protocolo v2.3, Emenda 2 em #825). Janela de leitura até 2027-01-03/17: **sem mudança de busca/MCP em produção durante ela**; deploy do conserto de `access_count` (nox-workspace#89, rascunho) só depois. Censo do dono: 1º lote em 2026-12-20.
- **Estudos e notas recentes:** LME_S fechado 2026-12-08 (3.11.3 − Mem0 raw turns −0,0150 [−0,0288; −0,0013]); leg-ablation fechado 2026-12-09 (perda = unidade de ingestão + fusão); confirmação BEAM 2026-12-12 (C-k10 − B +0,2601 EC@4k [0,2407; 0,2797]). Nota «Ingestion unit and search settings in three retrieval studies» publicada 2026-12-14, doi:10.5281/zenodo.25206370. Régua v4: diagnóstico de engenharia v1.1 congelado em 2026-12-14 (#830), sem chamada ao provider antes de 2027-01-17.
- **Lastros dos papers:** cópia única na VPS de Pesquisa (`/var/backups/nox-mem/`), por decisão do dono em 2026-12-14; as cópias do Mac foram apagadas (ver §13 e o cabeçalho dos `copy_verify.sh`).
- ⚠️ **Contagens abaixo (chunks, KG, cobertura) são de set/2026 e não foram remedidas hoje** (stale, as of 2026-09-30; rodar `/api/health` para o valor atual). A linha «Schema (V7)» é rótulo histórico: o schema é mais novo (v10+; produção v18 segundo as notas de memória).


**Path na VPS:** `/root/.openclaw/workspace/tools/nox-mem/`
**Stack:** TypeScript, better-sqlite3, FTS5, sqlite-vec, Gemini embeddings (3072d), inotifywait
**Plataforma onde roda:** ver `~/Claude/Projetos/openclaw-vps/infra/CLAUDE.md`

### A2 Tier 3 Status (Encrypted Backups — 2026-05-24)
- **P1 (Spec):** ✓ Merged (#258)
- **P2 (Migration script + VACUUM INTO):** ✓ Deployed (#286 — reverse pattern due to better-sqlite3 ATTACH limitation)
- **P3 (reads_audit wrapper + retention sweep):** ✓ Deployed (#292, #293)
- **P4 (Ed25519 checkpoints):** ✓ Deployed (#294)
- **P5 (Dashboard + monitoring):** Deferred to Phase B (GTM Phase 2 dependent)
- **Canary test (PR #280):** Plaintext → encrypted migration validated. Key lesson: PRAGMA key cannot retrofit existing DB — must migrate via atomic VACUUM INTO

### Schema (rótulo histórico V7; ver aviso acima)
- `chunks` + `chunks_fts` (FTS5) — **43.255 chunks** ativos (stale, as of 2026-09-30). Trajetória: 66.878 → 60.158 (duplicatas no mesmo arquivo, ops_audit 317) → 51.919 (duplicatas entre arquivos, 318) → 43.255 (importação estática de abril removida: `shared/imports/Claude/skills/` + as 2 cópias dos planos do memoria-nox, 322; 34 protegidos ficaram). ⚠️ O watcher **ignora arquivo apagado** — tirar arquivo do disco não tira o chunk do banco. Histórico: 94.9k em 2026-06-04 pós-limpeza _retired; jun teve bulk import Mac workspace +34k via watcher sem allowlist → 5.6k de skills aposentadas removidos com snapshot — ver INCIDENTS 2026-06-04)
- `vec_chunks` + `vec_chunk_map` (sqlite-vec, 3072d) — ~99.97% coverage
- `kg_entities` (**15.620**) + `kg_relations` (**17.753**) — sincronizado **2026-09-29** (em 2026-07-25: 15.615 / 17.934). O número antigo (~21.5k) ficou 2 meses defasado enquanto o grafo drenava para **554** por bug de compounding no decaimento (`pruneKnowledgeGraph`); ver `docs/INCIDENTS.md#2026-07-25`. Manutenção agora tem duas vias distintas: **`kg-build --limit`** (LLM, descobre relação nova, amostrado) e **`kg-confirm`** (JOIN por `evidence_chunk_id`, mantém relação existente, exaustivo e sem LLM)
- **Schema v10** (2026-04-23): `retention_days` v8 + `pain` v9 + `section` v10
  - `retention_days` — typed retention (feedback/person=NULL never-decay, lesson 180d, decision/project 365d, team 120d, daily 90d, pending 30d, graph_node 60d, default 90d)
  - `pain` REAL DEFAULT 0.2 — severity 0.1 trivial → 1.0 prod-outage
  - `section` TEXT + `section_boost` REAL — entity file format (compiled/frontmatter/timeline/NULL). SECTION_BOOST={compiled:2.0, frontmatter:1.5, timeline:0.8, legacy:1.0}
- **Salience formula v2 aditiva (mode `active` em prod desde ~2026-05-19)**: importance 0.55 + recency 0.15 + pain 0.10 + access 0.20, exposta em `/api/health.salience`. Consumida como produto pelo `/api/brief` (F1, 2026-06-04)
- **Trigger `trg_chunks_delete_cascade`** — DELETE em chunks limpa vetores (não remover)

### Hybrid Search (3 camadas)
FTS5 BM25 → Gemini semantic (gemini-embedding-001) → RRF fusion (k=60 na descrição original; o padrão atual do pacote 3.11.x está no README do `nox-mem`, não reconferido aqui, as of 2026-12-14)

### Interfaces
- **CLI (26+ cmds):** search/ingest/**ingest-entity**/reindex/vectorize/kg-*/cross-*/reflect/crystallize... (`nox-mem --help`). **Entry point é `dist/index.js`** (package.json.bin), não cli.js — confusão comum. `ingest-entity <file>` adicionado 2026-04-24.
- **MCP Server (16 tools):** `nox_mem_search`, `stats`, `kg_build`, `cross_search`, `reflect`, etc.
- **HTTP API (porta 18802):** `/api/{health,search,kg,kg/path,agents,cross-kg,reflect,procedures}` + `POST /api/crystallize{,/validate}`
- **Dashboard:** github.com/totobusnello/agent-hub-dashboard (4 páginas nox-mem)

### Entity file format (referência)
`memory/entities/<type>/<slug>.md` com 3 sections:
1. **frontmatter** YAML (metadata)
2. **compiled** truth section
3. **timeline** events

Ingest via `src/ingest-entity.ts` produz N+2 chunks com `section_boost`. Routing automático em `ingestFile()` desde 2026-04-25 (caller agnóstico).

## Regras críticas (memoria-only)

> Regras OpenClaw plataforma migraram pra `~/Claude/Projetos/openclaw-vps/infra/CLAUDE.md`.

### 1. Antes de rodar `nox-mem` CLI em SSH/cron/script

`set -a; source /root/.openclaw/.env; set +a`. Sem isso, vectorize/kg-extract falham silenciosamente ("Done: 0 embedded, N errors" na última linha).

### 2. Verificar estado real pós-operação de memória

`curl http://127.0.0.1:18802/api/health | jq .vectorCoverage` — confirmar `embedded == total`. Nunca confiar na última linha do CLI.

### 3. Modelo Gemini padrão: `gemini/gemini-2.5-flash-lite`

NUNCA voltar pra `gemini-2.5-flash` (quota 3M/d estoura) nem `gemini-2.0-flash` (deprecated, shutdown 2026-06-01). KG extraction pode usar `gemini-2.5-flash` full enquanto volume baixo.

### 4. `nox-mem-api` escuta em :18802

Não 18800 — Chrome squata. Nunca hardcode; ler `NOX_API_PORT` do .env.

### 5. Nunca introduzir ranking/scoring change em commit de "fix"

Scoring é feature work (prefix `tune(search):` ou `feat(search):`). Boost multiplicativo empilhável é veneno — usar aditivo. Violação causou incident v3.4.

### 6. Operações destrutivas em chunks só com `--dry-run` ou snapshot atômico

Lição do incident 2026-04-25 (reindex.ts wipou section/retention de 183 entities; root cause = end-of-day cron diário rodava `nox-mem reindex` sem rede de proteção). Antes de `reindex`, `consolidate`, `compact`, `crystallize`, `kg-prune` em prod: ou rodar com `--dry-run` (preview JSON, não muta) OU usar `withOpAudit()` wrapper que cria snapshot atômico em `/var/backups/nox-mem/pre-op/<op>-<ts>-<pid>-<uuid>.db` (retention **5d** desde 2026-10-26, ACL 0600, dir 0700, snapshot path validation symlink-aware via realpathSync). Backup-all.sh 02:00 NÃO conta — é diário, não pré-op. Ingest-router unified (Fase A2 v1.6) rota entity files via `ingestEntityFile()` automaticamente; sem ele, `ingestFile()` genérico zera section/retention.

**Validação pós-op — duas pernas, porque nenhuma sozinha cobre as duas classes de dano:**

| perna | predicado | dano que vê | dano que NÃO vê |
|---|---|---|---|
| igualdade | `sectionDistribution.compiled == sectionDistribution.frontmatter` | **desigual** — parte dos chunks perdeu `section` | **uniforme** — zerar as duas mantém a igualdade |
| não-regressão | `compiled` pós-op **≥** `compiled` do snapshot pré-op | uniforme | crescimento espúrio |

A igualdade vale **por construção**: `ingestEntityFile()` produz exatamente 1 chunk
`frontmatter` + 1 `compiled` por arquivo (+ N `timeline`).

⚠️ **Número absoluto não entra no predicado.** Esta regra dizia `compiled == 183` desde
04/2026 e hoje são **239** (medido 2026-09-09 em `epochs/current.db`, confere com
`/api/health`: compiled 239, frontmatter 239, timeline 387, NULL 66.859). Invariante que
envelhece valida errado nas duas direções — passa quando devia falhar, e falha quando o
corpus só cresceu.

```sh
sqlite3 -readonly /root/.openclaw/workspace/tools/nox-mem/nox-mem.db \
  "SELECT (SELECT COUNT(*) FROM chunks WHERE section='compiled'),
          (SELECT COUNT(*) FROM chunks WHERE section='frontmatter');"
```

⚠️ **O caminho é o banco vivo (`NOX_DB_PATH`), não `epochs/current.db`** — a rotação diária
de epoch foi **desativada em 2026-10-26** (openclaw-vps#63) por não ter leitor nenhum:
`/api/health.servingSnapshot` respondia `mode: "off"`, nenhum cron ativo lia o diretório, e o
P2 — único consumidor por desenho — encerrou em 21/09. Quem precisar de corpus **congelado**
para medir sem tocar produção descomprime um `/var/backups/nox-mem/daily-main/*.db.gz` (03:00,
retenção 6 dias); medir sobre `epochs/` hoje é medir sobre nada.

Apontar `sqlite3` para caminho inexistente **cria banco vazio** e devolve
`no such table: chunks`, erro que se lê como fato sobre o schema e é fato sobre o
caminho (medido 2026-09-09: criou arquivo de 0 byte em produção, removido no mesmo minuto).
Conferir o caminho **antes** de interpretar a resposta — vale para o banco vivo igual.

⚠️ **A retenção do `pre-op` são 5 dias, e o número vive no script** (2026-10-26). Até aqui a
regra dizia 7 e o efetivo eram ~3: havia **dois** podadores do mesmo diretório —
`prune-pre-op-snapshots.sh` (03:30, `-mtime +7`) e `prune-nox-backups.sh` (04:10, invocado com
`NOX_BACKUP_RETENTION_DAYS=2`) — e vencia o que rodava depois, então o efetivo era acidental. O
segundo saiu do cron (openclaw-vps#66); o `RETENTION_DAYS` default do que ficou é **5** e a
decisão mora no script, não na linha do cron: duas sessões diagnosticaram errado no mesmo dia por
lerem o default em vez da invocação.

**Por que 5.** A janela tem de cobrir o tempo de **detecção**, não um número redondo. Nos dois
incidentes reais (25/04 e 23/05) a detecção levou **~9 h** e **~15 min**. Quem manda no número é
o fim de semana: dano na sexta 23h notado na segunda de manhã são ~58 h, e `-mtime +2` apaga a
partir de 72 h — cabe, mas morre antes se a segunda for feriado. 5 dias cobre sexta-noite →
terça-manhã. Custo medido: ~1,3 snapshot grande por dia a ~1,5 GB ⇒ ~10 GB.

⚠️ E o que **nenhuma** retenção resolve: dano silencioso de meses. O KG drenou por compounding
decay durante ~2 meses e o `top_chunk_ids` ficou 3,3 meses sem escritor. Para essa classe, 7 dias
não protegem mais que 5 — o que protege é censo, não snapshot.

**Recovery via `safeRestore()`** em `src/lib/op-audit.ts` — valida `user_version` match + restaura main DB primeiro + remove WAL/SHM órfãos depois (W2-4 fix 04-26: ordem importa). NÃO fazer `cp snapshot.db nox-mem.db` direto (corrompe se WAL stale).

**Mapa das cópias do banco (medido 2026-10-26).** Três mecanismos copiavam o mesmo banco de
1,6 GB. Dois ficaram:

| cópia | cadência | formato / retenção | quem lê |
|---|---|---|---|
| `/var/backups/nox-mem/daily-main/*.db.gz` | 03:00 UTC (`snapshot-main-db.sh`) | gz ~810 MB, **6 dias** | `morning-report.sh` (freshness) e `weekly-integrity-check.sh` — o **restore-test real**: gunzip + `quick_check` |
| `/var/backups/nox-mem/pre-op/*.db` | por operação (`withOpAudit()`) | cru, **5 dias** | `safeRestore()` |
| ~~`tools/nox-mem/backups/nox-mem-<data>.db`~~ | **desativado 26/10** | cru 1,6 GB, 2–3 dias | **ninguém** |

A terceira saiu por três razões medidas: nenhum guarda a lia (os dois leem `daily-main`); a
premissa do job estava quebrada — existia para "preceder o consolidate das 23h" e rodava
`50 22 * * *` America/Sao_Paulo = **01:50 UTC**, 21 h fora do `nightly-maintenance` das 23:00
UTC, que hoje tem rede própria em `pre-op/`; e custava 4,6 GB **mais uma chamada de LLM por
dia** (o job era um `agentTurn` do `forge` em haiku só para rodar um bash, 40 s por corrida).

⚠️ **O agendador dele não era o cron.** Era o do gateway (`openclaw cron`), então `crontab -l`
não o mostra — e `backupDb()` em `src/db.ts` é homônimo **sem chamador nenhum**, o que faz um
`grep` por nome apontar para o lugar errado. O produtor é `tools/nox-mem/nox-mem-backup.sh`,
disparado pelo automation `nox-mem-backup-daily` (`5053cc02-9711-4888-8bcd-617b5d518356`), hoje
`enabled = 0` no `cron_jobs` do `state/openclaw.sqlite`. Religar:
`openclaw cron enable 5053cc02-9711-4888-8bcd-617b5d518356` — e conferir no banco, porque o CLI
do gateway sai com **exit 0 sem aplicar** quando o timeout o corta.

**Override emergencial:** `NOX_ALLOW_NO_SNAPSHOT=1` no env permite rodar op destrutiva mesmo se snapshot falhar (ex: disk full + emergency reindex) — usar SÓ se snapshot falhou por motivo legítimo conhecido, nunca como atalho.

Audit log `ops_audit` é **append-only** (W2-1 trigger CWE-693): DELETE bloqueado, UPDATE bloqueado em rows com status terminal.

**Status enum válido (validado via DB triggers 2026-04-29):** `'started'` (inicial), `'success'` (terminal OK), `'failed'` (terminal erro app), `'crashed'` (terminal erro sistema). `'completed'` e `'rolled_back'` NÃO são status válidos apesar de docs antigas mencionarem.

Detalhes incident: `docs/INCIDENTS.md#2026-04-25`. Audits pós-fix: `audits/2026-04-25-A1-A2-review.md` + `audits/2026-04-26-{A1v2-A3-A4-A5-review,7highs-followup-fix,W2-cleanup}.md`.

### 7. Sed nunca em arquivos .db

`sed -i` em SQLite corrompe page boundaries. Filter `grep -rl | grep -E '\.(json|md|sh|txt|jsonl|env)$'`. Recovery via pre-vacuum backup outside sweep scope. Lesson 2026-05-01.

### 8. "Coluna sem escritor" não se estabelece por `grep` (2026-08-27)

Três métodos dão três respostas e **todas erradas**:

| método | por que mente |
|---|---|
| `grep` por `INSERT` | perde `UPDATE` e SQL dinâmico — perdeu 3 colunas de 25 |
| "coluna não-nula ⇒ tem escritor" | `DEFAULT` preenche toda linha ⇒ 11 falsos vivos |
| "distintos > 1 ⇒ tem escritor" | histórico pré-morte infla: `reranker_latency_ms` tem **394** distintos, todos anteriores |

**Censo válido:** `COUNT(DISTINCT col)` **numa janela posterior** à morte suspeita
(≤1 ⇒ sem escritor), cruzado com a lista literal de colunas da `INSERT` extraída do
fonte. E "última escrita real" tem de **excluir o default**, senão toda coluna com
`DEFAULT` responde "a última linha do banco".

⚠️ **E não atribuir a morte a um commit sem comparar horários.** `7fdaab4f` é de
`2026-05-20 01:03 UTC`; a escrita parou `2026-05-19 14:47 UTC`, **10 h antes**. Um
diff que *explica* o efeito não é prova de que o *causou*. Buraco na série
(`LAG(ts)`) é assinatura de deploy/restart, não de código.

Resultado atual: **16** das 25 colunas de `search_telemetry` sem escritor, em
**seis** instantes distintos. Num deles existe `CUT` (`078ee2f9`, E05b) ⇒ retirada
**deliberada**; no de `top_chunk_ids` não existe ⇒ regressão. Censo computado em
`paper2-interventional/measurement/superficie-de-exposicao.py`.

### 9. Guarda cujo predicado exige o dado que falta não cobre a falta do dado (2026-08-27)

Três instrumentos deste sistema caíram nisso, no mesmo dia:

| guarda | predicado | classe que ele não pode ver |
|---|---|---|
| `prune-orphan-vectors` | `FROM vec_chunk_map LEFT JOIN chunks WHERE c.id IS NULL` | vetor cuja **linha de map** desapareceu |
| `/api/health.vectorCoverage.orphans` | `totalMap − embedded` | idem — também parte do map |
| `integrity` no morning report | `AGE > 8d`, e a idade só existe se houver linha | **ausência perpétua** de execução |

Medido: `vec_chunks_rowids` = 69.261 contra `vec_chunk_map` = 67.187 ⇒ **2.074
vetores válidos, inalcançáveis e imprunáveis**, com `orphans: 0` nos três.

> **Teste antes de aceitar um `nothing to do`:** *em que estado do mundo este guarda
> ficaria calado por **não ter o dado**, em vez de por não haver problema?* Se existe
> tal estado, ele precisa de perna própria.

E quando duas tabelas devem estar em bijeção, medir a diferença **nos dois
sentidos** — `A \ B` e `B \ A` respondem perguntas diferentes.

### 10. vec0: o índice é a ÚNICA cópia dos embeddings (2026-08-28)

Varrido por **tipo** de coluna (`BLOB`), não por nome: só existem as shadow tables
`vec_chunks_*` e `reflect_cache.query_embedding` — que é cache de *query*, não de
chunk. O OpenClaw tem `memory_index_chunks.embedding` como rede de reconstrução;
**o nox-mem não tem.** Qualquer operação sobre o índice que dê errado custa 69.261
embeddings, que só voltam pagando Gemini. ⇒ snapshot atômico obrigatório, sem
exceção.

Dois fatos operacionais do vec0, medidos:

- aloca em **chunks fixos de 1024 vetores** = 12.582.912 B exatos, e **devolve** o
  chunk que esvazia por completo (`chunk_id` chega a 177 com 103 presentes ⇒ ~75
  liberados). O resíduo é só de chunks **parciais**;
- `better-sqlite3` liga `number` como REAL e o vec0 **recusa** rowid não-inteiro
  (`Only integers are allows for primary key values`). Cru, `Number()` e
  `Math.trunc()` falham; **só `BigInt` passa.** Mesma família de
  `CAST(? AS INTEGER)`.

### 11. Reempacotar o índice vec0 corta 33,1% da latência de busca (2026-08-28)

Medido em cópia (`measurement/bench-vec0-reempacotamento.mjs`, artefato
`out/bench-vec0-2026-08-28.json`): 103 chunks/1.236 MB → 68/816 MB, e mediana
**668,2 → 446,8 ms** (n=60 por braço, **−221 ms/busca**). A hipótese de I/O previa
~34%: os bytes **são** lidos.

⚠️ Ao medir isso: as duas tabelas no **mesmo arquivo** (comparar arquivos mede qual
o SO cacheou), A/B intercalado com ordem alternada, aquecimento descartado (1º KNN
= 1.356 ms contra ~650), mediana em vez de média. E **conferir que a resposta não
muda** — aqui 2 de 12 sondas divergiram, e as duas eram bloco de empate exato maior
que o `LIMIT` (130 e 15 a distância zero), logo já arbitrárias.

### 12. Coluna existir no schema NÃO autoriza escrevê-la (2026-08-28)

`search_telemetry.query_text` existe no `CREATE` — e o comentário três linhas acima
diz *"query_hash is sha1 hex prefix, **não armazenamos texto cru da query por
privacidade**"*. A coluna chegou lá por **drift**: foi reconciliada em 2026-07-25
alinhando o repo ao que já havia em produção (*"existiam em produção mas não no
CREATE do repo"*), o que é alinhamento de schema, **não** autorização de escrita.

Religar telemetria por chunk sem ler isso me fez gravar 5 linhas de texto cru antes
de perceber. Corrigido no mesmo dia: `top_chunk_ids`/`top_scores` ficam (são ids
internos e é o que a comparação entre superfícies precisa), `query_text` sai.

> **Antes de escrever numa coluna que você não escreveu antes, ler o comentário do
> `CREATE`.** Coluna presente por drift e coluna presente por decisão são
> indistinguíveis pelo `PRAGMA table_info`.

E o corolário que fecha o ciclo com a regra 8: **ausência deliberada precisa de
teste que a proteja.** Sem ele, ausência é indistinguível de esquecimento — foi a
confusão que custou 3,3 meses no `top_chunk_ids`. O teste implantado lê a `INSERT`
do fonte e exige que `query_text` **não** esteja e que as outras duas **estejam**;
mutação confirmada (reintroduzir `query_text` faz falhar).

### 13. O lastro do §6 vive FORA do git, e apagar "cache" pode apagar o paper (2026-09-12)

O `.gitignore` de `eval/q4-comparison/output/` diz `*.json` porque os outputs são
grandes — e **nove** deles foram versionados à força de todo modo, justamente os que o
manuscrito cita. Os da corrida **`rc4` ficaram fora**, e o §6.3.2 cita três deles
nominalmente como fonte de números publicados:

| artefato | o que o paper mede nele |
|---|---|
| `output/rc4/mem0.json` | `meta.version` — a evidência do confound (a) |
| `cache/rc4-nox-hybrid.db` | `eval_chunks` = **6.822** |
| `.mem0-chroma-rc4/chroma.sqlite3` | `embeddings` = **6.830**, 6.822 ids distintos |

⚠️ **O sqlite do Chroma não é o vector store**: os vetores vivem em arquivos HNSW num
subdiretório por coleção. Backup só do sqlite é backup de metade — 12 artefatos, 506 MB.

**A corrida não se repete igual** — pod efêmero, versão do mem0 não registrada,
non-determinismo do provider. *Reproducibility* não é *replicability*, e o paper cita
números **desta** corrida. E `rc4/nox_mem.json` traz
`"version": "git-sha (resolve at runtime…)"`: o placeholder **nunca foi resolvido**, logo
a versão do nox-mem também não ficou registrada.

**Antes de apagar peso não versionado, classificar por custo de refazer**, nunca por nome
de diretório:

```sh
python3 scripts/classifica-peso-nao-versionado.py
# gratis 1635 MB (venvs) · pagando 18 MB · irrecuperavel 674 MB · nao classificado 151 MB
```

**Os quatro instrumentos:**

| script | o que faz | sai `!=0` quando |
|---|---|---|
| `manifesto-lastro.py` | sha256 + meta + a medição citada; conta numa cópia em `/var/tmp` para a sonda não escrever o que mede | um artefato citado desaparece |
| `censo-lastro-do-manuscrito.py` | enumera todo caminho que o manuscrito cita (não uma lista de mão) | o paper cita o que não existe, nem versionado nem declarado |
| `guarda-blob-grande.sh` | barra blob **novo** > 5 MB; isenta o já versionado | um `git add -f` traria bytes grandes para um repo **público** |
| `verifica-backup-lastro.sh` | confere a **cópia** contra o manifesto, com **recibo datado** | cópia ausente ou divergente |

Gate na CI: `.github/workflows/guarda-lastro.yml`, sem `continue-on-error`. Agendamento:
`~/Library/LaunchAgents/com.toto.nox-mem.verifica-lastro.plist`, 09h40, recibos em
`~/Backups/memoria-nox-lastro-2026-09-12/recibos/`.

**Duas cópias, verificadas por hash no destino:**

| cópia | onde | verificada |
|---|---|---|
| local | `~/Backups/memoria-nox-lastro-2026-09-12/` | 12 artefatos, 0 divergentes |
| off-machine | `$NOX_LASTRO_HOST:/var/backups/nox-mem/paper1-lastro-rc4` | 12 + 2 sidecars, 0 divergentes |

O host vem de `NOX_LASTRO_HOST` no ambiente e **nunca** fica escrito em arquivo
versionado — este repositório é público. Sem a variável, a perna remota é **declarada
como não verificada**, nunca silenciosamente omitida.

🔴 **A máquina de armazenamento NÃO é a que serve o ensaio.** Provado por artefato
datado: ela tem `epochs/current.db` congelado em 23-08 (o ensaio começou em 01-09), sem
serviço, sem `/root/.openclaw`, e backups com prefixo de outra origem. A que serve o
ensaio responde `active` e serve o epoch do dia. Identificar host por **capacidade**,
nunca por endereço.

⚠️ **Não usar `timeout` em script que o launchd chama.** No macOS ele vem do Homebrew, e
o `PATH` do launchd é `/usr/bin:/bin:/usr/sbin:/sbin`. A perna remota saía «host
inalcançável» num agendamento onde o `ssh` funciona perfeitamente — falha do **agendador**
lida como falha do **host**. O limite de tempo vem das opções do próprio `ssh`.

🔑 Um manifesto prova que os bytes são os bytes. **Não** prova que existe cópia: manifesto
é detector de perda, não remédio. E **hash calculado na origem não verifica a cópia** — o
`backup-lastro.sh` recalcula no destino.

## Roadmap canônico

**Single source of truth:** `docs/ROADMAP.md`.
- "O que vem, ordem cronológica, capacity, gates" → `docs/ROADMAP.md`
- "Por quê / NÃO FAZEMOS / decisões arquiteturais" → `docs/DECISIONS.md`
- "Estado vivo + próxima ação" → `docs/HANDOFF.md`
- "Visão estratégica longo prazo" → `docs/VISION.md` (v14)

Histórico de pensamento (não operacional) em `plans/_archive/`.

## Convenções de workflow

- Specs e plans usam formato **Superpowers** (checkbox tasks, chunk boundaries)
- Todos os módulos respeitam `OPENCLAW_WORKSPACE` env var
- Hybrid search é o padrão (`--no-hybrid` para desabilitar)
- Forge faz code review via PRs no GitHub
