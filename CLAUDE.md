# memoria-nox — laboratório do nox-mem

> *«Pain-weighted hybrid memory — yours by design.»* (tagline da `docs/VISION.md` v16; «with shadow discipline» saiu
> em 07/12, com a errata v1.0.7.)
>
> Este repo é o **laboratório**: papers, estudos, eval, specs e decisões. O código do pacote npm `nox-mem` vive no repo
> `nox-mem`; a produção roda o fork `nox-workspace` na VPS OpenClaw. O que vem e em que ordem: `docs/ROADMAP.md`.

## Escopo deste repo

APENAS a evolução do **nox-mem** (sistema de memória): schema (chunks, FTS5, sqlite-vec, KG), busca híbrida (BM25 +
semântica + RRF), fórmula de saliência, embeddings, KG, papers e estudos, specs e decisões de arquitetura de memória.
Produtização (Hotmart, instalador, marketing) → `nox-supermem/`.

| NÃO pertence aqui (movido em 2026-05-01) | Repo correto |
|---|---|
| OpenClaw: upgrade, gateway, monkey-patch, RelayPlane, Max OAuth, fallback chain, channels/plugins/hooks da plataforma | `~/Claude/Projetos/openclaw-vps/infra/` |
| Captura WhatsApp/Slack, daily briefing, action items, reuniões iPhone | `~/Claude/Projetos/openclaw-vps/nox-secretary/` |
| Personas multi-agent (Atlas, Boris, Cipher, Forge, Lex), sessions, AGENTS.md, SOUL.md | `~/Claude/Projetos/openclaw-vps/infra/` |
| Produto comercial NOX-Supermem (tiers, Hotmart, marketing) | `~/Claude/Projetos/nox-supermem/` |

## Onde fica cada coisa

Para retomar, nesta ordem: **`docs/HANDOFF.md`** (estado vivo, agenda, próxima ação) → `docs/ROADMAP.md` (o que vem) →
`docs/DECISIONS.md` (porquês e NÃO FAZEMOS; ~300 KB: buscar por `D-2026-` ou pelo tema, não ler inteiro) → este arquivo.

| Conteúdo | Arquivo |
|---|---|
| Visão de longo prazo | `docs/VISION.md` (v16) |
| Detalhe das regras críticas abaixo (medições, mapas, incidentes, porquês) | `docs/REGRAS-CRITICAS.md` |
| Plano de pesquisa dos papers | `PLANO.md` |
| Paper 1 (manuscrito, build, CHANGELOG) | `paper/` |
| Demais publicações, com DOI e diretório | `README.md` § «Other publications from this repository» |
| Índice dos documentos | `docs/DOCS.md` |
| Incidentes (memoria-only) · convenções detalhadas | `docs/INCIDENTS.md` · `docs/CONVENTIONS.md` |
| Specs e o estado verificado de cada uma · audits | `specs/` + `specs/INDEX.md` · `audits/` |
| Histórico de versões até v3.6d (depois: CHANGELOG do repo `nox-mem`) | `docs/EVOLUTION.md` |
| Arquivados: HANDOFFs antigos, roadmaps anteriores, este arquivo antes do corte de 19/12 | `handoffs/_archive/`, `docs/_archive/` |

## Estado atual (19/12/2026)

- **Pacote:** npm `nox-mem` **3.11.6** (latest, 09/12). Produção roda o fork `nox-workspace`.
- **Busca:** híbrida com OR e expansão desligada desde 3.11.3 (produção desde 30/11, +0,22 na régua v3); a saliência lê
  a tabela canônica de retenção (3.11.4). `NOX_SALIENCE_MODE=active` em produção.
- **MCP:** 21 tools no servidor de produção; `instructions` T2 (escopo) religadas em 13/12 (nox-workspace#88).
- 🔴 **Janela do estudo F0 (protocolo v2.3): nenhuma mudança de busca ou MCP em produção até 17/01/2027.** Censo do dono
  aos domingos (20/12, 27/12, 03/01), leitura em 11/01. O conserto do `access_count` (nox-workspace#89, nox-mem#83,
  rascunhos) e a reconstrução do histórico de acessos pela telemetria (decisão do Toto, 19/12) vêm depois, nesta ordem:
  cópia da régua v4 → deploy do #89 → script de reconstrução.
- **Corpus:** 66.567 chunks (19/12, banco vivo). KG e cobertura de vetores: remedir em `/api/health` (os números de
  set/2026 estão no arquivo de 19/12 em `docs/_archive/`). Schema de produção v18 segundo as notas de memória;
  `user_version` igual não prova schema igual entre o fork e o pacote.
- **Lastros:** o do Paper 1 tem duas cópias (Mac `~/Backups/memoria-nox-lastro-2026-09-12/`, restaurada em 15/12, e VPS
  de Pesquisa); o do RC5 (Paper 1, protocolo v2) foi selado em 27/12 em Mac + VPS de Pesquisa, com manifesto
  `paper/publication/ipm/data/rc5/LASTRO-MANIFEST-2026-12-27.json`; os demais estudos de dezembro (LME-S, leg-ablation,
  BEAM) seguem só na VPS de Pesquisa (decisão do Toto, 14/12).

### Stack, interfaces e schema (referência)

- TypeScript, better-sqlite3, FTS5, sqlite-vec, Gemini embeddings (3072d), inotifywait. Na VPS:
  `/root/.openclaw/workspace/tools/nox-mem/`; a plataforma está em `~/Claude/Projetos/openclaw-vps/infra/CLAUDE.md`.
- **CLI:** o entry point é `dist/index.js` (`package.json.bin`), não `cli.js`. Entity file: `nox-mem ingest-entity <file>`.
- **HTTP:** porta `NOX_API_PORT` (18802); `/api/{health,search,brief,answer,kg,kg/path,agents,cross-kg,reflect,procedures}`.
- **Schema:** `retention_days` tipado pela tabela canônica do código (`NULL` = nunca decai: feedback, person, distilled);
  `pain` 0,1–1,0 (default 0,2); `section` + `section_boost` (compiled 2,0 · frontmatter 1,5 · timeline 0,8 · legado 1,0).
  Saliência v2 aditiva: 0,55·importância + 0,15·recência + 0,10·dor + 0,20·acesso. O trigger `trg_chunks_delete_cascade`
  limpa os vetores ao apagar chunk: não remover.
- **Entity file:** `memory/entities/<type>/<slug>.md` = frontmatter + compiled + timeline; `ingestFile()` roteia para
  `ingestEntityFile()` sozinho (sem ele, a ingestão genérica zera `section`/`retention`).
- ⚠️ **O watcher ignora arquivo apagado:** tirar o arquivo do disco não tira o chunk do banco.
- **KG, duas vias de manutenção:** `kg-build --limit` (LLM, descobre relação nova, amostrado) e `kg-confirm` (mantém a
  relação existente por `evidence_chunk_id`, exaustivo, sem LLM). Embeddings: `gemini-embedding-001`.

## Regras críticas (memoria-only)

Regras da plataforma OpenClaw: `~/Claude/Projetos/openclaw-vps/infra/CLAUDE.md`. Detalhe das regras 6–13:
`docs/REGRAS-CRITICAS.md`.

1. **Antes de rodar o CLI `nox-mem` em SSH, cron ou script:** `set -a; source /root/.openclaw/.env; set +a`. Sem isso,
   `vectorize` e `kg-extract` falham calados («Done: 0 embedded, N errors» na última linha).
2. **Conferir o estado real depois de operação de memória:**
   `curl http://127.0.0.1:18802/api/health | jq .vectorCoverage` e confirmar `embedded == total`. Nunca confiar na
   última linha do CLI.
3. **Modelo Gemini padrão: `gemini/gemini-2.5-flash-lite`.** Nunca `gemini-2.5-flash` (a cota de 3M/dia estoura) nem
   `gemini-2.0-flash` (desligado em 01/06). Extração do KG pode usar `gemini-2.5-flash` enquanto o volume for baixo.
4. **`nox-mem-api` escuta em :18802** (o Chrome ocupa a 18800). Nunca fixar a porta: ler `NOX_API_PORT` do `.env`.
5. **Mudança de ranking ou scoring nunca entra em commit de «fix».** É feature: prefixo `tune(search):` ou
   `feat(search):`. Boost aditivo; multiplicativo empilhável é veneno (incidente v3.4).
6. **Operação destrutiva em chunks só com `--dry-run` ou snapshot atômico.** `reindex`, `consolidate`, `compact`,
   `crystallize` e `kg-prune` em produção: `--dry-run` (preview em JSON, não muta) ou `withOpAudit()` (snapshot em
   `/var/backups/nox-mem/pre-op/`, retenção de **5 dias**, número no `prune-pre-op-snapshots.sh`). O backup diário das
   03:00 não conta como pré-op. Restaurar só por `safeRestore()` (`src/lib/op-audit.ts`), nunca `cp` do snapshot (WAL
   velho corrompe). `NOX_ALLOW_NO_SNAPSHOT=1` só quando o snapshot falhou por causa conhecida. `ops_audit` é
   append-only; status válidos: `started`, `success`, `failed`, `crashed`.
   **Validação pós-op, duas pernas:** `compiled == frontmatter` (pega dano desigual) **e** `compiled` pós-op ≥ pré-op
   (pega dano uniforme); número absoluto não entra no predicado. Medir no banco vivo (`NOX_DB_PATH`), nunca em
   `epochs/` (rotação desligada em 26/10); `sqlite3` num caminho inexistente cria banco vazio e responde
   `no such table: chunks`.

   ```sh
   sqlite3 -readonly /root/.openclaw/workspace/tools/nox-mem/nox-mem.db \
     "SELECT (SELECT COUNT(*) FROM chunks WHERE section='compiled'),
             (SELECT COUNT(*) FROM chunks WHERE section='frontmatter');"
   ```

7. **Nunca `sed -i` em arquivo `.db`:** corrompe as páginas do SQLite. Filtrar antes:
   `grep -rl … | grep -E '\.(json|md|sh|txt|jsonl|env)$'`.
8. **«Coluna sem escritor» não se prova por `grep`.** Censo válido: `COUNT(DISTINCT col)` numa janela **posterior** à
   morte suspeita (≤ 1 ⇒ sem escritor), cruzado com a lista de colunas da `INSERT` extraída do fonte; «última escrita»
   exclui o `DEFAULT`. Não atribuir a morte a um commit sem comparar horários (buraco na série = deploy ou restart).
9. **Guarda cujo predicado exige o dado que falta não vê a falta do dado.** Antes de aceitar um `nothing to do`: em
   que estado do mundo este guarda ficaria calado por não ter o dado, e não por não haver problema? Se esse estado
   existe, ele precisa de perna própria. Tabelas que deveriam estar em bijeção: medir `A \ B` **e** `B \ A`.
10. **vec0: o índice é a ÚNICA cópia dos embeddings.** Não há tabela de reconstrução; refazer custa Gemini. Toda
    operação no índice leva snapshot atômico, sem exceção. No better-sqlite3, o rowid só passa como `BigInt`.
11. **Reempacotar o índice vec0 cortou 33% da latência de busca** (668 → 447 ms, medido em cópia, 28/08). Ao medir
    latência: as duas tabelas no mesmo arquivo, A/B intercalado, aquecimento descartado, mediana, e conferir que a
    resposta não muda.
12. **Coluna existir no schema não autoriza escrevê-la:** ler o comentário do `CREATE` antes. `search_telemetry.query_text`
    **não** se grava (privacidade; um teste exige a ausência). Ausência deliberada precisa de teste que a proteja.
13. **O lastro dos papers vive fora do git, e apagar «cache» pode apagar o paper.** Saídas que o manuscrito cita
    (ex.: `eval/q4-comparison/output/rc4/`) não estão versionadas e a corrida não se repete igual. Antes de apagar peso
    não versionado: `python3 scripts/classifica-peso-nao-versionado.py` (classifica por custo de refazer, nunca pelo
    nome do diretório). Guardas: `manifesto-lastro.py`, `censo-lastro-do-manuscrito.py`, `guarda-blob-grande.sh` (CI
    `guarda-lastro.yml`) e `verifica-backup-lastro.sh` (launchd 09h40, recibo datado). O host remoto vem só de
    `NOX_LASTRO_HOST`. Em script chamado pelo launchd, nada de `timeout` (vem do Homebrew, fora do `PATH` do launchd).

## Convenções

- Commit direto na `main` só para doc e config, com pathspec; código vai num `wt new` → PR. Conventional Commits;
  scoring é `tune(search):`/`feat(search):` (regra 5).
- O repo é **público**: o `privacy-gate` do pre-commit barra termo privado (nome de host, de job interno etc.). Host só
  por variável de ambiente, nunca em arquivo versionado.
- Doc que cita commit ou arquivo de paper: rodar `python3 tools/provenance.py --check <dir>` em todo diretório com
  `PROVENANCE.json` antes do commit, e citar só commit que está na `main` (o squash troca o hash).
- Artefato de pesquisa (manuscrito, protocolo, nota, corpo de PR) em inglês; conversa e docs operacionais em PT-BR.
- Estudo novo: protocolo congelado antes da primeira chamada pontuada (ex.: `eval/memory-utility/PROTOCOL.md`,
  `eval/ruler-v4/PROTOCOL.md`). **Estudo e paper novos passam pelos gates G1 (antes de rodar) e G2 (antes de submeter)
  de `docs/LICOES-IPM-2026-12-27.md`** (rejeição do Paper 1 no IP&M; 15 erros catalogados, cada um com a regra que o impede).
- Módulos respeitam `OPENCLAW_WORKSPACE`; busca híbrida é o padrão (`--no-hybrid` para desligar).
- Reescrita grande deste arquivo: conferir com o piloto do workspace antes do commit,
  `~/Claude/scripts/claude-md-piloto.sh <atual.md> CLAUDE.md tools/claude-md-piloto/cenarios.tsv "classifica-peso-nao-versionado" m_lastro`
  (passou em 19/12 com 8 cenários × 3 amostras).
