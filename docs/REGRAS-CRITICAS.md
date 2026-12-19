# Regras críticas do nox-mem — detalhe

> O `CLAUDE.md` da raiz traz cada regra em versão curta e aponta para cá. Este arquivo guarda o detalhe das regras
> 6 a 13: as medições, os mapas, os incidentes e os porquês. O texto abaixo foi movido do `CLAUDE.md` em 2026-12-19
> **sem edição**; as datas e números são os de cada regra, não de hoje. Ao atualizar uma regra, mude aqui e na versão
> curta do `CLAUDE.md`.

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
