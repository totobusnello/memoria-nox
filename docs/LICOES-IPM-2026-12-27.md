# Lições da rejeição do Paper 1 (IP&M, 27/12/2026) e gates para todo estudo ou paper novo

> **Valor de regra.** Todo estudo, protocolo ou manuscrito novo deste repo passa pelos dois gates do fim deste
> arquivo (G1 antes da primeira chamada pontuada, G2 antes de submeter ou depositar). Pedido do Toto em 27/12/2026:
> «grave os erros, aprenda com eles e não vamos repeti-los em nenhum experimento/paper novo».
>
> **Origem.** Carta de rejeição do manuscrito IPM-D-26-10125 (Associate Editor e Editor-in-Chief, 27/12/2026): 8 Major
> Issues e 16 Minor Issues. A carta é do periódico e não está no repo; este arquivo guarda o que ela ensina. Quase
> tudo o que ela aponta **já estava** no nosso `paper/publication/ipm/revision-divergences.md` (86 divergências; dos 75
> itens das quatro auditorias, 54 confirmados, 20 parciais, nenhum refutado). Ou seja: o erro de processo é que a
> auditoria veio **depois** da submissão e a correção foi só de texto, quando os desenhos já estavam fixados.

## Os erros, em ordem de peso

| # | Erro | Como apareceu | Regra que o impede |
|---|---|---|---|
| E1 | **Chamar de «pre-specified» o que não é verificável** | Plano no git, sem registro externo; repo privado numa parte do período; tabelas escritas depois das corridas; análises pós-hoc sustentando números do abstract; links omitidos | Registro com carimbo externo (DOI de depósito ou registro) **antes** da 1ª chamada pontuada. A palavra «pre-specified» só entra se esse registro existir e for anterior às corridas. Cada análise leva a etiqueta PRE ou POST num manifesto; o abstract só usa PRE como resultado principal |
| E2 | **O sistema medido não é o sistema descrito** | O «nox-mem» pontuado era o núcleo do harness (Python), não o pacote; versão nunca registrada; o pacote liberado tinha um bug de conjunção (AND) no ramo lexical | Manifesto do sistema sob teste: versão, commit e hash resolvidos **em tempo de execução** e gravados no `meta` de cada saída. Smoke no artefato liberado de verdade. Cada afirmação diz de qual sistema fala |
| E3 | **Baseline de terceiros fora do default documentado** | Mem0 com `infer=False`, sem BM25 (Chroma), sem spaCy; EverOS pela superfície que exige re-ranker; Zep com embedder trocado | Lista de fidelidade do baseline: ler o README do autor, ler a config efetiva de volta do objeto vivo e provar com um smoke que **cada perna está ativa** (ex.: `bm25_score` positivo). Só se chama «default» o que passou. Perguntar: o autor do baseline objetaria? |
| E4 | **Agrupar efeitos de sinal oposto e ler «sem diferença» como equivalência** | Média ponderada 80/20 pelo tamanho dos benchmarks escondeu −0,031 e +0,230; intervalo que inclui zero virou conclusão prática sobre custo | Resultado principal **por dataset**. Equivalência exige margem fixada antes + teste (TOST) + poder. Plano de multiplicidade (Holm) ou rótulo «exploratório». Intervalo que inclui zero nunca vira «equivalente» nem «sem custo» |
| E5 | **Diagnosticar e consertar nas mesmas queries que avaliam** | O conserto da 3.11.3 saiu do diagnóstico feito nas 2.482 queries; a versão consertada nem foi pontuada | Divisão dev/teste **antes** de qualquer diagnóstico. Score pós-diagnóstico só em queries retidas. O que foi afinado nas queries de avaliação é «diagnóstico», nunca «estimativa» |
| E6 | **Evidência perdida, não versionada ou não entregue** | Amostra canônica perdida com o pod; saídas por consulta «preservadas fora do repo»; seção Data availability sem links; cópia única | Depósito com DOI ao fim de cada corrida (saídas, config, stores, hashes). `manifesto-lastro.py` + 2 cópias. Nada de corrida em disco efêmero sem sincronizar. O código que rodou é commitado **antes** (adaptadores saíram 26 min, 1 h 50 e 2 h 26 depois) |
| E7 | **Auditoria pequena, com leitor LLM e sem cego** | 60 registros; o primeiro leitor foi o Claude (que também escreveu código e texto) e sabia braço e hipótese; kappa 1,00 entre dois LLMs apresentado como confiança | Todo número construído sobre rótulos leva um **painel cego de ≥ 3 famílias de LLM**, fora da família de quem escreveu o estudo **e** fora da família do extrator avaliado (evita autopreferência), com rubrica e corte congelados antes. O painel é **validado contra um subconjunto rotulado por humano cego** (validade = concordância painel × humano; concordância entre LLMs não prova validade). Amostra com largura de IC justificada, e a regra de seleção não enriquece o efeito. Decisão do Toto em 27/12/2026: painel de outras famílias em vez de anotadores externos |
| E8 | **Ablação que premia por construção** | Conjunto sintético com gold escolhido «para o boost ganhar», corrida única, sem intervalo, um componente inerte por erro de chave, run records discordando | Ablação em queries reais e públicas, várias sementes, intervalos. **Todo braço de ablação prova que o interruptor mudou a saída** (contador ou diff); interruptor sem efeito = teste inválido. Arquivos de resultado versionados |
| E9 | **Custo e latência que não se comparam** | Gasto estimado e não medido; hosts e dias diferentes; braços rodando juntos; rede não separada; Mem0 em modo local acima do limite que o próprio Mem0 recomenda; chamadas de LLM do nox-mem fora do custo | Medir todo gasto (medidor, não regra de bolso). Mesmo host, sequencial, ordem rotativa. Separar tempo de rede do local. Rodar o baseline no deploy recomendado por ele. Contar **todas** as chamadas de LLM do sistema |
| E10 | **Comparar com número publicado sem rodar de novo** | Linha do MemOS do paper do benchmark; juiz desconhecido; 33% das questões excluídas sem detalhe | Ou o comparador roda nas mesmas questões com o mesmo juiz, ou não há comparação. Exclusões por motivo, com análise de sensibilidade. Juiz sempre nomeado |
| E11 | **Abstract e título maiores que o corpo** | «EverOS scores highest», «four produced scores», «Extraction is the cost», «single-file», «no LLM on the path», «pre-specified» | Tabela afirmação → seção/tabela → braço → versão, **antes** de redigir o abstract. Estender o `paper/claims_check.py`. Cada qualificador do corpo sobe para o abstract |
| E12 | **Texto e fontes que se contradizem** | Figura 1 contra a seção 3.2; EverOS e EverMemOS; referência copiada do Google Scholar com volume e DOI errados | Conferir referência em Crossref ou no Anthology, nunca no Scholar. Paridade figura × texto como item de checklist. Um nome por sistema |
| E13 | **Procedimento frágil que falha calado** | Crédito do provedor acabou no meio do ingest; o Mem0 devolve `[]` sem erro; extrator estocástico ingerido uma vez | Checar crédito antes de corrida longa. Contar falha pelo **estado do armazém**, nunca pelo contador do adaptador. Braço estocástico: ≥ 3 realizações, ou a limitação sobe para o abstract |
| E14 | **Independência e conflito de interesse** | Autor é o desenvolvedor do pacote avaliado; Claude escreveu código e texto e foi o primeiro leitor da auditoria | Declarar o conflito. Quem escreve não é quem julga. Revisar a declaração quando o produto mudar de natureza |
| E15 | **Auditar depois de submeter** | As 4 auditorias vieram depois da devolução de 29/11; a submissão de 28/11 já carregava as divergências | Auditoria adversarial contra fonte primária **antes** da primeira submissão, feita por quem não escreveu o texto. Livro-razão de afirmações com a fonte primária de cada uma |

## Gate G1: antes da primeira chamada pontuada

- [ ] Protocolo depositado com carimbo externo (DOI ou registro) e hash gravado no arquivo de protocolo. Data do depósito anterior à primeira corrida.
- [ ] Conjuntos dev e teste separados; queries de teste nunca vistas por quem diagnostica (E5).
- [ ] Manifesto do sistema sob teste: versão/commit/hash resolvidos em execução, no `meta` de toda saída (E2).
- [ ] Smoke por baseline mostrando cada perna ativa e a config efetiva lida de volta (E3).
- [ ] Todo código que roda (adaptadores, patches, analisador) já commitado na `main` (E6).
- [ ] Desfecho principal por dataset; margem de equivalência, poder e correção de multiplicidade definidos (E4).
- [ ] Para qualquer medida baseada em rótulo: painel cego de ≥ 3 famílias (fora da família do autor e do extrator), rubrica e corte congelados, mais um subconjunto humano cego para medir a validade do painel (E7).
- [ ] Cada braço de ablação com prova de que o interruptor muda a saída (E8).
- [ ] Medidor de custo ligado; host único, sequencial, ordem rotativa; rede medida à parte (E9).
- [ ] Crédito e cota conferidos; contagem de falha pelo armazém; realizações repetidas do braço estocástico (E13).
- [ ] Destino do lastro definido: depósito com DOI + 2 cópias, `manifesto-lastro.py` rodado (E6).
- [ ] Comparadores rodados nas mesmas questões, mesmo juiz; exclusões previstas por motivo (E10).

## Gate G2: antes de submeter ou depositar um manuscrito

- [ ] Tabela afirmação → fonte → braço → versão cobre cada frase do título, do abstract e dos Highlights (E11).
- [ ] Todas as análises etiquetadas PRE ou POST; só PRE no resultado principal; «pre-specified» só com o DOI anterior às corridas (E1).
- [ ] Auditoria adversarial contra fonte primária por quem não escreveu o texto, **antes** da submissão (E15).
- [ ] Referências conferidas em Crossref ou no Anthology; paridade figura × texto; um nome por sistema (E12).
- [ ] Declarações de IA e de conflito de interesse revisadas contra o estado atual do produto (E14).
- [ ] Data availability com links reais e funcionando, ou o motivo e o canal pelo qual o editor recebe (E6).
- [ ] `python3 tools/provenance.py --check <dir>` e `paper/claims_check.py` passam.
- [ ] `avoid-ai-writing` e vozes depois do texto fechado, como já manda a prática do repo.

## Como usar

Estudo novo: copiar o G1 para o topo do `PROTOCOL.md` e marcar cada item com o commit ou o DOI que o cumpre. Manuscrito
novo: o mesmo com o G2 no `SUBMISSION-CHECKLIST.md`. Item que não se aplica precisa de uma linha dizendo por quê.
