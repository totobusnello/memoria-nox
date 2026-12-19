# Documentation hub

> Map of every document in `docs/`, rewritten on 2026-12-19 (the previous version had been frozen since
> 2026-05-18; it is in git history). The date next to each file is its last change as of that day: an old
> date means the text may describe an older version of nox-mem.
>
> This repository is the research lab around **nox-mem**. The package code lives in
> [totobusnello/nox-mem](https://github.com/totobusnello/nox-mem); production runs a private fork.

## Start here

| If you want to... | Read |
|---|---|
| Know what nox-mem is and install it | [README](../README.md) · [QUICKSTART](QUICKSTART.md) (12-07) · [CONFIGURATION](CONFIGURATION.md) (12-07) |
| Understand the design | [ARCHITECTURE](ARCHITECTURE.md) (12-07) · [PRIMITIVES](PRIMITIVES.md) (12-07) |
| Read the papers and studies | [README § Other publications](../README.md#other-publications-from-this-repository), one directory per publication · [PLANO.md](../PLANO.md), the research plan |
| See how it compares with other systems | [COMPARISON](COMPARISON.md) (12-07) · [COMPETITIVE-POSITIONING](COMPETITIVE-POSITIONING.md) (12-07) |
| Contribute | [CONTRIBUTING](../CONTRIBUTING.md) · [CODE_OF_CONDUCT](../CODE_OF_CONDUCT.md) · [SECURITY](../SECURITY.md) |

## Using nox-mem

| Document | What it holds |
|---|---|
| [api-reference.md](api-reference.md) (11-08) · [openapi.yaml](openapi.yaml) · [openapi/](openapi/) | HTTP API reference and the OpenAPI spec |
| [POSTMAN.md](POSTMAN.md) (06-23) | Postman / Insomnia / Bruno collection |
| [TUTORIAL.md](TUTORIAL.md) (05-22) · [USE-CASES.md](USE-CASES.md) (05-22) | first memory-enabled agent; usage patterns |
| [SELF-HOST.md](SELF-HOST.md) (06-23) | self-hosting guide |
| [PERFORMANCE.md](PERFORMANCE.md) (06-23) · [cost-model.md](cost-model.md) (06-30) | performance numbers; cost model |
| [FAQ.md](FAQ.md) (05-21) · [GLOSSARY.md](GLOSSARY.md) (06-04) | questions and terms |
| [LICENSE-CLARIFICATIONS.md](LICENSE-CLARIFICATIONS.md) (05-18) | license notes |

## Project state (living documents, in Portuguese)

| Document | What it holds |
|---|---|
| [HANDOFF.md](HANDOFF.md) | current state, agenda and next action; older entries in [../handoffs/_archive/](../handoffs/_archive/) |
| [ROADMAP.md](ROADMAP.md) | what comes next and in what order |
| [DECISIONS.md](DECISIONS.md) | decisions with their reasons, and the «NÃO FAZEMOS» (will not do) list |
| [VISION.md](VISION.md) | long-term vision (v16) |
| [../CLAUDE.md](../CLAUDE.md) · [REGRAS-CRITICAS.md](REGRAS-CRITICAS.md) | operating rules for agents working here: short version and detail |
| [INCIDENTS.md](INCIDENTS.md) | incident log |
| [CONVENTIONS.md](CONVENTIONS.md) (06-30) | detailed conventions |
| [EVOLUTION.md](EVOLUTION.md) (06-30) | version history up to v3.6d; later versions are in the `nox-mem` CHANGELOG |
| [HISTORY-REWRITE-2026-11-08.md](HISTORY-REWRITE-2026-11-08.md) | the 2026-11-08 rewrite of this repository's git history |

## Operations

| Document | What it holds |
|---|---|
| [RUNBOOKS.md](RUNBOOKS.md) (09-01) · [../runbooks/](../runbooks/) | incident runbooks: restore from snapshot, rollbacks, DR drill |
| [REINDEX-EMERGENCY-FIX-RUNBOOK.md](REINDEX-EMERGENCY-FIX-RUNBOOK.md) (06-30) | recovery after a damaging reindex |
| [A2-TIER3-OPERATOR-CARD.md](A2-TIER3-OPERATOR-CARD.md) and the four A2-TIER3 guides ([deployment](A2-TIER3-DEPLOYMENT-MASTER.md), [migration](A2-TIER3-MIGRATION-RUNBOOK.md), [reads audit](A2-TIER3-READS-AUDIT-GUIDE.md), [checkpoints](A2-TIER3-CHECKPOINTS-GUIDE.md)) · [AUDIT-PUBKEY.md](AUDIT-PUBKEY.md) | encrypted backups and signed audit checkpoints (May–June 2026) |
| [perf-regression.md](perf-regression.md) (06-30) | the performance regression gate |
| [security/](security/) · [ops/](ops/) · [incidents/](incidents/) · [post-mortems/](post-mortems/) · [adr/](adr/) | threat model, operational notes, incident write-ups, architecture decision records |

## Research

| Path | What it holds |
|---|---|
| [../paper/](../paper/) | Paper 1 (manuscript, build, CHANGELOG) |
| `../paper-*/`, `../paper2-interventional/`, `../paper3-construction/`, `../note-*/`, `../datanote-telemetry/`, `../synthetic-ptbr/` | one directory per later publication (manuscript, pre-registration, analysis code, `PROVENANCE.json`) |
| [../eval/](../eval/) · [../benchmark/](../benchmark/) | evaluation harnesses and study protocols; cross-system harness |
| [../specs/](../specs/) ([INDEX](../specs/INDEX.md)) · [../audits/](../audits/) | specs with the verified state of each; post-change audits |
| [research/](research/) | research notes |
| [ESTADO-DOS-PAPERS-2026-09-12.md](ESTADO-DOS-PAPERS-2026-09-12.md) | snapshot of the papers' state on 2026-09-12 |
| [STANFORD-OUTREACH.md](STANFORD-OUTREACH.md) · [STANFORD-A1-A3-MESSAGE.md](STANFORD-A1-A3-MESSAGE.md) (09-08) | research collaboration outreach |

## Contributing

| Document | What it holds |
|---|---|
| [CONTRIBUTING.md](CONTRIBUTING.md) (06-30) · [CONTRIBUTOR-ONBOARDING.md](CONTRIBUTOR-ONBOARDING.md) (05-18) | contribution guide (Portuguese) and onboarding |
| [AGENTS-PLAYBOOK.md](AGENTS-PLAYBOOK.md) (05-18) | multi-agent session patterns |

## Historical (kept for traceability; not current)

- **Launch preparation, May–June 2026.** Pricing was suspended on 2026-11-08 until there is measured external use
  (ROADMAP §9, item 8), and ROADMAP item B8 requires auditing these texts before any launch:
  `launch-*.md` (11 files), [outreach-templates.md](outreach-templates.md), [launch-assets/](launch-assets/),
  [press-kit/](press-kit/), [marketing/](marketing/), [gtm/](gtm/), [_badges.md](_badges.md).
- **arXiv:** [arxiv-submit-checklist.md](arxiv-submit-checklist.md), [arxiv-endorser-emails.md](arxiv-endorser-emails.md).
  arXiv did not accept the paper on 2026-09-03 (see the README).
- **Competitive analysis of May 2026:** [COMPETITIVE-ANALYSIS-2026-05-19.md](COMPETITIVE-ANALYSIS-2026-05-19.md),
  [competitor-research-zep-2026-05-24.md](competitor-research-zep-2026-05-24.md),
  [paper-inputs-consolidated-2026-05-24.md](paper-inputs-consolidated-2026-05-24.md).
- **Wave deploys of May–June 2026:** [DEPLOY-WAVE-B.md](DEPLOY-WAVE-B.md), [DEPLOY-WAVE-I-P.md](DEPLOY-WAVE-I-P.md),
  [QA-MATRIX-WAVE-B.md](QA-MATRIX-WAVE-B.md).
- **Session logs and reviews:** [SESSION-2026-05-04-FULL-LOG.md](SESSION-2026-05-04-FULL-LOG.md),
  [SESSION-2026-05-05-FULL-LOG.md](SESSION-2026-05-05-FULL-LOG.md), [SESSION-LOG-2026-05-06.md](SESSION-LOG-2026-05-06.md),
  [MORNING-REVIEW-2026-05-18.md](MORNING-REVIEW-2026-05-18.md), [MEMORY-REVIEW-2026-05-18.md](MEMORY-REVIEW-2026-05-18.md).
- **Drafts and seeds:** [_drafts/](_drafts/), [discussions-seed/](discussions-seed/), [workflows-future/](workflows-future/),
  [releases/](releases/), [architecture/](architecture/), [audits/](audits/), [eval/](eval/).
- **Superseded versions:** [_archive/](_archive/) (earlier roadmaps and visions, the `CLAUDE.md` before 2026-12-19,
  the May blocker note on the P5 event bus).

## How this page is maintained

When a document in `docs/` is created, renamed or retired, update this page in the same commit. CI runs
`markdownlint-cli2` on `docs/*.md` (workflow *Lint Docs*).
