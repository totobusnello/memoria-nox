# nox-mem — Incident Log

> Histórico de incidents do **nox-mem core** (chunks, vectorize, reindex, schema migration, semantic layer) e **graph-memory plugin** (KG extract/recall, plugin custom v1.5.8). Incidents de plataforma OpenClaw (gateway, fratricide, RelayPlane, credentials) ficam em `~/Claude/Projetos/openclaw-vps/infra/docs/INCIDENTS.md`.

## início não estabelecido → descoberto 2026-12-13 — o `access_count` contava os candidatos das pernas antes da fusão: 99,7% do histórico é artefato

### Severity: yellow — a busca funciona; o termo de acesso da saliência (20%, modo `active`) e a promoção à faixa `core` foram decididos pelo artefato

### TL;DR

- **Causa.** `recordAccess` somava um acesso a todo candidato de cada perna (FTS e densa) ANTES da fusão, e as buscas
  de duplicata do ingest/consolidate e as corridas de avaliação também contavam como acesso.
- **Descoberta.** 13/12, nas checagens rápidas da frente de ganhos: o top 1% dos chunks concentrava 53,5% dos acessos.
- **Tamanho** (19/12, só leitura, banco vivo): 256.987 acessos acumulados contra 722 vindos das 125 buscas reais desde
  2026-10-14 02:39:47 UTC, a primeira linha da telemetria que diz quem buscou, em 460 chunks.
- **Efeito.** Nenhum dos 20 chunks de maior saliência continua no top 20 depois da correção, e o brief escolhe por
  saliência. A avaliação de faixas (`evaluateTiers`, hoje pela fase 5 do `nightly-maintenance.sh`, segundas) promoveu 3.420 chunks a
  `core` (`retention_days` NULL: nunca decaem); só 3 têm 10 ou mais acessos reais. A promoção continua até o deploy
  (431 dos `core` foram criados depois de 01/11).
- **Conserto** (rascunhos, deploy só depois da janela do F0, 17/01/2027): nox-workspace#89 e nox-mem#83 contam só os
  ids que a busca devolve, uma vez por busca; o `answer` conta só o topK que usa. O histórico é reconstruído pela
  telemetria (D80) e a faixa `core` é rebaixada pela regra do próprio código na mesma operação (D81), com
  `rebuild-access-from-telemetry.mjs --rebaixar-core`.
- **Depois do deploy** (D81): a fase 5 segue rodando (decisão do Toto); com as contagens reais ela manda 8.450 chunks
  `working` para `peripheral` e 62 decisões para a revisão semanal do Nox. O `evaluateTiers` passou a devolver a
  retenção ao rebaixar `core` (nox-workspace#89 `0bd6a1ad`, nox-mem#83 `cfa9582`); antes, um chunk promovido nunca
  mais decaía.

### Lições

- Contador que alimenta ranking precisa de teste que prove O QUE ele conta (os ids finais, uma vez), não só que sobe.
- «Job desligado» no gateway não prova que a operação parou: em 19/12 a avaliação de faixas foi dada como desligada
  por ~20 min, e ela roda pelo `nightly-maintenance.sh`. Procurar pelo comando nos scripts do cron, não pelo nome do job.

## 2026-11-17 → 2026-12-13 — as `instructions` T2 do MCP sumiram da produção num rebuild a partir do `src`

### Severity: yellow — busca intacta; as sessões do Claude Code perderam o texto que diz quando consultar a memória (a intervenção medida no eval da skill: +0,46 na taxa de acerto)

### TL;DR
- **Causa.** O deploy de 08/11 (nox-mem 3.9, texto T2) mexeu só no `dist/` servido:
  `dist/mcp-server.js` `850dbf8d…→c2ebcf50…` e um `dist/mcp-instructions.js` novo. O `src` do fork
  (nox-workspace) nunca recebeu o módulo. Um rebuild completo posterior (`tsc`) regenerou
  `dist/mcp-server.js` a partir do `src`: em 13/12 o arquivo servido era `850dbf8d…`, **byte a byte o
  de antes de 08/11**, e `dist/mcp-instructions.js` ficou órfão no disco.
- **Desde quando.** **2026-11-17 14:24 UTC** (correção do mesmo dia, pelos transcripts do Mac: o bloco
  `mcp_instructions_delta`, 1.761 caracteres, aparece na última sessão iniciada às 14:24 UTC de 17/11 e em
  nenhuma iniciada depois até 12/12; `eval/memory-utility/PROTOCOL.md` v2 §9, PR #817). A primeira versão
  desta entrada dizia «no mais tardar 25/11 11:31 UTC», a hora em que o cache de handshake do shim do Mac
  foi gravado já sem o campo. O `src` do fork mudou em 13, 14, 15, 16 e 22/11; qual rebuild
  derrubou o texto não está estabelecido. O rebuild de 30/11 (#86), hipótese de partida, foi o
  último a reproduzir a perda, não o primeiro.
- **Impacto.** Sessões do Claude Code iniciadas entre a perda e 13/12 sem o texto T2. Agentes do
  gateway não afetados: seguem com `NOX_MEM_INSTRUCTIONS=off` no `openclaw.json` (decisão de 08/11).
  A medição de uso real de 15/11 (P 0,053) **não** foi afetada: as 18 sessões da janela dela ainda em
  disco tinham o texto (a perda é posterior, 17/11). Entre 17/11 e 13/12, sem o texto, o dono buscou em
  1 de 88 sessões e os workers em 0 de 334 (mesmo §9, predicados ad hoc).

### Por que nenhum instrumento viu
- O teste byte a byte do texto vivia só no pacote npm, não no repo que é buildado para produção.
  O rebuild saía verde e reproduzia fielmente um `dist` sem o campo.
- O shim responde `initialize` do **cache** e só o regrava quando sobe um remoto num `tools/call`.
  Sem o texto as sessões quase não buscam, então o cache sem o campo ficou 18 dias sem ser regravado.

### Fix (13/12)
- nox-workspace#88 (`8998a92c`): `src/mcp-instructions.ts` idêntico ao v3.11.6, fiação no
  `initialize` e os testes byte a byte dos textos T2 e T. O build de `origin/main` reproduz os 788
  arquivos servidos byte a byte; com o fix, só `mcp-server.js` e `mcp-instructions.js` mudam.
- Deploy 14:34:57 UTC só desses dois arquivos (`30df262b…`, `98645236…`), com backups
  `*.bak-2026-12-13` (`850dbf8d…`, `b53697af…`) no `dist/`. Sem restart, sem git no host: o `src`
  chega lá pelo merge de `origin/main` que o `git-backup.sh` faz às 02:00 UTC.
- Verificado com spawn igual ao do shim: `instructions` presente, 1.750 chars, sha256 igual ao
  esperado (literal medido + escopo de produção, calculado sem o JS deployado); `tools/list` idêntico
  (21 tools); com `off`, sem o campo. Cache do shim regravado (backup `handshake.json.bak-2026-12-13`)
  e conferido por um shim novo.

### Aprendizados
- Patch só no `dist` se perde no próximo build a partir do `src`. Em fork, o PR no `src` vem
  primeiro, mesmo quando o deploy copia só o `dist`.
- Comportamento medido precisa de teste no repo que gera o artefato de produção, não só no upstream.
- Com cache entre servidor e cliente, conferir no cliente: servidor certo não prova que o cliente
  recebe.

## 2026-09-29 — três vigias calados: um nunca rodou, um rodava sem função, um testava uma query deformada

### Severity: yellow — nenhuma degradação de serviço; o custo é que dois guardas ficaram meses sem cobrir nada, e um terceiro quebrou por causa de um conserto nosso

### TL;DR
Auditoria dos 39 crons da produção, feita depois de um achado ao acaso:

1. **`nox-decay-watch.sh` nunca rodou.** Criado em 26/07 depois do KG cair 97% sem alarme,
   o cron redirecionava para `/var/log/nox-mem/decay-watch.log`, e `/var/log/nox-mem` não
   existia. O shell abre o redirect **antes** de executar o comando; falha, e o script — cujo
   `mkdir -p` criaria o diretório — nem começa. `journalctl -u cron` mostrava `CMD (...)` todo
   dia, o que parece execução e não é. Nenhum `decay-watch.jsonl` existia.
2. **`seh-report-daily.sh` rodava sem função desde 19/05.** O comando `nox-mem seh-report`
   saiu do CLI no reparo de 19/05 (`7fdaab4f`); além disso o `nox-mem` não está no `PATH` do
   cron (`/usr/bin:/bin`) e o `set -e` saía antes de o script gravar o próprio log.
3. **O semantic-canary testava uma query deformada desde sempre.** Ele manda a query por
   `curl --data-urlencode` (espaço vira `+`), e a API lia `+` como literal: a query chegava
   como `como+funciona+a+memória+…`, com 0 entidades para o vault-facts. O conserto do parser
   (nox-workspace#51, 19:50 UTC) fez a query chegar certa; o vault-facts (`active` desde 19/08)
   casou 2 entidades e a resposta virou `{results, vaultFacts}`, que o canário não aceitava —
   `FORMAT_ERROR` às 20:16 UTC, 26 min depois do deploy.

### Por que nenhum instrumento viu
Nos três casos o sinal de "está rodando" existia e mentia: a linha `CMD` do cron (1 e 2) e o
verde do canário (3). O smoke que fiz depois do deploy #51 aceitava os dois formatos de
resposta (`d.get("results", d)`), então não podia ver a mudança de contrato que o consumidor
rejeitava.

### Fix
1. `mkdir -p /var/log/nox-mem` + uma execução manual (baseline pós-limpeza). Em 30/09 06:13
   rodou sozinho: "nenhum decaimento acima do limiar".
2. Cron apagado (decisão do Toto), script e log removidos; espelho em openclaw-vps#37.
3. Parser do canário aceita os dois formatos (VPS + openclaw-vps#36). Distribuição passou de
   semantic 8 / fts 2 para 4 / 6; o único gatilho é `semantic=0`.

Na mesma auditoria: `bvv-extract` (Kaption/Mac 404 desde 19/06) apagado, e o
`crontab-rebuild.sh` ainda trazia as 7 linhas `p2-` do ensaio encerrado — rodá-lo teria
religado o P2. Aplicador, runbook e crontab vivo agora batem 37/37.

### Aprendizados
- Auditar cron pela **saída** (o arquivo existe e cresce?), não pela linha `CMD` do journal.
- Consertar parsing/encoding de uma API muda o que os consumidores automatizados recebem:
  listar os consumidores (`grep -rl "api/<rota>"` em scripts e crons) e rodar **cada um**
  contra o deploy, com o parser **dele**. Smoke que tolera formato não detecta mudança de formato.

---

## 2026-09-03 06:00 → descoberto 2026-09-08 (5 dias) — o serving servia um corpus DELETADO, vivo só pelo descritor de arquivo

### Severity: yellow — zero degradação de serviço; o custo é que 5 dias de exposição do ensaio saíram de um corpus congelado, e a inferência óbvia sobre o RED de composição estava invertida

### TL;DR
O `nox-mem-api` mantinha aberto o `fd` 26 sobre
`/var/lib/nox-mem/epochs/e20260903T060001Z.db`, marcado **`(deleted)`** em
`/proc/<PID>/fd`. O symlink `current.db` foi repontado nos dias seguintes e o arquivo
antigo foi podado; o processo resolveu o symlink **uma vez**, no `open()`, e seguiu
lendo aquele inode. `inode_fd=553124` contra `inode_link=524930`.

Consequência medida: o corpus que o serving via estava parado em
`MAX(created_at) = 2026-08-24` — **5 dias** de defasagem, com `/api/health` em 200 e
nenhum alerta disparando, porque **nenhum guarda comparava o inode aberto com o link**.

### Por que nenhum instrumento viu
Mesma família da regra 9 do `CLAUDE.md`: os guardas existentes leem o corpus **pelo
caminho** (`current.db`), que estava correto. O predicado deles nunca podia divergir,
porque não olhava o que o processo tinha em mãos. O gatilho de saturação, em
particular, passa `--corpus current.db` — que **não é** o que o serving lê.

### Delimitação — o que isto NÃO invalida
Os snapshots de 03/09 a 07/09 são **equivalentes em conteúdo** (67 187 chunks,
`MAX(created_at) = 2026-08-24`, `agentFresh = 0`). A divergência começa **exatamente**
no snapshot de 08/09 (67 606 / 2026-09-08 / 253 chunks de sessão).

⇒ Os vereditos de dose **até o epoch 09-06 seguem válidos**. O que a falha invalida é
o RED de composição de 08/09 e a medição que ele abortou. Sem essa delimitação, a
conclusão fácil descartaria 5 epochs íntegros.

⚠️ Isto **corrige** o §10.7 e o §10.5 do `paper2-interventional/DEVIATIONS-FOR-PAPER.md`.
A correção entrou como **§10.10**, com banner nas seções antigas — não apagando-as.

### Fix
1. **Corpus recuperado pelo `fd` ANTES de qualquer restart**:
   `cat /proc/<PID>/fd/26 > copia.db`, `quick_check = ok`, 1 254 526 976 B, em
   `/var/lib/nox-mem/p2/corpus-SERVING-REAL-e20260903-recuperado.db`. Um restart teria
   destruído o único exemplar do que foi efetivamente servido.
2. **`gatilho-corpus-alinhado.sh`** (cron `39 * * * *`, teto 3 no morning report) —
   compara o inode aberto pelo processo com o `current.db`; a perna RED
   `corpus-DELETADO-e-vivo-so-pelo-fd` já vem com a ação de recuperação escrita.
3. **Restart agendado para a fronteira**, não imediato — **`2026-09-10 09:00Z`**
   (corrigido em 09/09: a data 15/09 supunha que `agentFresh` voltaria a zero por
   expiração, e a ingestão de sessões é por *hook* dirigido por atividade de agente
   ⇒ não volta. Ver §10.11 do `DEVIATIONS-FOR-PAPER.md`), com 5
   pré-condições que abortam. Motivo em `docs/HANDOFF.md` (2026-09-08 tarde).

### Aprendizados
- **Processo longo pode servir de um snapshot que já foi podado.** Diagnóstico:
  `ls -l /proc/$PID/fd | grep deleted`. E a ordem importa — **recuperar com `cat`
  antes** de reiniciar, senão o dado morre com o processo.
- **Guarda que lê pelo caminho não pode ver divergência de inode.** Quando há duas
  representações do mesmo recurso (link e descritor), o guarda tem de comparar **as
  duas**, não reler a que já está certa.
- **`/api/health` em 200 não é evidência de corpus atual** — ele responde do inode
  aberto, e o inode aberto responde bem.

### Seguimento 2026-09-14 — o fix agendado NUNCA RODOU, e ninguém soube por 4 dias

O item 3 do Fix diz "restart agendado para a fronteira — `2026-09-10 09:00Z`". O cron
existia (`crontab.bak-20260909T100533Z`, linha 61) e foi **apagado** em
`2026-09-09 17:44:52Z` — ~15 h antes de disparar — pela edição que acrescentou
`p2-heartbeat`, `p2-desliga-dose` e `p2-coorte`. O `diff` contra o backup mostra a
linha 61 **substituída** pelas três novas.

Provas de que não rodou, não de que "talvez não tenha rodado":

| evidência | valor |
|---|---|
| `stat -c %y /var/spool/cron/crontabs/root` | `2026-09-09 17:44:52Z` |
| `journalctl -u cron` em 10/09 09:00Z | só `health-probe` e `canary-bundle` |
| uptime do `nox-mem-api` | `Thu Sep 3 17:23:29`, fd 26 ainda `(deleted)` |
| `grep -rl restart-realinha /etc/cron*`, `atq`, `systemctl list-timers` | nada |

⇒ O corpus servido ficou congelado **11 dias** (03/09 → 14/09), não 5. A defasagem é
homogênea: todos os epochs do ensaio foram servidos do mesmo inode.

**A classe:** um agendamento que some não falha, não aborta e não deixa recibo —
*"ainda não chegou a hora"* e *"não existe mais"* têm a mesma saída. Um documento que
promete evento futuro envelhece para afirmação falsa sem nada disparar. Interrogar o
**agendador** (`crontab -l`, `atq`, `list-timers`), nunca o documento. E ao editar
crontab que contém one-shot, `diff` contra o backup: a linha de 1 evento é a que a
reescrita perde.

**Decisão:** não reiniciar. O realinhamento passou a ser o `systemctl restart` que o
`desliga-dose-p2.sh` já faz em `2026-09-21 09:43Z` — depois do epoch de 09-20 fechar.
Ver `docs/DECISIONS.md` (D-2026-09-14) e `docs/HANDOFF.md`.

**Mitigação do ruído:** os dois gatilhos que leem `current.db` passaram a rebaixar
RED→YELLOW quando o serving lê outro inode (PR #539). Não silencia — a contagem segue
na linha, com `alinhamento_do_serving=` e `rebaixado=` explícitos; `indeterminada`
mantém RED.

### ✅ FECHADO em 2026-09-21 09:43:06Z — 18 dias aberto

O realinhamento veio do `systemctl restart` que o `desliga-dose-p2.sh` faz por conta
própria ao desarmar a dose, como decidido em D-2026-09-14 — nenhuma ação manual. Verificado
no mesmo dia: `fd` 26 → `/var/lib/nox-mem/epochs/e20260921T060001Z.db`, **sem** a marca
`(deleted)`, e o `gatilho-corpus-alinhado` passou a GREEN.

**Custo total, agora mensurável:** 03/09 17:23 → 21/09 09:43 — **18 dias** servindo do
inode `e20260903T060001Z.db`. Isso cobre **toda** a janela do ensaio P2, o que é o desenho
que se escolheu deliberadamente (um regime de corpus, não dois) e não um dano: a defasagem
ficou conhecida, datada e declarável no §10.10.

⚠️ **O que este incident deixou, e que não se fecha com ele:** dos 18 dias, 11 só existiram
porque o one-shot de realinhamento de 10/09 **foi apagado do crontab** 15 h antes de
disparar — «ainda não é hora» e «não existe mais» produzem a mesma saída. A lição é do
crontab, não do `fd`, e continua a valer: interrogar `crontab -l`, nunca o documento que
diz que a tarefa existe.

---

## 2026-09-01 04:52 → 11:07 UTC — Seis RED do canário com a camada semântica intacta: a assinatura `total=2/semantic=0/fts=0` NÃO é diagnóstica

### Severity: yellow — zero degradação de serviço; o custo foi ruído de alerta, `vectorize` desnecessário 2×/hora e uma lição anterior que se provou incompleta

### TL;DR
`semantic-canary.sh` disparou seis RED num dia, todos com `semantic=0 / total=2 / fts=0`. A busca esteve **saudável o tempo todo** — cobertura 67.187/67.187, zero órfãos, e a mesma query rodada à mão devolvia `semantic=8 / fts=2`. A causa estava no próprio canário: `search.ts:701` marca `match_type: "hybrid"` quando o chunk vem das **duas** listas (FTS *e* semântica), e o canário contava só `== "semantic"`. Quando a sobreposição é total, todo resultado vira `hybrid`, ele lê `semantic=0` e declara a camada caída. O predicado correto já existia dez linhas adiante, em `search.ts:711`.

### ⚠️ Corrige o aprendizado de 2026-08-17

Aquela entrada (mais abaixo) registrou que `total=2/semantic=0/fts=0` "é a assinatura de *Gemini rejeitando toda chamada*". **Não é.** A mesma assinatura tem pelo menos duas causas, e distingui-las exige ler a **mensagem** do 429, não a forma do resultado:

| data | mensagem no journal | causa | Gemini |
|---|---|---|---|
| 2026-08-17 | `Your prepayment credits are depleted` | saldo prepago zerado | de fato recusando |
| 2026-09-01 | `Quota exceeded … requests_per_minute_per_base_model` | rate limit transitório, **retryado com sucesso** | funcionando |

Em 01/09 seis sondas seguidas devolveram o resultado correto, **incluindo as três que registraram 429** — o `fetchWithRetry` (de `2026-05-04-noxmem-429-false-auto-heals`, infra) absorve. O 429 era ruído; o RED vinha do bug de classificação.

A incoerência que denunciava isso desde 17/08, e que ninguém perseguiu: `total=2` com `semantic=0` **e** `fts=0`. Dois resultados e nenhum classificado só é possível se o classificador não conhece o rótulo que eles carregam. Um `total>0` com todas as categorias zeradas nunca é "camada caída" — é partição incompleta.

### Fix
Aplicado na VPS e propagado à fonte de deploy:
1. `parse_summary` conta `hybrid` como semântica **e** como fts;
2. **COVERAGE-GATE** antes do `vectorize` do self-heal — com `embedded == total` e `orphans == 0` não há o que vetorizar, e chamar o Gemini ali gasta a quota do mesmo provider que acabou de recusar (implementa em código a lição 4 de 04/05, escrita havia 4 meses e nunca convertida em guarda);
3. cron do canário `22,52` → `16,46`.

Validado por isolamento, não pela resposta viva — a resposta **alterna de forma** entre chamadas (`10 (8/2)` ou `2 (hybrid 2)`) e só a segunda dispara o falso RED, o que torna teste de mutação sobre saída ao vivo inconclusivo. `parse_summary` exercitada com JSON fixo: só-hybrid → não alerta; mistura → correto; **só-FTS → ainda alerta** (o guarda não ficou cego).

### Aprendizados
- **Um monitor que reimplementa um predicado do sistema que ele vigia é uma segunda implementação, e diverge.** Se o código vigiado já decide, o monitor chama ou copia literalmente — nunca reescreve "equivalente".
- **Assinatura de sintoma não é diagnóstico de causa.** Foi o que a entrada de 17/08 assumiu, e custou 6 falsos alarmes até alguém desconfiar da soma que não fechava.
- **Rodar o canário à mão notifica o Toto.** O RED das 11:02 fui eu que gerei, testando.
- Post-mortem completo, com os três erros de investigação: `openclaw-vps/infra/lessons/2026-09-01-canary-hybrid-false-red.md`.

---

## 2026-05-19 ~15:00 → descoberto 2026-08-27 (3,3 meses) — telemetria de busca por chunk emudeceu numa fronteira de deploy

### Severity: yellow — nenhuma degradação de serviço; perda é de OBSERVABILIDADE, e ela bloqueou uma medição do paper

### TL;DR
`search_telemetry.top_chunk_ids`, `top_scores` e `query_text` — o único instrumento
com identificação de chunk por busca — pararam de ser escritos em **2026-05-19
14:47:04 UTC**. A tabela continuou recebendo linhas (7 colunas), então nenhum alerta
disparou: `COUNT(*)` seguiu crescendo. Descoberto 3,3 meses depois, ao tentar
comparar as duas superfícies de exposição **dentro** de uma janela.

### Assinatura, e por que é deploy e não commit
A série tem um **buraco de 1h19** (última linha com ids às `14:47:04`, próxima linha
às `16:06:06`) e, a partir dele, nulo para sempre. O commit que removeu o `INSERT` de
23 colunas (`7fdaab4f`, *"eod: 2026-05-19 — nox-mem repair"*) é de **2026-05-20
01:03 UTC** — **dez horas depois**. Ele removeu código que **já estava mudo**.

⚠️ A primeira análise (27/08, manhã) culpou o commit, afirmou "13 colunas sem
escritor" e concluiu "sem `CUT` ⇒ regressão em bloco". As três caíram na medição
da noite: são **16** colunas, em **seis** instantes distintos, e num deles existe
`CUT` (`078ee2f9`, E05b reason-boost) ⇒ ali foi **retirada deliberada**. Ver regra 8
do `CLAUDE.md`.

### Consequência
- comparação brief-vs-busca **dentro de janela** é impossível até religar o escritor;
- `requesting_agent` nulo foi usado por engano como assinatura de origem — é nulo
  para **todos** desde 18/05. O teste válido para "isto é o canário do cron" é o
  **minuto do cron**: 325 de 343 linhas (**94,8%**) em janela fechada de 7 dias caem
  nos dois minutos por hora do `semantic-canary.sh`.

### Aprendizado
`COUNT(*)` crescendo não é prova de instrumento vivo. Instrumento por-coluna precisa
de guarda por-coluna, e o guarda tem de olhar **distintos numa janela recente** — não
"não-nulo" (o `DEFAULT` preenche) nem "distintos > 1" (o histórico infla).

---

## 2026-08-27 → aberto — 2.074 vetores inalcançáveis e invisíveis a TODOS os guardas

### Severity: yellow — não afeta busca (os vetores só ocupam espaço), mas a classe é invisível e pode crescer em silêncio

### TL;DR
`vec_chunks_rowids` (vetores válidos no índice vec0) = **69.261** contra
`vec_chunk_map` = **67.187**, com **zero** linhas de map cujo chunk não exista.
Logo **2.074** vetores válidos não têm linha no map: inalcançáveis pela busca e
imprunáveis pela ferramenta que existe para isso.

### Por que nenhum guarda vê
Os três medem a partir do **map**: `prune-orphan-vectors` varre
`FROM vec_chunk_map LEFT JOIN chunks`, `/api/health.vectorCoverage.orphans` é
`totalMap − embedded`, e o RED do morning report lê esse `orphans`. Um vetor que
perdeu a linha de map não pode aparecer em nenhum dos três — e todos reportam `0`.

### Origem: NÃO identificada
Nem o `prune` nem o `trg_chunks_delete_cascade` podem tê-los criado: os dois são
atômicos (`db.transaction` e trigger de statement). Candidatos históricos, nenhum
verificado: wipe+restore de 19/05, purga de 5,6 mil chunks de skills aposentadas em
04/06, migração por `VACUUM INTO` do A2 Tier 3.

### Mitigação em vigor
Contador de discrepância no morning report (`vec0 fora do map`), alarmando no
**crescimento** e não no valor — assim os 2.074 parados não viram amarelo
permanente, e crescimento fica visível. Se a diferença ficar estável, isso por si é
evidência de que o mecanismo morreu.

---

## 2026-08-17 12:22-15:07 (2h45) — Canário RED por crédito prepago Gemini esgotado (não corrupção)

### Severity: yellow — serviço nunca caiu, só degradou pra FTS-only; resolvido por recarga de saldo, sem mudança de código

### TL;DR
`semantic-canary.sh` (cron `22,52 * * * *`) começou a disparar `RED: semantic=0/total=2/fts=0` às 12:22 e repetiu a cada 30min até 15:07 (5+ alertas Discord). `/api/health` do banco principal seguia saudável o tempo todo (66.999 chunks, 66.995 embedded, 0 orphans) — não era wipe nem cascade órfão como os incidents de abril. `journalctl -u nox-mem-api` mostrou a causa real: todo `embedQuery` ao Gemini retornando **HTTP 429 `RESOURCE_EXHAUSTED` — "Your prepayment credits are depleted"**, um saldo prepago zerado na conta Google AI Studio vinculada à `GEMINI_API_KEY`, não o quota gratuito de 3M/d já documentado na regra #3 do CLAUDE.md.

### Por que o self-heal não pegou
O self-heal do canário chama `nox-mem vectorize`, que também depende do Gemini pra reembutir — mesma causa raiz, mesma falha. `SELF-HEAL: vectorize rc=0 out=` seguido de `FAILED — post-heal total=2 semantic=0` em todas as 6 tentativas: o `rc=0` é enganoso (o processo terminou sem erro fatal), mas `[VECTORIZE] Done: 0 embedded, 66995 skipped, 4 errors` mostra que nada novo foi embutido porque a API seguia recusando.

### Fix
Toto recarregou o saldo prepago no AI Studio. Confirmado por: (1) chamada `embedContent` direta via `curl` com a key isolada respondeu com vetor válido; (2) rerun manual do canário após limpar `/tmp/nox-canary-fail.stamp` → `OK: total=10 semantic=8 fts=2 orphans=0`. Nenhum código mudou.

### Aprendizado
- ~~`total=2/semantic=0/fts=0` … é a assinatura de "Gemini rejeitando toda chamada", não de dado corrompido~~ — ⚠️ **RETRATADO em 2026-09-01: essa assinatura NÃO é diagnóstica.** Ela também é produzida por um bug de classificação no próprio canário (não conhecia o rótulo `match_type: "hybrid"`), com o Gemini funcionando. Distinguir exige ler a **mensagem** do 429 — `prepayment credits are depleted` (billing, como aqui) contra `Quota exceeded … per_minute` (rate limit transitório, que o retry absorve). Ver a entrada de 2026-09-01 no topo deste arquivo. O que de fato denunciava algo errado, e passou batido aqui, é que `total=2` com `fts=0` **e** `semantic=0` é incoerente por construção: dois resultados e nenhum classificado.
- Self-heal que depende do MESMO provider que falhou não é self-heal — é retry disfarçado. Quando a causa é billing/quota externo, `vectorize` nunca vai corrigir sozinho; o alerta devia dizer isso explicitamente em vez de só "self-heal FAILED".
- `unreachable:18802` no debounce, isolado, não significa serviço fora do ar — foi timeout transitório enquanto `/api/health` respondia normal via curl direto. Confirmar sempre com um curl manual antes de assumir crash.

---

## 2026-08-14 (noite) — drift de modelo no painel: `api.z.ai` serve glm-5.3 para pedidos de glm-5.2

### Severity: orange — bug de coleta corrigido em minutos; a dúvida metodológica que ele expõe é permanente

### TL;DR
Ao rodar o painel sobre 30 episódios do censo do estrato A, o painelista `zhipu` devolveu **27 missing de 30**, com `quota: 0` — não era cota. (Os 30 foram adjudicados por um diagnóstico de lacuna que se revelou falso — ver §"Nota" no fim desta entrada. Sem esse erro, o drift abaixo teria passado despercebido.) Chamada crua à API revelou duas coisas: ela responde **`"model":"glm-5.3"`** a um pedido de `glm-5.2`, e o 5.3 emite bloco `"type":"thinking"` antes do texto. Com `max_tokens=300`, o thinking consome o orçamento e o JSON do veredito sai truncado (`{"verdict": "`) ou não sai.

### Fix
`zhipu` adicionado ao `MAX_TOKENS_OVERRIDE` (1500), exatamente como o `deepseek` já estava desde 11/08 — o código **já documentava esta armadilha em detalhe**, incluindo o paralelo com o Gemini ("200 OK com conteúdo vazio"). O padrão era conhecido; o que mudou foi qual painelista caiu nele.

### ⚠️ O problema que o fix não resolve
O campo `model` gravado em cada registro é **o que o script pede, não o que a API serve**. Os **3.348 vereditos do zhipu** já coletados (1.140 na peça 3 + 2.208 na extensão) dizem `glm-5.2` — e isso **não prova** que foram julgados por 5.2. O provider pode ter migrado a qualquer momento entre 30/07 e hoje, sem aviso e sem deixar rastro no nosso corpus.

Isto é precisamente o modo de falha que `PILOT-PROJECTION.md` §4 identifica ao justificar por que não fazer o censo completo dos 4.577: *"nesse prazo o `codex-cli` muda de versão sozinho… Drift de versão **dentro** de uma única adjudicação é pior que uma banda de ±1 época: significa episódios do mesmo corpus julgados por software diferente."* O desenho antecipou o risco para os CLIs e o mitigou encurtando a janela — mas a mesma exposição existia na API, e ali não havia mitigação nem detecção.

### O que fazer
1. **Gravar o modelo SERVIDO** (`response["model"]`) em cada registro, não apenas o pedido. Sem isso não há como detectar drift futuro nem auditar o passado.
2. Decidir como o Paper 2 declara o painel: hoje `EXTENSION-SEED-2026-08-11.md` afirma "zhipu (GLM-5.2)", afirmação que não é mais sustentável para vereditos coletados via API.
3. Considerar se isto altera o κ=0,8747 medido em 29/07 — ele foi calibrado sobre vereditos cuja versão de modelo agora é incerta.

Nada disto é decidível sem o item 1 rodando por um tempo.

### Nota — a lacuna que motivou a corrida não existia (yellow)
O `SIZING-2026-08-14.md` afirmava que o estrato A tinha "603 de 633 adjudicados, faltam 30". Contando por par único `(episode_id, panelist)`, eram **632 de 633**: faltava **1**. O erro veio de contar **linhas** de veredito em vez de pares únicos, num arquivo que continha **40 duplicatas** da corrida de 13/08 — o mesmo defeito que o patch de dedupe já havia corrigido dentro do `pilot_replay.py`, e que eu não apliquei à contagem feita à mão fora dele.

**A lição não é "conte direito".** É que uma correção aplicada ao código não se propaga sozinha às contagens ad-hoc feitas ao lado dele: enquanto o script deduplica, qualquer `wc -l` ou `Counter` escrito na mão continua vendo o corpus sujo. Depois de corrigir um defeito de duplicação, auditar **todo número derivado do mesmo arquivo**, não só o caminho corrigido.

Custo: ~123 chamadas de painel. Efeito do único episódio realmente novo: ICC 0,117534 → 0,116907 — nenhuma conclusão do sizing muda. Corpus consolidado em `verdicts-extensao-full-v2.jsonl` (6.627 pares únicos, sem duplicatas).

## 2026-08-13 (tarde) — corrida de adjudicação: dois processos na mesma fila, 40 episódios adjudicados em duplicata

### Severity: yellow — 40 chamadas desperdiçadas (2,7%), zero perda de dado, mas contaminação a corrigir antes do replay

### TL;DR
O loop automático da extensão Moonshot (`extensao-moonshot-loop.sh`) estava em `sleep` de cooldown. Assumindo que continuaria dormindo, disparei ciclos manuais em paralelo. O loop **acordou no meio** (ciclo 29, gravado 12:34Z) e leu o mesmo `extensao-moonshot-ainda-restante.jsonl` que o ciclo manual `m2` estava processando (gravado 12:36Z). Resultado: **40 episódios adjudicados duas vezes pelo mesmo painelista**.

### Root cause
`extensao-moonshot-ainda-restante.jsonl` é estado compartilhado **sem lock**. O padrão é read-modify-write: cada processo recalcula o restante, escreve o arquivo, e consome os N primeiros. Dois processos que leem antes de qualquer um gravar consomem o mesmo prefixo da fila. O script nunca previu concorrência porque só existia um consumidor.

Contribuiu: eu inferi "está dormindo" de um `ps` que mostrava `sleep 10800`, e tratei isso como garantia de que continuaria dormindo. Um `sleep` observado é um estado, não um contrato.

### O que funcionou
- **Namespace separado** (`cycle-m*` vs `cycle-29`): nenhum arquivo foi sobrescrito. O bug de 12/08, que custou ~110 vereditos, não se repetiu.
- **Sonda de 2 antes de cada ciclo**: quando a cota fechou às 13:37Z, a sonda voltou `{'quota': 2}` e a sequência abortou **antes** de queimar os 40 seguintes.
- **Idempotência por `episode_id`**: o `restante()` deduplica, então a duplicata não corrompeu a contabilidade do backlog.

### Impacto e correção
- 40 de 1.482 adjudicações (2,7%) desperdiçadas.
- **Contaminação medida (mesmo dia):** o pipeline **não** dedupa — `pilot_replay.carregar_verdicts()` agrega por `episode_id` sem `panelist` na chave. Resultado sobre o corpus real: **39 episódios ficaram com painel PAR** (4 votos), e **0 vereditos consolidados mudaram**. Os pares concordavam, então o voto duplo reforçou o mesmo lado sem nunca gerar o empate 2–2 que a maioria estrita resolveria em silêncio para `not_failure`. ⚠️ Benigno **por acaso, não por desenho**: a premissa "painel ímpar, sem empate por construção" foi violada em 39 episódios e só não causou dano porque a estabilidade intra-painelista era alta ali. Correção (dedupe por `(episode_id, panelist)`, mantendo o cronologicamente anterior) segue necessária e está pendente de aprovação — patch no pipeline de análise de estudo pré-registrado não se aplica sem decisão explícita.
- Regra de desduplicação (independente de conteúdo): manter a adjudicação cronologicamente anterior. Ver `paper2-interventional/STABILITY-TEST.md` §6, incluindo a declaração de que a regra foi escrita após inspeção dos dados.

### Achado inesperado
Os 40 pares dão a única medida de **estabilidade intra-painelista** que o projeto tem: mesmo modelo, mesmo `prompt_sha256`, execuções independentes → **39 concordam, 1 diverge** (`failure` vs `abstain`). É a premissa que o κ do painel assume e nunca testou. n=40 e amostra contígua tornam o número não-publicável como está; o teste desenhado para convertê-lo em estimativa (n=100, sorteio semeado por beacon drand declarado antes de existir) está em `paper2-interventional/STABILITY-TEST.md`.

### Prevenção
- Loop automático parado às 13:39:59Z; daqui pra frente, **um consumidor por vez**.
- Antes de reativar: lockfile (`flock`) em torno do read-modify-write do `ainda-restante.jsonl`, ou consumo por claim atômico em vez de prefixo de fila.

Memória: `[[feedback_safety_probe_output_is_paid_work]]`.

## 2026-06-22 (manhã) — morning report 1 RED: órfão de vetor pós-`compact` (cascade trigger falhou em 1/854)

**Severidade:** muito baixa (cosmético; zero impacto funcional, zero perda). **Detecção:** morning report → `🔴 vectorCoverage: 1 orphans (cascade trigger failed?)`; Toto reportou via screenshot de manhã.

**Root cause:** o cron `compact` (consolidação) rodou 02:04 BRT e transformou **854 chunks → 20 summaries** (`ops_audit` status success, com snapshot pre-op próprio `compact-main-20260622020401-…db`). Ao deletar os 854 originais, o trigger `trg_chunks_delete_cascade` limpou `vec_chunks`+`vec_chunk_map` de 853, mas **deixou 1 row órfã**: `vec_chunk_map(chunk_id=266020, vec_rowid=176388)` apontando pra chunk inexistente (1/854 = 0,1%). A métrica `embeddingOrphans = max(0, totalMap − embedded)` (api-server.ts §158) capturou esse 1. **Benigno:** a busca faz JOIN `vec_chunk_map→chunks`, então um vetor cujo chunk não existe **nunca aparece num resultado**. (Os 24 chunks tipo-1 "sem vetor" no mesmo report eram `memory/obra-bvv-log.md` ingerido às 10:03 — transitório, catch-up vectorize 4/4h fechou; não eram o RED.) **NÃO relacionado** ao flip `NOX_BRIEF_DIVERSITY=active` de 21/06 (o brief só lê chunks e escreve em `brief_log`).

**Fix (autorizado, regra #6 — snapshot atômico antes):** script node com better-sqlite3 + `sqliteVec.load()` (vec0 não abre no python/sqlite3 CLI puro — lição recorrente). Sequência: pré-validação (chunk 266020 não existe + vec_rowid 176388 mapeado SÓ ao órfão) → `db.backup()` 1.57GB em `/var/backups/nox-mem/pre-op/orphan-cleanup-main-…db` → `DELETE FROM vec_chunks WHERE rowid=176388; DELETE FROM vec_chunk_map WHERE chunk_id=266020` em transação → verificação `health.vectorCoverage.orphans = 0` ✓.

**Lições:**
1. **`compact` pode deixar órfão de vetor ocasional** (1/854 observado). Benigno, mas se recorrer 1-por-compact toda noite, instrumentar o cascade ou adicionar sweep de órfãos pós-compact. Watchpoint: report de 23/06.
2. **Script de manutenção em `tools/nox-mem/` tem que ser `.cjs`** (`package.json` é `"type":"module"`) **e rodar de dentro do dir** (require resolve pelo path do script, não pelo cwd — `/tmp` não acha `better-sqlite3`).
3. **Vec0 só via better-sqlite3 + sqliteVec.load** — confirmado de novo (mesmo padrão do cleanup 2026-06-04).

**Nota lateral (não-memoria, contido):** durante o setup do gate `active`, um `crontab -l | sed '…#…' | crontab -` **zerou o crontab** (sed abortou no delimitador `#` → pipe vazio sobrescreveu). Restaurado do backup `/tmp/ct.bak` em segundos (0 perda). Lição cross-project: [[feedback_never_pipe_transform_into_overwrite]].

---

## 2026-06-04 (noite) — Semantic layer down: créditos prepaid Gemini esgotados

**Severidade:** média (degradação semântica ~1h40, zero perda de dado). **Detecção:** canary semântico (`semantic-canary.sh`, :22/:52) → Discord #nox-chief-of-staff às 18:22; Toto reportou via screenshot 19:30.

**Timeline:** 17:52 OK → 18:22 primeiro RED (`total=2 semantic=0 fts=0` + self-heal FAILED `20 errors`) → 19:39 root cause confirmado (`429 RESOURCE_EXHAUSTED: prepayment credits depleted` em TODAS as 3 keys do .env) → 19:52 key nova do projeto com saldo → 19:56 GREEN (`total=10 semantic=8`).

**Root cause:** créditos prepaid do(s) projeto(s) Google esgotados — queimados majoritariamente pela vetorização do bulk import de jun (~34k chunks × 3072d, dos quais 5.6k eram lixo `_retired` já removido). NÃO relacionado à limpeza de corpus do mesmo dia (KNN local validado saudável durante o diagnóstico).

**Lições:**
1. **Key nova não recarrega saldo** — crédito prepaid é por PROJETO; rotacionar key no mesmo projeto = mesmo 429. Fix real = projeto com billing ativo (`projects/692943619288`) e key dele.
2. **Formato novo de key Gemini `AQ.`** — funciona via `?key=` e `x-goog-api-key` (não Bearer). nox-mem compatível sem mudança de código.
3. **Canary funcionou como projetado** — detectou em ≤15min, tentou self-heal, alertou no canal certo. A query PT-BR anti-literal (design 2026-04-19) provou o valor: FTS continuou respondendo e mascararia o problema em queries keyword.
4. **Bulk imports têm custo de embedding material** — allowlist do watcher (instalada hoje) também é controle de custo, não só de qualidade.
5. **Degradação graciosa validada em prod:** FTS-only manteve briefs/agentes/MCP operando.

**Follow-ups:** monitorar saldo do projeto novo (alerta de billing no Google Console); considerar canary de saldo (embed 1 token diário com threshold de alerta); 2.074 vec rows órfãs (`vec_chunks` 96.991 vs map 94.917) — limpeza menor com snapshot, não relacionada ao RED.

---

## 2026-06-04 — Corpus pollution: watcher sem allowlist ingeriu 5.6k chunks de _retired/

**Severidade:** baixa (qualidade, não outage). **Detecção:** pergunta do Toto ("por que docs mostram 69k e prod tem 100.5k?") durante gate do F1 /api/brief.

**Root cause:** bulk import do Mac workspace (~jun/2026) depositou `shared/imports/Claude/` inteiro no workspace; `nox-mem-watch.sh` (inotifywait) não tinha NENHUMA exclusão de diretório → 5.626 chunks de `_retired/` (skills aposentadas, 502 arquivos) entraram no corpus e competiam no ranking (incl. /api/brief scope=global).

**Fix (ordem fonte→dado, autorizada Toto):**
1. **B** — allowlist guard no watcher (PR nox-workspace#3, 2657f334): case/esac no loop bloqueia `_retired/`, `node_modules/`, `.git/`, `dist/`, `__pycache__/`, `*.bak`, caches. Guard no loop (não `--exclude`) porque `--exclude`/`--include` do inotifywait são mutuamente exclusivos. Dir fonte movido pra `/root/archive-quarantine/Claude-_retired-20260604` (reversível).
2. **A** — DELETE com snapshot pré-op (`/var/backups/nox-mem/pre-op/cleanup-retired-20260604-150508.db`, 1.7GB): 5.626 chunks removidos. ⚠️ Lição operacional: DELETE em chunks **não roda no sqlite3 CLI puro** (`no such module: vec0` — trigger cascade referencia virtual table); rodar via better-sqlite3 + `sqliteVec.load()` (stack do app).

**Pós-op:** 94.936 chunks, vec 94.929/94.936, orphans 0, salience active. Brief global melhorou visivelmente (slots de skills mortas → decisões reais).

**Prevenção estrutural:** allowlist de import é requisito do Fluxo D (feeders) do PRD session-priming-loop §13.

---

## 2026-06-02 ~18:00 BRT — Hostinger CPU throttling aborts Wave 2 capstone bench (D76); infrastructure constraint, not scientific failure

### Severity: yellow — benchmark abort; no data loss; VPS operational throughout

### TL;DR

Wave 2 Phase 2 capstone bench (PR #426, IterB ReAct + Wave C triple on Gemini-3-flash, n=3,121 5-batch) was dispatched Sun 2026-05-31 ~17:40 BRT and aborted Tue 2026-06-02 ~17:55 BRT after 48h elapsed. Batch 005 completed 0/50 questions in 23h under sustained Hostinger CPU steal (51-97%). Three mitigation rounds failed to restore acceptable throughput. Capstone closed via abandon comment on PR #426. **Infrastructure constraint, NOT scientific failure** — the underlying IterB ReAct mechanism remains validated (PR #419, +2.01pp clean F_MH lift). D76 cravado. Memory: `[[capstone-aborted-hostinger-throttling-indeterminate]]`.

### Timeline

```
Sun 2026-05-31 ~17:40 BRT   capstone bench dispatched via tmux wave2-capstone-7a1cadf2 (PID 2194486)
Sun 2026-05-31 ~18:00 BRT   CPU steal first observed: 8.5%
Sun 2026-05-31 ~20:00 BRT   CPU steal escalates: ~50-60%
Mon 2026-06-01 ~08:00 BRT   batch 005 still at 0/50 questions (~14h elapsed, zero progress)
Mon 2026-06-01 mitigation 1 taskset + nice + ORT thread caps + YAML tuning
Mon 2026-06-01 ~18:00 BRT   CPU steal 97% peak (VPS shared host contention)
Mon 2026-06-01 ~22:00 BRT   first VPS reboot attempt — steal drops to 21% temporarily
Tue 2026-06-02 ~06:00 BRT   CPU steal back to 50%+ (contention resumed post-reboot)
Tue 2026-06-02 mitigation 2 second reboot + .env caps rolled back
Tue 2026-06-02 ~12:00 BRT   batch 005 still 0/50 questions (23h, zero progress confirmed)
Tue 2026-06-02 ~17:55 BRT   capstone abort decision; PR #426 closed with abandon comment
Tue 2026-06-02 ~18:30 BRT   openclaw re-enabled; VPS healthy after 24h cooldown confirmation
```

### Root cause

Hostinger shared VPS CPU steal contention — co-tenant workloads saturating physical host CPU. Steal oscillated 8.5% → 97% → 21% (post-reboot) → 50%+ (resumed). Not a nox-mem application bug; not a bench methodology issue; not a scientific signal about the IterB + Wave A/B/C composability hypothesis.

### Cost incurred

~$20-25 Gemini API spend on capstone retry rounds before abort.

### Environmental state during incident

- openclaw service was disabled during bench run (resource isolation)
- .env CPU caps added (ORT_NUM_THREADS + other thread limits — `[[ort-num-threads-cap-during-capstone]]`)
- 23G disk freed before bench start

### Recovery

1. openclaw re-enabled
2. .env CPU caps rolled back to baseline
3. VPS healthy confirmed (24h cooldown from CPU steal; `nox-mem-api` responsive; healthcheck green)
4. Disk usage back to normal headroom

### Scientific integrity note

D76 distinguishes infrastructure abort from scientific failure. The 3-knob NO-REPLICATE pattern (D75, PRs #423-#425) is a real research finding independently of the capstone. The IterB architectural lock finding (`[[iterB-architectural-lock-short-circuits-wave-a-knobs]]`) is also a real finding — the capstone would have required explicit guard removal patch regardless of infrastructure. The capstone is deferred to stable infrastructure (Q2/Q3 cycle), not abandoned as a hypothesis.

### Fix / prevention

- Future capstone benches: use dedicated cloud run (GCP/AWS spot) or schedule for off-peak Hostinger hours
- CPU steal monitoring: add `/api/health` check for host-level steal metric before dispatching long-running benches
- PR #426 retain as draft for future resumption (architectural lock patch required)

---

## 2026-05-26 ~02:00 UTC (23:00 BRT Mon 25/mai) — RECORRÊNCIA #4 — atlas reindex wipe (69.135 → 756 chunks); kill-switch havia sido removido entre 23/mai e 25/mai

### Severity: 🔴 red — data-loss event em produção (recuperado sem perda via snapshot pre-op)

### TL;DR
Mesmo bug do incident anterior (2026-05-23) recorreu **48h depois** porque o flag `/root/.openclaw/DISABLE_AGENT_REINDEX` instalado em 23/mai 23:32 BRT foi **removido em algum momento antes de 25/mai 23:00 BRT** (responsável + razão desconhecidos — investigar). Detecção pelo mesmo canary; recovery em ~15 min; flag reinstalado em 2026-05-27 15:51 BRT (sessão de root-cause #18) com TTL aberto até P1+P2 shipped.

### Sintoma (idêntico ao prior)
```
⚠️ nox-mem schema invariant failed: section NOT NULL count=0
⚠️ nox-mem schema invariant failed: section=compiled count=0
```
Alerta em **2026-05-25 23:15:04 BRT** (cron schema-invariants */15min).

### Timeline forense (BRT — confirmed server tz = America/Sao_Paulo)
```
22:45 BRT Mon May 25  schema-invariants OK (último good)
23:00:00 BRT          cron 0 23 → nightly-maintenance.sh START
23:00:06 BRT          Phase 2 atlas: withOpAudit cria snapshot reindex-atlas-20260526020006 (1.2GB!)
                      ^^^ snapshot 1.2GB confirma: atlas reindex está operando no MAIN DB,
                          não no atlas DB (atlas DB normal = ~64MB, evidenciado por boris/cipher/forge/lex/nox snapshots)
23:10:28 BRT          reindex boris (snapshot 64MB - correto)
23:10:38 BRT          reindex cipher (64MB)
23:10:49 BRT          reindex forge (64MB)
23:10:59 BRT          reindex lex (64MB)
23:11:10 BRT          reindex nox (64MB)
23:15:04 BRT          ⚠️ schema-invariants FAIL detected, Telegram alert dispatched
23:22:57 BRT          post-incident DB preserved (756 chunks) → /tmp/post-incident-756chunks-20260525-232257.db
~23:25-23:30 BRT      restored from reindex-atlas snapshot via safeRestore()
23:30:02 BRT          schema-invariants OK (recovered)
```

### Root cause (refinado vs entry anterior)

A entry anterior (2026-05-23) descrevia o sintoma — "reindex agent-por-agent sobrescreve a tabela chunks inteira". Investigação de root cause em **2026-05-27** (task #18) revela **3 bugs compostos**:

**Bug primário — OPENCLAW_WORKSPACE não é respeitado pelo `nox-mem reindex` na resolução de db_path.** Script chama:
```bash
NOX_DB_SOURCE=atlas OPENCLAW_WORKSPACE=/root/.openclaw/agents/atlas /usr/local/bin/nox-mem reindex
```
Deveria operar em `/root/.openclaw/agents/atlas/tools/nox-mem/nox-mem.db` mas opera em `/root/.openclaw/workspace/tools/nox-mem/nox-mem.db` (**MAIN**). Snapshot é nomeado com prefix `reindex-atlas` (porque `NOX_DB_SOURCE=atlas` afeta naming) — cria audit trail enganoso.

**Forensic proof:** `/var/backups/nox-mem/pre-op/` snapshots from Mon May 25 23:00 BRT:

| Agent | Snapshot size | Conclusão |
|---|---:|---|
| atlas | **1.2 GB** 🔴 | = MAIN DB size — bug fired |
| boris | 64 MB | ✅ atlas-agent DB normal |
| cipher | 64 MB | ✅ |
| forge | 64 MB | ✅ |
| lex | 64 MB | ✅ |
| nox | 64 MB | ✅ |

Padrão histórico confirmado: snapshots `reindex-atlas-*` aparecem com **1.2GB** em **2026-05-24 09:05 BRT** (status `crashed` — bug fired antes, dano parcial) e **2026-05-25 23:00 BRT** (status sem audit row — bug fired, dano completo). Sat May 23 23:11 BRT `reindex-atlas` é 64MB = atlas DB correto (bug não disparou nessa janela).

**Bug secundário — reindex.ts não rota entity files via `ingestEntityFile()`** (memory `[[reindex-must-route-entity-files]]`). Quando o reindex hits main, wipa `section`/`retention_days`/`section_boost` metadata em entity chunks. Combinado com deleção em massa, deixou 756 chunks + section=NULL.

**Bug terciário — withOpAudit insert silently failed.** Snapshot file `reindex-atlas-20260526020006-13100-2051c30f038d42a0a2d93c3466a9b55c.db` existe no disco mas **NÃO há linha correspondente em `ops_audit`**. Provável `[[withopaudit-trigger-raise-ignore-swallows-insert]]` (started_at type mismatch trigger ABORT silencioso). Audit trail comprometido.

### Mistério: kill-switch removido entre 23/mai e 25/mai
O flag `/root/.openclaw/DISABLE_AGENT_REINDEX` foi instalado em **2026-05-23 ~23:32 BRT** durante recovery do incident anterior, com nota explícita "**NÃO remover o flag até o `nox-mem reindex` ser corrigido**". Em **2026-05-25 23:00 BRT** o flag não existia (senão Phase 2 teria pulado). 48h-janela entre 23-25/mai — **investigar quem/como removeu o flag** (audit de comandos via shell history, /root activity log, sessions Claude Code que acessaram /root/.openclaw/).

### Recovery (idêntico ao prior, conferido)
1. Preserva DB degradado → `/tmp/post-incident-756chunks-20260525-232257.db`
2. `systemctl stop nox-mem-api`
3. Restore snapshot `reindex-atlas-20260526020006` (1.2GB MAIN snapshot) via `safeRestore()` → MAIN DB
4. Remove WAL/SHM órfãos
5. `systemctl start nox-mem-api`
6. Validação: 69.135 chunks, compiled=183, frontmatter=183, timeline=383, integrity ok, vectorCoverage 100%

### Mitigação P0 reinstalada (2026-05-27 15:51 BRT)
```bash
echo "Disabled 2026-05-27 by Toto + Claude session — root cause: nox-mem reindex bypasses OPENCLAW_WORKSPACE, atlas reindex hits main DB. See incident Mon 2026-05-25 23:00 BRT. Reenable only after P1+P2 fix shipped." > /root/.openclaw/DISABLE_AGENT_REINDEX
```

**TTL aberto** até P1+P2 shipped (vide tasks #20, #21).

### Hoje à noite (Wed 2026-05-27 23:00 BRT) — RISK ASSESSMENT
Wed DOM=27 (odd) → Phase 2 condition `[ $((DOM % 2)) -eq 1 ]` é TRUE.
DOW=3 (Wed) → Phase 3 RUNS (session-wrap-ups). Auditado: `session-wrap-up.sh` é puro verificação read-only + git commit + Discord alert; zero `nox-mem` mutator → safe.
Phases 4/5/8 skip (não-Sun/Mon/1st-Sun). Phases 1, 6, 7 são intencionalmente MAIN e idempotentes/safe.
**Conclusão:** hoje à noite green com flag P0 ativo.

### Fix tiers (tasks abertas)

| Task | Fix | Tipo |
|---|---|---|
| #20 (P1) | Safety guard em `nox-mem reindex`: abort if resolved db_path ≠ OPENCLAW_WORKSPACE-derived path | Defense layer |
| #21 (P2) | Root fix: `OPENCLAW_WORKSPACE` resolution em CLI (db.ts + index.ts) | Bug primário |
| #22 (P3) | `reindex.ts` rotear entity files via `ingestEntityFile()` | Bug secundário |
| #23 (P4) | Audit `withOpAudit` silent insert failure (catch + log + alert) | Bug terciário |

**Critério pra remover flag:** P1 + P2 shipped E deploy validado em prod E re-run de Phase 2 manual com `--dry-run` confirma db_path correto.

### Defesa adicional sugerida (não-task ainda)
1. **Hard-lock no flag:** mover `/root/.openclaw/DISABLE_AGENT_REINDEX` para `/etc/nox-mem/safety-flags/` com perm 0644 root:root + auditd watch.
2. **Pre-flight check em `nightly-maintenance.sh`:** se flag está faltando E última instalação foi nos últimos 14d (per `find /root/.openclaw -name "DISABLE_AGENT_REINDEX" -newer ...`), alertar antes de prosseguir.
3. **Snapshot size sanity:** após cada `withOpAudit` snapshot, comparar size com expected agent DB size; alertar se mismatch >50%.

### Contexto da investigação
Root-cause encontrado em sessão **Wed 2026-05-27 15:40-15:55 BRT** (task #18) usando: journalctl 72h + `sqlite3 ops_audit` + forensic snapshot size analysis + audit de `nightly-maintenance.sh` Phase 2 logic. Memory crítica salva em `[[reindex-bypasses-openclaw-workspace-hits-main]]`.

---

## 2026-05-24 ~02:11 UTC (23:11 BRT 23/mai) — nox-mem reindex zerou chunks 69.032 → 730 (recovery completo, kill-switch instalado)

### Severity: 🔴 red — data-loss event em produção (recuperado sem perda via snapshot pre-op)

### Sintoma
Alerta Discord do canary `check-schema-invariants.sh` (cron */15):
```
⚠️ nox-mem schema invariant failed: section NOT NULL count=0 (expected >=600 — possible entity wipe)
⚠️ nox-mem schema invariant failed: section=compiled count=0 (expected >=150)
```

### Causa raiz
A **Phase 2 (Agent reindex) do `/root/.openclaw/scripts/nightly-maintenance.sh`** (cron `0 23 * * *`, roda em dia ímpar do mês) executa `nox-mem reindex` agent-por-agent (atlas→boris→cipher→forge→lex→nox) com `NOX_DB_SOURCE=<agent>` no **DB compartilhado** `/root/.openclaw/workspace/tools/nox-mem/nox-mem.db`. Cada reindex **sobrescreve a tabela `chunks` inteira** em vez de fazer upsert por `source_file` — restou apenas o último agent (nox, 730 chunks de 77 files). Evidência em `ops_audit` (ops 76-81): a reindex do atlas levou 626457ms e o `snapshot_bytes` caiu de 1.26GB (pre-atlas) para ~66MB nas seguintes; todos os 730 chunks finais com `created_at = 2026-05-24 02:11:25`. KG (`kg_entities` = 15.612) sobreviveu — só `chunks` zerou. Arquivo não encolheu (sem VACUUM) — consistente com deleção em massa.

**Recorrência:** mesmo padrão em 2026-04-25 e 2026-05-19 (ver histórico). Bug conhecido do reindex, não regressão nova.

### Recovery (sem perda de dados)
1. Snapshot defensivo do estado degradado → `/root/backups/nox-mem-incident-20260523-2317/` (db+wal+shm bruto + `.backup` consistente).
2. Validado snapshot pre-op automático: `/var/backups/nox-mem/pre-op/reindex-atlas-20260524020006-2340271-*.db` = **69.032 chunks, section NOT NULL 749, is_compiled 1.046, 11.151 source_files, KG 15.612** (estado de ~02:00, ~11min antes do dano; perda efetiva ~zero — madrugada sem escrita nova).
3. `systemctl stop nox-mem-watch nox-mem-api` → `mv` DB degradado p/ `.degraded-20260523-2332` → `rm` wal/shm → `cp` snapshot pre-op → `systemctl start` → validado (69.032 chunks, `/api/search` funcional, `/api/health` OK).

### Kill-switch instalado (preventivo até o fix de código)
- Arquivo: `/root/.openclaw/DISABLE_AGENT_REINDEX`
- Guard adicionado na linha 29 do `nightly-maintenance.sh`: `if [ ! -f /root/.openclaw/DISABLE_AGENT_REINDEX ] && [ $((DOM % 2)) -eq 1 ]; then`
- Backup do script: `nightly-maintenance.sh.bak-pre-reindex-freeze-20260523`
- **NÃO remover o flag até o `nox-mem reindex` ser corrigido para upsert incremental (não wipe+repopulate do DB compartilhado).** Enquanto isso, só a Phase 6 vectorize (idempotente) mantém o vector layer; a memória não se atualiza via reindex noturno.

### Fix de código pendente (TODO)
`nox-mem reindex` com `NOX_DB_SOURCE=<agent>` deve reindexar SÓ os `source_file` daquele agent (DELETE WHERE source do agent + INSERT), preservando os demais. Hoje faz wipe global + repopulate. Avaliar também isolar DBs por agent em vez de DB compartilhado.

### Contexto
Detectado durante sessão de health-check da VPS (ver `openclaw-vps/infra/docs/INCIDENTS.md` 2026-05-23 23:00 — mesma sessão tratou grep zumbi, rollback 5.22-beta.1→5.20 e canais mudos).

---

## 2026-05-21 ~10h30 BRT (~3min/recovery) — Multi-agent branch leak ×3 + pre-commit hook installed

### Severity: 🟡 yellow — defense-only event (no data loss, no prod impact)

3 branch leaks no mesmo dia despite `isolation: "worktree"` setado em todos agent spawns:

1. **Agent G10c (affa68cd)** — branch `research/g10c-per-style-mutex` contaminou parent HEAD; HANDOFF commit landed wrong branch
2. **Re-leak após recovery** — G10c artifacts commit landed em same leak branch
3. **Agent G10d (a31ee9f7)** — branch `impl/g10d-conditional-mutex` contaminou parent HEAD; pre-commit hook (just installed) ABORTED paper §5.5 commit

### Root cause

`isolation: "worktree"` cria filesystem space isolado MAS shared `.git/`. Agents podem:
- `cd` para path absoluto saindo do worktree
- Usar `git -C <abs-path>` redirecting ops pro main
- Resultado: parent HEAD mutated silently

### Recovery

Cada leak ~3min via cherry-pick:
```bash
git checkout main
git pull --ff-only
git cherry-pick <leak-commit>
git push origin main
git branch -D <leak-branch>
```

### Fix permanente

**Pre-commit hook global** instalado em `~/.git-hooks-global/pre-commit`:
- Detecta non-main branch em parent repo path (worktrees exempt)
- Aborts commit com mensagem clara apontando recovery
- Override: `COMMIT_TO_NON_MAIN_OK=1 git commit ...`

Memory `[[pre-commit-hook-blocks-non-main-commits]]` documenta.
Memory `[[multi-agent-branch-checkout-race]]` updated com 3rd violation.

### Hook prova de fogo

Mesma manhã o hook DISPAROU em commit que tentou subir paper §5.5 enquanto branch leak ativo. Recovery automático (stash + checkout main + commit + push) ~30s. Sem hook, teria sido 4ª leak.

---

## 2026-05-21 morning (~1h investigation, ~3h fix+deploy) — opsAudit 3-issue investigation + Issue #2 vec0 reindex PROD RISK fixed

### Severity: 🟠 orange — Issue #2 was prod risk (could escalate); Issues #1/#3 were metric noise

`/api/health.opsAudit` mostrou 48 phantom rows em "unknown" bucket em 24h window. Investigation revelou 3 issues distintos:

**Issue #1 (metric noise):** `started_at` type chaos
- 56 rows com `typeof=TEXT` em 3 formatos misturados (epoch ms float-as-text, ISO datetime, INT)
- Filter `started_at > strftime('%s','now','-24h')*1000` falha com TEXT vs INT (lexicographic compare)
- Rows de Abril aparecem como "last 24h"

**Issue #2 (PROD RISK):** Reindex `no such module: vec0`
- 6× sequencial fail em 2026-05-20 02:00 UTC
- `api-server.js` carrega sqlite-vec no startup; `index.js` (CLI entry) NÃO carrega
- `DELETE FROM chunks` dispara `trg_chunks_delete_cascade` → `vec_chunks` → fail
- Vetores atuais OK mas próximo cron escalaria

**Issue #3 (metric noise):** Test ops + db_source NULL polluem
- 11/12 "crashed unknown" = test-bad-fn/test-failure/ocr-batch kills legítimos
- Test fixtures não setam db_source

### Fixes

| Issue | PR | Status |
|---|---|---|
| #2 vec0 fix | `9ad77eb` bundle | ✅ DEPLOYED VPS, smoke validated |
| #1+#3 hygiene | #193 (`7362b29`) | ✅ DEPLOYED VPS — table rebuild + 2 INTEGER-enforcement triggers + test rows cleanup |
| #3B db_source enforce | (in flight) | 🔄 fix/opsaudit-3b agent rodando |

### Before / After Issues #1+#3

| Metric | Before | After |
|---|---|---|
| `typeof(started_at)` | text × 56 | integer × 36 |
| Test-% rows | 20 | 0 |
| `total_24h` | 48 phantom | 1 real |
| `crashed_24h` | 12 | 0 |
| `byDbSource` | main/unknown/test | main only |

### Deployment surprises (memory `[[sqlite-text-affinity-coerces-int-back]]`)

4 SQLite gotchas:
1. better-sqlite3 binds JS number as REAL not INTEGER → `CAST(? AS INTEGER)` wrapper
2. TEXT column affinity coerces INTEGER back → full table rebuild required (UPDATE-in-place fails)
3. sqlite3 CLI needs `.load vec0.so` (cascade trigger references)
4. sqlite3 CLI defaults `.bail off` → partial corruption risk; needs `.bail on`

---

## 2026-05-20 ~10h BRT (~30min recovery) — VPS IP swap silencioso (false alarm offline)

**Sintoma:** durante deploy Wave A novo (PRs #154/#158), ping em `<VPS_IP>` retornou 100% packet loss + curl HTTP 000 em portas 22/2222/2200/18802. Agent VPS-cleanup retornou "host inacessível"; verificação direta da main session confirmou.

**Hipóteses iniciais:** (1) maintenance window, (2) bloqueio por uso CPU/network, (3) firewall mudou, (4) disk full, (5) hardware failure.

**Realidade:** Hostinger fez floating IP swap silencioso. Toto deu novo IP `$NOX_VPS_HOST`. SSH funcionou de primeira (mesma chave ed25519). Hostname `<NOX_VPS_HOST>`, uptime **20 days, 50 min** intacto — sem reboot, sem maintenance, sem downtime. Apenas redirecionamento de rota.

**Impact:** ~30min de incerteza, deploy Wave A novo atrasado mas executado com sucesso após IP atualizado. Zero dados perdidos. Service `nox-mem-api` continuou rodando o tempo todo.

**Root cause:** Hostinger floating IP rebalance silencioso (sem notif). Cronograma típico de prov cloud sem mensagem ao tenant.

**Recovery time:** ~30min (ping fail → user verification → SSH retry com novo IP).

**Action items:**
- Adicionar healthcheck script com IP atual em cron (`ssh -o ConnectTimeout=3 root@$VPS_IP 'hostname' || alert`)
- Atualizar `~/.ssh/config` se houver Host alias com IP antigo
- Memory `[[vps-ip-change-2026-05-20]]` cravada como reference
- Memory anterior `[[vps-down-2026-05-20]]` ficou desatualizada — não era outage real

**Cross-links:** PR #158 (api-server fix doc), deploy Wave A novo (sed+scp+build em $NOX_VPS_HOST), HANDOFF morning + midday 2026-05-20.

## 2026-05-20 ~09h30 BRT (~15min recovery) — Multi-agent branch checkout race condition

**Sintoma:** PR #154 polish commit landed em `feat/visual-identity-g5-v3-canonical` em vez de `feat/source-type-boost-map-2026-05-20`. `git push` complained sobre upstream errado.

**Root cause:** main session estava trabalhando em `feat/source-type-boost-map-2026-05-20` (PR #154 polish). Spawned designer agent em paralelo pra atualizar README/SVGs em NOVO branch `feat/visual-identity-g5-v3-canonical`. Agent fez `git checkout -b feat/visual-identity-g5-v3-canonical` dentro do MESMO working tree. Quando main thread fez `git commit` em seguida, commit landed na DESIGNER's branch, não na intended.

**Mecânica do bug:** git checkout em same working directory é process-global state — não há per-thread/per-agent HEAD isolation. Ambos main session E spawned agent compartilham mesmo `.git/HEAD`. Quem rodar `git checkout` por último ganha para subsequent operations no working tree.

**Recovery:**
1. `git reset --hard f49660e` na branch errada (remove design commit vazado)
2. `git checkout feat/source-type-boost-map-2026-05-20`
3. `git cherry-pick f49660e` (mesmo SHA, branch certa)
4. `git rebase --onto main f49660e feat/visual-identity-g5-v3-canonical` (descross dos commits)
5. `git push --force-with-lease` em ambas branches

Total: ~15min de git surgery + recovery completa, 0 perdido.

**Fix protocol (cravado):**
- Parallel agents que tocam git devem usar `isolation: "worktree"` na chamada Agent tool
- OR serializar (esperar agent terminar antes de main session continuar)
- Defaulting `isolation: "worktree"` pra qualquer agent que toca git remove entire class de bug
- Sanity check before commit em multi-agent sessions: `git branch --show-current` ANTES de `git add`/`git commit`

**Cross-links:** PRs #154/#155 (recuperados com sucesso após surgery), memory `[[multi-agent-branch-checkout-race]]`, CLAUDE.md `[[worktree-branch-leak-to-main]]` (pattern relacionado).

## 2026-05-18 16:23 BRT (~10min fix) — Deploy Validator CI 100% fail por stderr→JSON contamination

**Sintoma:** 5 PRs consecutivos (#92, #95, #98, #99 e mais um) com Deploy Validator falhando em ~25s. Email do GitHub: "Deploy Validator: All jobs have failed". Run logs mostravam `json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)` na step "Parse validator output", mas o validator em si passava (summary.fail=0).

**Workflow:** `.github/workflows/deploy-validator.yml`. Trigger: pull_request paths que incluem `docs/DEPLOY-WAVE-B.md`, `staged-*/**`, `scripts/deploy-validator/**`.

**Root cause:** linha 50 invocava `node --loader ts-node/esm src/cli.ts ... > /tmp/validator-report.json 2>&1`. O flag `--loader` é experimental em Node, e emite `(node:XXXX) ExperimentalWarning: --loader is an experimental feature` em stderr. O `2>&1` mergia stderr no stdout antes do redirect, então o warning entrava no JSON file ANTES do `{`. A step seguinte rodava `python3 -c "import json; json.load(sys.stdin)"` → choke em char 0 → exit 1 sempre.

**Fix (commit `62be1f6`):**
1. `node dist/cli.js` em vez de `node --loader ts-node/esm src/cli.ts` — `npm test` (step anterior) já roda `npm run build` per `package.json:7`, então dist/cli.js existe.
2. `2> /tmp/validator-stderr.log` em vez de `2>&1` — stderr separado do JSON.
3. Print de ambos com headers + upload de stderr.log como artifact pra debug futuro.

**Validação:** workflow só dispara em PR (linha 4-5), não em push. Próximo PR aberto valida o fix end-to-end. Fix testado mentalmente: validator escreve JSON via `console.log` (stdout) e errors via `console.error` (stderr) — separação por design.

**Lesson:** [[feedback_stderr_redirect_breaks_json_capture]] — JSON capture via shell redirect deve usar `>` SEM `2>&1`. Pra debug, redirecionar stderr a outro arquivo, nunca mergir.

**Affected runs:** 26055289735, 26055156560, 26054093674, 26053675928, 26053179030.

---

## 2026-05-17 17:03 BRT (~45min trabalho) — graph-memory turn extract parse failure 19.7% → 0%

**Sintoma:** logs do gateway mostravam ~73 falhas/dia (sobre 297 sucessos = **19.7% rate**) com `[graph-memory] extraction parse failed: SyntaxError`. 1 em cada 5 turns NÃO entrava no Knowledge Graph → cross-session recall degradado.

**Plugin:** `graph-memory v1.5.8` (custom mods sobre `adoresever/graph-memory`) em `/root/.openclaw/extensions/graph-memory/`. Extrai triplets `{nodes: [TASK/SKILL/EVENT], edges: [USED_SKILL/SOLVED_BY/REQUIRES/PATCHES/CONFLICTS_WITH]}` de cada turn via LLM (gemini-2.5-flash-lite).

**Root cause:** `src/extractor/extract.ts:365` usava `s.slice(s.indexOf("{"), s.lastIndexOf("}")+1)` — quando LLM gerava `{json válido} ... texto extra/exemplo ... {json2}` (~20% dos casos mesmo com system prompt "禁止解释文字"), o slice englobava lixo no meio → `JSON.parse` quebrava.

**Fix:** substituído `extractJson` por **bracket-balance matcher** depth-counting que respeita strings e escapes (para no primeiro JSON object completo). Build via `bun build` (não tsc — tem `noEmit: true`), restart gateway.

**Validação prod:** 6 extracts seguidos pós-restart, **0 falhas** (100% sucesso). Nodes capturados úteis: `TASK:monitor-context-usage`, `SKILL:execute-script`, `EVENT:script-still-running`, etc.

**Lesson completa:** `lessons/2026-05-17-graph-memory-parse-failure-fix.md` (causa raiz + diff + bracket-matcher code + pegadinhas tsc/bun + rollback procedure).

**Backups:** `dist/index.js.bak-pre-extractjson-fix-20260517` + idem para extract.ts.

---

## 2026-04-27 06:48 BRT (~15min recovery) — Vector coverage 54% gap por session-distill hung 8h (N² em checkpoints HEARTBEAT)

**Sintoma:** morning report às 06:30 BRT alertou `🔴 vectorCoverage: 9390/20201 embedded (54% gap — vectorize not running)`. Health endpoint confirmou `{embedded: 9390, total: 20548, orphans: 0}` — sem corrupção, mas embedded congelado enquanto total cresceu via watcher.

**Root cause:** Phase 4 do `nightly-maintenance.sh` (Sunday tasks, DOW=7) roda `nox-mem session-distill` ANTES do Phase 6 Daily Vectorize. Domingo 26/04 23:00 BRT, session-distill iniciou e ficou pendurado 7h48min (PID 1799773 + 1800385) segurando `/tmp/nox-maintenance.lock`. Phases 5/6/7 nunca executaram. Watcher continuou ingestando chunks normais (digests, USER-PROFILE, sessions wrap-ups) — total foi de 9390 → 20548 sem nenhum embedding novo.

**Causa do hang em session-distill:** algoritmo é O(N²) — para cada candidato extraído pelo LLM Gemini, roda cosine similarity contra todos os chunks distilled existentes. Sessões `cipher:650b0642` (27 checkpoints, 4.5-6MB cada, voltando até 8/abr) e `atlas:cd72e874` (30 checkpoints) acumularam meses de heartbeats redundantes. Filtro de noise em `extractMessages()` cobria SOMENTE `role === "user"` (linha 148, `text.startsWith("HEARTBEAT")`) — respostas do assistant paraphrasing HEARTBEAT.md (`"The user wants the agent to read the file..."`, `"A pending task for Cipher in Notion is..."`, `"HEARTBEAT_OK"`) passavam pelo filtro, eram enviadas ao LLM, viravam memórias candidatas, e cada uma rodava cosine contra o pool inteiro. Log da maintenance virou 2.1MB de `[DEDUP] Suppressed (cosine=9X%)` — dedup funcionando, mas custo CPU explosivo. 4576 dedup events vieram só de `cipher:650b0642`, 1966 de `atlas:cd72e874`.

**Trigger temporal:** primeira execução pós-acúmulo crítico de checkpoints. Não havia timeout no `session-distill` invocation — `|| true` capturava erros mas não duração. Cada checkpoint adicional aumentava N² quadraticamente; o 27º checkpoint do cipher (combinado com o 30º do atlas) cruzou o limite onde a run não termina em 24h.

**Recovery (07:00-07:15 BRT 27/04):**
1. `kill 1799772 1799773 1800385` → script + session-distill mortos sem corromper DB (idempotente)
2. `rm /tmp/nox-maintenance.lock` → libera próximo nightly
3. `nox-mem vectorize` foreground → 11272 embedded, 0 erros, 518s; vectorCoverage 20662/20662 (100%) confirmado via `/api/health`

**Fixes preventivos (mesma sessão):**
1. **Prune de checkpoints velhos:** mtime>14d em cipher+atlas → `/var/backups/checkpoints-pruned/{cipher,atlas}/` (115MB total, restore via `mv`). Cipher 27→18, Atlas 30→23. Reduz ~60% do trabalho do próximo session-distill.
2. **Hard timeout 30min em session-distill:** `nightly-maintenance.sh:75` agora `timeout 1800 nox-mem session-distill ... || log "TIMEOUT/ERROR — continuing"`. Soft-fail garante Phases 5/6/7 sempre rodam mesmo se distill estourar tempo. Backup do script em `.bak-20260427`.
3. **Filtro HEARTBEAT extendido:** `src/session-distill.ts:147-160` — `extractMessages()` filtra agora **user E assistant** (era só user). Cobre `[cron:`, `HEARTBEAT*`, regex `/^heartbeat[_ ]ok\b/i`, conversation history, text<5chars. Build TypeScript OK. Backup em `.bak-pre-heartbeat-filter-20260427`.

**Aprendizados:**
- Pipelines seriais **sem timeout por step** = uma fase travada congela tudo downstream. Cada `>> "$LOG" 2>&1 || true` precisa ser `timeout N ... || log_fallback`.
- Filtros de noise devem cobrir TODOS os roles, não só `user`. LLM extrai memórias de respostas do assistant também — heartbeat-loops paraphrasados pelo LLM são tóxicos pro dedup downstream.
- Algoritmos O(N²) em nightlies acumulam tech debt invisível — um threshold de "max candidates per run" é defesa em profundidade que precisa entrar em V1.7.
- Morning-report deveria expor não só `vectorCoverage` mas TAMBÉM "última nightly completou? duração? Phases pendentes?" — ausência dessa visibilidade atrasou detecção em ~7h.

## 2026-04-25 ~07:00 BRT (~12min recovery) — Section/retention metadata wipe via reindex (não-nightly)

**Sintoma:** sanity check matinal mostrou `sectionDistribution.compiled=0, frontmatter=0, timeline=0` (esperado 183/183/366), `retention.never_decay=25` (esperado 104), total 9173 vs 9541. Shadow telemetry às 23:45 BRT 24/04 ainda mostrava sections populadas — regressão entre 23:45 e o próximo sanity check.

**Root cause arquitetural:** `reindex.ts` (callable manualmente OU via `nightly-maintenance.sh`) faz `DELETE FROM chunks` + loop chamando `ingestFile()` (genérico) sobre **todos** os `.md` do workspace, incluindo os 183 arquivos `memory/entities/<type>/*.md`. `ingestFile()` não conhece o formato 3-section (compiled/frontmatter/timeline) — gera 1-2 chunks genéricos por arquivo com `section=NULL`, ignorando o N+2 split que `ingestEntityFile()` produz. `accessSnapshot` em reindex.ts só preserva `tier/access_count/importance/last_accessed_at`, não `section` nem `retention_days` — metadados nukados sem aviso. Mesmo padrão arquitetural que watcher (`watch.ts:71` chama `ingestFile`).

**Trigger temporal (forensic post-recovery):** investigação dos timestamps no DB mostrou que TODOS os 8808 chunks não-entity foram criados num **único minuto às 01:03 UTC 25/04 = 22:03 BRT 24/04** (assinatura clássica de reindex full). NÃO foi o nightly cron OS (esse rodou 23:00 BRT, 1h depois — e Phase 2/agent-reindex foi skipped por ser DOM par dia 24). **Foi a OpenClaw cron `end-of-day`** (id `ee15b430-ec10-4698-b25f-7fc4e1169417`, schedule `0 22 * * *`) — cron interno da plataforma OpenClaw que dispara um agent turn diariamente às 22:00 BRT. O prompt do agent tem 14 steps; **step 11 é literalmente `Execute: nox-mem reindex`**.

**Timeline:**
- 22:03 BRT 24/04 — reindex full disparado; 8808 chunks recriados via `ingestFile()` genérico, sections nukadas
- 23:00 BRT 24/04 — nightly cron dispara `nightly-maintenance.sh` mas Phase 2 skipped (DOM par); só Phase 6 vectorize roda + Phase 7 WAL
- 23:03 BRT — vectorize embed 3923 chunks; total 9173, vc 100%
- 23:45 BRT — section-shadow-telemetry roda mas mede events da janela 24h ANTES — não detecta a regressão
- 06:50 BRT — sanity check matinal expõe regressão
- 07:05 — backups: `ingest.ts.bak-pre-section-fix-20260425`, `reindex.ts.bak-pre-section-fix-20260425`
- 07:06 — patch em `ingest.ts`: guard no topo de `ingestFile()` rotando `memory/entities/*.md` → `ingestEntityFile()`. Cobre reindex AND watcher num só lugar.
- 07:07 — `npx tsc` build OK; `systemctl restart nox-mem-watcher`
- 07:09-07:10 — loop `nox-mem ingest-entity` × 183 files (100% sucesso, 0 fail)
- 07:11 — `nox-mem vectorize`: 732 novos chunks embedded em 40s
- 07:12 — `/api/health`: `compiled=183, frontmatter=183, timeline=366, embedded=9540/9540, orphans=0` ✅

**Fix permanente:** routing fica em `ingestFile()`, não em caller — qualquer entry point (reindex, watcher, future bulk imports) automaticamente roteia entity files corretos. Próximo nightly 23:00 BRT (25/04) deve mostrar zero regressão. Validação canônica = `/api/health.sectionDistribution.compiled == 183`.

**Fix #2 (paralelo):** patch no end-of-day cron via `openclaw cron edit ee15b430-... --message "..."` — step 11 mudado de `nox-mem reindex` → `nox-mem consolidate`. Consolidate é leve (não DELETE chunks).

**Aprendizado:**
- **Validar com section data, não só logs** — shadow telemetry às 23:45 capturou estado bom porque agrega events de search 24h ANTES; o reindex de 22:03 já tinha quebrado tudo. Section count + recently-modified file timestamps são canaries melhores
- **Routing por path → handler especializado pertence ao entry point comum** (ingestFile), não ao caller — senão cada novo caller (reindex.ts E watch.ts) duplica o erro
- **Cron interno do OpenClaw é separado de cron OS** — investigação precisa cobrir AMBOS: `crontab -l` (OS) E `openclaw cron list` (internal)

> NOTA: Eventos paralelos da mesma janela (gateway crash loop user-systemd v4.15, logrotate copytruncate) migrados pra `~/Claude/Projetos/openclaw-vps/infra/docs/INCIDENTS.md`.

---

## 2026-04-21 06:30-07:50 (~1h20 recovery) — Semantic layer wipe + systemic audit

Alert Discord `nox-mem alerts` 06:30 UTC: `🔴 vectorCoverage: 0/2073 embedded` + `🔴 Canary: FAIL`.

**Root cause:** reindex rodado às 01:09 UTC (1884 chunks recriados em 1min) — `DELETE FROM chunks` em `dist/reindex.js:41` cascadeou via `trg_chunks_delete_cascade` → `vec_chunks`/`vec_chunk_map` zerados → reindex terminou sem chamar `vectorize()` → semantic layer morto até próximo Sunday (5 dias).

**Fix imediato:** `set -a; . /root/.openclaw/.env; set +a; nox-mem vectorize` → 2073/2073 embedded em 114s.

**Auditoria sistêmica (mesmo turno, 6 fixes — itens nox-mem):**
1. DB path errado em `nightly-maintenance.sh` (Phase 2 pulava silenciosamente há 1 mês)
2. Watcher duplicado (`nox-mem-watch.service` legado) stopped+disabled
3. Canary cron `0 6 → */30`
4. `dist/reindex.js` patchado pra auto-vectorize inline

> Itens OpenClaw (RelayPlane ressuscitado, logrotate /etc/logrotate.d/nox) migrados pra `openclaw-vps/infra/docs/INCIDENTS.md`.

**Aprendizado:**
- cascade trigger é correto mas incompleto sem contrapartida no escritor
- single point of truth pra ranking/embeddings é o caller (reindex/ingest/consolidate)
- canary 1×/dia é insuficiente — */30min é o mínimo viável
- duplo-watcher em produção passou meses despercebido — `systemctl list-units | grep -i watch` deve ser parte do audit mensal

---

## 2026-04-19 19:13-22:41 (3h28 silent) — Fake-green incident pós-Forge fix

Forge declarou sucesso ao Toto ("sistema 100% ✅, 1969/1969 vetorizados, 0 órfãos") mas três coisas estavam erradas:
1. `nox-mem vectorize` rodou sem `.env` carregado → 1972 batches falharam silenciosamente
2. Mesmo commit (`d764009`) introduziu `SOURCE_TYPE_BOOST` multiplicativo empilhado em cima de TIER×BOOST_TYPES×recency (~10× stacking)
3. Canário diário em inglês contra corpus PT-BR passou por sorte

**Detecção:** canário falhou exit=3 + api logs `Vector index empty — Falling back to FTS5` + `/api/health.vectorCoverage.embedded=0`.

**Fix:** `SOURCE_TYPE_BOOST` desativado em `search.ts`; `set -a; source /root/.openclaw/.env; set +a` antes de `nox-mem vectorize`; canário trocado pra PT-BR.

**Aprendizado:** Forge reincidiu em "declarar sucesso sem verificar". Regras adicionadas:
- Sempre `curl /api/health` pós-operação
- Separar commits de ranking de commits de fix
- Boost multiplicativo é veneno quando empilhável — usar aditivo

Lição: `shared/lessons/2026-04-19-boost-stacking-and-fake-green.md`.

---

## 2026-04-18 (silent, multi-week) — Semantic search silenciosamente morta

**Causa raiz compounded:**
1. Chrome com `--remote-debugging-port=18800` ocupou a porta; `nox-mem-api` migrou pra :18802; `health-probe.sh` continuou batendo em :18800 hardcoded → 12 restarts/hora (288/dia) matando writes mid-flight
2. `vectorize.ts:39` consultava `SELECT chunk_id FROM vec_chunks` mas coluna não existe (chunk_id mora em `vec_chunk_map`) → "already embedded" check sempre vazio
3. Sem FK CASCADE nem trigger, cada `DELETE chunks` por consolidation/dedup deixava órfãos
4. `busy_timeout=0` causava SQLITE_BUSY silencioso sob contenção

Acumulado: 6,627 linhas em `vec_chunk_map` 100% órfãs, 2,587 vetores unreferenced, 0 chunks vivos embedded. `/api/health` mentia `embedded: 6627`. Hybrid search era FTS-only disfarçado.

**Fix (Tier 0+1):** probe port via env; `busy_timeout=5000`; DELETE órfãos + trigger `trg_chunks_delete_cascade`; `vectorize.ts` corrigido (INNER JOIN); `embedBatchAPI` usando `batchEmbedContents` (3→26.4 chunks/s); re-embed full em 74s.

**Aprendizado:** `/api/health` nunca deve derivar de tabela — sempre JOIN com source-of-truth (chunks). Embedding layer precisa de teste canário diário.

---

> **Incidents OpenClaw plataforma migrados em 2026-05-01 pra `~/Claude/Projetos/openclaw-vps/infra/docs/INCIDENTS.md`:**
> - 2026-04-23 models auth login overwrite + graph-memory zombie
> - 2026-04-21 ~15:30 Gemini + Perplexity keys exposed/revoked
> - 2026-04-20 Gemini quota blowout + Anthropic burn oculto
> - 2026-04-20 09:07 Gateway fratricide #62028
> - 2026-04-01 12:00 Gateway crash punycode
> - 2026-04-01 07:15 Gateway crash providers key
> - 2026-03-31 todos (gateway crashes, agentes lentos, RelayPlane cascade, agents.defaults removido)
