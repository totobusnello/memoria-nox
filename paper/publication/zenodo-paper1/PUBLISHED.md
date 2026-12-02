# Paper 1 — publicado no Zenodo em 2026-09-07

> **Versão atual: v1.0.7 (errata, 2026-12-02)**, DOI [`10.5281/zenodo.24753587`](https://doi.org/10.5281/zenodo.24753587);
> ver a seção v1.0.7 no fim. Nota de 2026-09-29, mantida: **v1.0.2**, DOI [`10.5281/zenodo.23041503`](https://doi.org/10.5281/zenodo.23041503),
> publicada em 2026-09-29 (registro <https://zenodo.org/records/23041503>). Conferido pela API
> logo após o publish: `is_published` true, `is_latest` true, versão 1.0.2, PDF
> `md5:0d4059bf07363980f0de71dde830f149` (332.314 B, igual ao `paper/build/` em `ca83841`),
> único related identifier = o repo memoria-nox. O resto deste arquivo descreve a v1.0.

**DOI: [`10.5281/zenodo.22649269`](https://doi.org/10.5281/zenodo.22649269)**
Concept DOI (sempre a última versão): [`10.5281/zenodo.22649268`](https://doi.org/10.5281/zenodo.22649268)
Registro: <https://zenodo.org/records/22649269>

Conferido **por fora**, não pela tela, logo após o publish:

| checagem | resultado |
|---|---|
| `is_published` / `is_draft` | `True` / `False` |
| provider do DOI | `datacite` — foi cunhado pelo Zenodo |
| `doi.org` resolve | HTTP 302 → Zenodo |
| PDF baixado da URL pública | 353.686 B, `sha256:a984c187…de9e` — **byte a byte igual ao local** |
| data · versão · licença · idioma | 2026-09-07 · 1.0 · CC BY 4.0 · `eng` |
| description | 5.215 B, íntegra, com os seis limitadores |

## 🔴 O defeito que quase publicou um registro SEM DOI

O formulário estava em **"Yes, I already have one"** (`radioGroup=unmanaged`) com o campo
de DOI externo **vazio**. Nesse estado o Zenodo não cunha DOI — o registro sairia sem
identificador, que é exatamente o único propósito do depósito.

Duas lições, e a segunda é a que se repete:

1. **O gate do `deposit.sh` conferia tudo menos a coisa que o depósito existe para
   produzir.** Título, autor, licença, publisher, description, idioma, arquivo e checksum:
   todos verificados. Se um DOI seria emitido: não verificado. Guarda escrito para o
   acessório, cego para o essencial.
2. **Clique executado não é campo alterado.** O primeiro clique foi no `<input>` do radio
   e o React ignorou; o estado continuou `unmanaged`. Só o clique no `<label>` pegou. Se a
   confirmação tivesse sido "cliquei, então está resolvido" em vez de reler o DOM, o
   defeito teria sobrevivido à própria correção.

⚠️ E o diagnóstico foi obtido lendo o rótulo **ligado a cada radio pelo DOM**, não a
captura de tela: em 1456×812 os dois radios ficam no rodapé, cortados, e a bolinha marcada
é indistinguível a olho. Pixel não é estado.

⚠️ Nota honesta sobre o que **não** foi possível provar antes: `pids` no rascunho
permanecia `{}` mesmo depois da correção, porque o DOI só é cunhado no publish. A
correção eliminou o estado em que ele certamente **não** sairia; que ele sairia só ficou
provado depois, pelo readback acima.

## Reabrir para corrigir metadados

Arquivos são imutáveis. Metadados não:

    TOK=$(tr -d '\r\n' < ~/.config/secrets/ZENODO_TOKEN)
    # cria/abre o rascunho de EDIÇÃO do registro publicado (não é versão nova)
    curl -X POST -H "Authorization: Bearer $TOK" \
      https://zenodo.org/api/records/22649269/draft

Depois um `PUT` no mesmo endpoint e um `POST .../draft/actions/publish`. **Não** cria DOI
novo. Para trocar o **arquivo** seria preciso versão nova — e versão nova é DOI novo e
permanente.

## O que este DOI não resolve

O arXiv **não aceitou** o manuscrito em 2026-09-03, e a condição que invocou é endosso de
*journal*. **Nenhum DOI de repositório satisfaz aquela condição.** A apelação é ativo de
uso único e, negada, é permanente — não gastar com este DOI na mão. O caminho é o §6 como
paper próprio para a TMLR.

## v1.0.3 — publicada 2026-10-04

- Registro **23130276**, DOI da versão **`10.5281/zenodo.23130276`** (conceito `10.5281/zenodo.22649268`, que agora resolve para ela).
- Arquivo único `paper-tecnico-nox-mem.pdf`, 73 páginas, `md5:c18493679afd999c698c2f3492a5bcbb`, conferido pela API pública depois do publish; `doi.org` responde 200.
- Rascunho criado e preenchido por `deposit-v103.py` (nova versão a partir da v1.0.2 publicada, metadados normalizados para o shape RDM, ORCID no autor, bloco "What changed in v1.0.3"); o botão Publish foi do Toto.
- Conteúdo: partes A–G do `paper/CHANGELOG.md` (declaração de uso de IA generativa, retirada da linguagem de produto, correções verificadas contra artefatos e fontes, auditoria completa, revisão Fable, revisão de regressão do Codex). Nenhum resultado de manchete mudou.

**Atualização da nota abaixo (2026-10-04):** o Toto decidiu usar a apelação do arXiv com esta versão, porque a rota TMLR ficou bloqueada (sem acesso). A carta está fora do repositório público.

## v1.0.4 — publicada 2026-10-04 (~19:10 BRT)

- Registro **23146205**, DOI da versão **`10.5281/zenodo.23146205`** (o conceito `10.5281/zenodo.22649268` agora resolve para ela).
- Arquivo único `paper-tecnico-nox-mem.pdf`, 73 páginas, `md5:d02ba2d6e4a40f6ee6b00ee733005a0b`, conferido pela API pública depois do publish; `doi.org` responde 200.
- Revisão só de escrita (skill `avoid-ai-writing`): paridade mecânica idêntica à v1.0.3 em números, notas, referências, citações, links, cabeçalhos e tabelas (`paper2-interventional/_sprint-2026-10-04/noxmem-v104/parity-v104.py`); revisão de regressão do Codex com 1 achado corrigido. Rascunho por `deposit-v104.py`; Publish do Toto. É a versão anexada à apelação do arXiv.

## v1.0.5 — publicada 2026-10-04

- Registro **23146389**, DOI da versão **`10.5281/zenodo.23146389`**.
- Arquivo único `paper-tecnico-nox-mem.pdf`, 73 páginas, `md5:7c1c29f8acf75fcde45dacdf07dc90ca`, conferido pela API pública depois do publish; `doi.org` responde 200.
- Só a primeira página: ORCID, endereço de contato, DOIs e link do repositório; a nota do host de medição foi para o início do §5.7. Rascunho por `deposit-v105.py`; Publish do Toto.

## v1.0.6 — publicada 2026-10-04

- Registro **23147633**, DOI **`10.5281/zenodo.23147633`**, PDF de 74 páginas `md5:6bf378c01d8e35b672f5b66e899c6f86`. Rascunho por `deposit-v106.py`.
- Correção do scorer do §6 (id recuperado repetido passa a contar uma vez): nove valores do Mem0 mudam no máximo 0,004, nenhuma ordem ou sinal muda. Redação do §6.3.2 corrigida (efeito líquido da colisão e da ablação de tipo de tarefa não isolado). Ver `paper/CHANGELOG.md`.
- Evidência por query do §6: dataset `10.5281/zenodo.23146656` (rascunho, aguarda Publish).

## v1.0.7 (errata) — publicada 2026-12-02

- Registro **24753587**, DOI **`10.5281/zenodo.24753587`**; o conceito `10.5281/zenodo.22649268` resolve para ela.
- Versão de errata: o PDF do relatório é o da v1.0.6 sem mudança (`md5:6bf378c01d8e35b672f5b66e899c6f86`,
  316.672 B), mais `erratum-v1.0.7.pdf` (8 p., `md5:abcfe280cd1cb374320d4acb84ed0157`) e `erratum-v1.0.7.md`
  (`md5:2a8ab7c93c3dd04ec93e550ba1ff2281`) com 29 itens. O aviso de 350 palavras abre a descrição.
- Conferido pela API pública depois do publish: versão 1.0.7, `versions/latest` do conceito = 24753587, os três
  arquivos baixados da URL pública com o md5 acima, `doi.org` responde 302 para o Zenodo.
- Origem: auditoria das afirmações do relatório e corridas do protocolo v2 (rc5). Revisada
  por Codex e Kimi antes do publish; dois itens do rascunho saíram por serem falsos ou não serem erro (visibilidade
  do repositório; flags de filtro temporal, presentes no npm 3.4.0 antes da v1.0.6).
- Rascunho por `deposit-v107.py` (nova versão a partir da v1.0.6, importa o PDF, sobe a errata, readback de todos os
  campos, recusa publicar); Publish do Toto.
