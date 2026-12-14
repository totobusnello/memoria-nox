#!/usr/bin/env python3
"""The data note on the ingestion unit and search settings, as its own Zenodo record (a NEW record).

A copy of note-unconsulted-memory/deposit/deposit-note.py with this note's title, files and status
line. The Zenodo helpers (token, req, md5, sha256, creators, privacy_scan, agrees) are Paper 3's
(paper3-construction/deposit/deposit.py), imported, so every note deposits the same way and the
publish refusal lives in one place.

  --plan            read-only, no token: deposit copy, code files, privacy gate, and whether the
                    note is ready (status line in place, PUB_DATE set).
  --create-draft    WRITE: POST /api/records, reserves the DOI, stores the id in
                    .draft-id-note-v<VERSION> (gitignored). Refuses if it exists.
  --build           local: deposit copy of ../NOTE.md (status line only), the PDF with the
                    DOI line, a code-and-data zip, SHA256SUMS, privacy gate. Never edits
                    ../NOTE.md.
  --fill            WRITE: metadata and files, md5-checked.
  --readback        read-only (token): every metadata field and every file checksum.

This script never publishes (the imported req refuses any /actions/publish URL). Publishing is
manual and the author's.

The archive carries the note, its provenance file, the three studies' protocols and reports, the
small result files they keep in the repository (per-question BEAM scores under opaque keys, the
LongMemEval_S and diagnostic reports, the preservation manifests) and the production-notes audit
the note cites, under their repository paths. The stores, per-attempt traces and scorer tables stay
off the repository, as the note's data availability section says.
"""
import importlib.util
import os
import pathlib
import subprocess
import sys
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
PLAN = HERE.parent
ROOT = PLAN.parent
spec = importlib.util.spec_from_file_location("dep", ROOT / "paper3-construction/deposit/deposit.py")
dep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dep)

VERSION = "1.0"
SLUG = "ingestion-unit-and-search-settings"
MD, PDF = f"{SLUG}-v{VERSION}.md", f"{SLUG}-v{VERSION}.pdf"
CODE = f"code-and-data-v{VERSION}.zip"
FILES = [PDF, MD, CODE, "SHA256SUMS"]
DESC = HERE / f"description-note-v{VERSION}.html"
DRAFT_ID = HERE / f".draft-id-note-v{VERSION}"
PUB_DATE = os.environ.get("PUB_DATE", "")
TITLE = "Ingestion unit and search settings in three retrieval studies of one memory system"
REPO_COMMIT = os.environ.get("NOTE_COMMIT", "")
# paths relative to the repository root: the note, its provenance, and every source it cites
# (docs/HANDOFF.md, cited for the single-copy decision, stays out: it is a working log)
CODE_DOCS = ["note-ingestion-unit/NOTE.md", "note-ingestion-unit/PROVENANCE.json",
             "note-ingestion-unit/README.md", "note-ingestion-unit/pdf-build/build-note-pdf.sh",
             "note-ingestion-unit/deposit/deposit-note.py",
             "eval/q4-comparison/lme-s/PROTOCOL.md", "eval/q4-comparison/lme-s/RESULTS.md",
             "eval/q4-comparison/leg-ablation/PROTOCOL.md", "eval/q4-comparison/leg-ablation/STAGE0.md",
             "eval/q4-comparison/leg-ablation/STAGE-D.md",
             "eval/q4-comparison/confirm-beam/PROTOCOL.md", "eval/q4-comparison/confirm-beam/RESULTS.md",
             "audits/2026-12-13-notes-chunking-diagnostic.md"]
RESULT_DIRS = ["eval/q4-comparison/lme-s/results", "eval/q4-comparison/leg-ablation/stageD-results",
               "eval/q4-comparison/confirm-beam/results-full"]
CODE_FILES = CODE_DOCS + subprocess.run(["git", "ls-files", *RESULT_DIRS], cwd=ROOT, capture_output=True,
                                        text=True, check=True).stdout.split()
SUBJECTS = ["agent memory", "retrieval", "hybrid search", "reciprocal rank fusion", "chunking",
            "LongMemEval", "BEAM", "pre-registration", "data note"]
STATUS_OLD = ("Status: working draft, not deposited, not peer reviewed. A data note, dated: the three studies ran between\n"
              "2026-12-05 and 2026-12-12 on the nox-mem package (versions 3.11.3, 3.11.5 and 3.11.6). Every decimal number and\n"
              "percentage below has an entry in `PROVENANCE.json`, with the versioned file, a string to find in it, and a commit\n"
              "on `main`; a gate checks each one.")


def status_new(doi):
    return (f"Version {VERSION} ({PUB_DATE}), doi:{doi}. Not peer reviewed. A data note, dated: the three "
            "studies ran between 2026-12-05 and 2026-12-12 on the nox-mem package (versions 3.11.3, 3.11.5 "
            "and 3.11.6). Every decimal number and percentage below has an entry in `PROVENANCE.json`, in the "
            "code-and-data archive of this record, with the versioned file, a string to find in it, and a "
            "commit on `main`; a gate checks each one.")


def metadata():
    rel = []
    if REPO_COMMIT:
        rel.append({"identifier": f"https://github.com/totobusnello/memoria-nox/tree/{REPO_COMMIT}/note-ingestion-unit",
                    "scheme": "url", "relation_type": {"id": "issupplementedby"},
                    "resource_type": {"id": "software"}})
    return {
        "resource_type": {"id": "publication-preprint"},
        "title": TITLE,
        "publication_date": PUB_DATE,
        "creators": dep.creators(),
        "description": DESC.read_text(encoding="utf-8"),
        "version": VERSION,
        "publisher": "Zenodo",
        "languages": [{"id": "eng"}],
        "rights": [{"id": "cc-by-4.0"}],
        "subjects": [{"subject": s} for s in SUBJECTS],
        "related_identifiers": rel,
    }


def readiness(text):
    """Every reason the manuscript is not ready to deposit; empty when it is."""
    why = []
    if text.count(STATUS_OLD) != 1:
        why.append("the status anchor is missing or repeated")
    if not PUB_DATE:
        why.append("PUB_DATE is not set")
    return why


def deposit_text(doi="10.5281/zenodo.RESERVED"):
    text = (PLAN / "NOTE.md").read_text(encoding="utf-8")
    why = readiness(text)
    assert not why, "not ready to deposit: " + "; ".join(why)
    text = text.replace(STATUS_OLD, status_new(doi))
    assert "not deposited" not in text
    return text


def gates():
    for cmd in (["python3", "-I", "tools/provenance.py", "--check", "note-ingestion-unit"],):
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        print("  " + (r.stdout.strip() or r.stderr.strip()).splitlines()[-1])
        if r.returncode:
            return False
    return True


def build():
    if not DRAFT_ID.exists():
        sys.exit(f"no {DRAFT_ID.name} — run --create-draft first")
    doi = f"10.5281/zenodo.{DRAFT_ID.read_text().strip()}"
    (HERE / MD).write_text(deposit_text(doi), encoding="utf-8")
    env = dict(os.environ, NOTE_MD=str(HERE / MD),
               NOTE_LINE=f"Version {VERSION} · doi:{doi}")
    r = subprocess.run(["bash", str(PLAN / "pdf-build/build-note-pdf.sh")], env=env,
                       capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip()[-600:])
    assert r.returncode == 0, "pdf build failed"
    (PLAN / "pdf-build/NOTE.pdf").replace(HERE / PDF)
    pdftext = subprocess.run(["pdftotext", "-enc", "UTF-8", str(HERE / PDF), "-"],
                             capture_output=True).stdout.decode()
    assert doi in pdftext, "the DOI is not in the PDF text"
    with zipfile.ZipFile(HERE / CODE, "w", zipfile.ZIP_DEFLATED) as z:
        for f in CODE_FILES:
            zi = zipfile.ZipInfo(f, (2026, 12, 14, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, (ROOT / f).read_bytes())
    (HERE / "SHA256SUMS").write_text(
        "\n".join(f"{dep.sha256((HERE / n).read_bytes())}  {n}" for n in (PDF, MD, CODE)) + "\n")
    findings = dep.privacy_scan(MD, (HERE / MD).read_bytes())
    findings += dep.privacy_scan(PDF + " (text)", pdftext)
    findings += dep.privacy_scan(PDF + " (bytes)", (HERE / PDF).read_bytes().decode("latin-1"))
    with zipfile.ZipFile(HERE / CODE) as z:
        for n in z.namelist():
            findings += dep.privacy_scan(f"{CODE}:{n}", z.read(n))
    findings += dep.privacy_scan("description", DESC.read_text())
    for f in findings:
        print("  PRIVACY", f)
    assert not findings, "privacy gate failed"
    for n in FILES:
        print(f"  {n}  {(HERE / n).stat().st_size} B  md5:{dep.md5(HERE / n)}")
    print(f"build ok with DOI {doi}")
    return 0


def plan():
    text = (PLAN / "NOTE.md").read_text(encoding="utf-8")
    print(f"note: {len(text.split())} words · title: {TITLE}")
    ok_gates = gates()
    why = readiness(text)
    missing = [f for f in CODE_FILES if not (ROOT / f).exists()]
    for f in CODE_FILES:
        print(f"  {'ok ' if f not in missing else 'MISSING'} {f}")
    fnd = dep.privacy_scan("note", text)
    fnd += dep.privacy_scan("description", DESC.read_text()) if DESC.exists() else []
    for f in CODE_FILES:
        if f not in missing:
            fnd += dep.privacy_scan(f, (ROOT / f).read_bytes())
    for f in fnd:
        print("  PRIVACY", f)
    for w in why:
        print("  NOT READY", w)
    print(f"commit for the software link: {REPO_COMMIT or 'NOT SET (NOTE_COMMIT)'}")
    print(f"\ngates {'PASS' if ok_gates else 'FAIL'} · privacy {'PASS' if not fnd else 'FAIL'} · "
          f"code files {'PASS' if not missing else 'FAIL'} · description "
          f"{'PASS' if DESC.exists() else 'FAIL'} · ready {'YES' if not why else 'NO'}")
    return 0 if ok_gates and not fnd and not missing and DESC.exists() and not why and REPO_COMMIT else 1


def create_draft():
    if DRAFT_ID.exists():
        sys.exit(f"refusing: {DRAFT_ID.name} already exists ({DRAFT_ID.read_text().strip()})")
    why = readiness((PLAN / "NOTE.md").read_text(encoding="utf-8"))
    if why:
        sys.exit("refusing: " + "; ".join(why))
    tok = dep.token()
    st, d = dep.req("POST", "/records", {"metadata": metadata(), "access":
                    {"record": "public", "files": "public"}, "files": {"enabled": True}}, tok)
    assert st in (200, 201), f"draft: {st} {d}"
    rid = d["id"]
    DRAFT_ID.write_text(str(rid) + "\n")
    st2, d2 = dep.req("POST", f"/records/{rid}/draft/pids/doi", {}, tok)
    print(f"draft {rid} · reserve doi {st2} · {d2.get('pids', {}).get('doi', {}).get('identifier')}")
    return 0


def fill():
    tok, rid = dep.token(), DRAFT_ID.read_text().strip()
    st, _ = dep.req("PUT", f"/records/{rid}/draft", {"metadata": metadata()}, tok)
    assert st == 200, f"metadata PUT: {st}"
    for n in FILES:
        dep.req("DELETE", f"/records/{rid}/draft/files/{n}", None, tok)
    st, _ = dep.req("POST", f"/records/{rid}/draft/files", [{"key": n} for n in FILES], tok)
    assert st in (200, 201), f"file init: {st}"
    for n in FILES:
        st, _ = dep.req("PUT", f"/records/{rid}/draft/files/{n}/content",
                        (HERE / n).read_bytes(), tok, ctype="application/octet-stream")
        assert st in (200, 201), f"upload {n}: {st}"
        st, d = dep.req("POST", f"/records/{rid}/draft/files/{n}/commit", {}, tok)
        assert st == 200, f"commit {n}: {st}"
        assert d["checksum"] == f"md5:{dep.md5(HERE / n)}", f"checksum mismatch on {n}"
        print(f"  {n} ok {d['size']} B")
    print("draft filled. This script does not publish.")
    return 0


def readback():
    tok, rid = dep.token(), DRAFT_ID.read_text().strip()
    st, d = dep.req("GET", f"/records/{rid}/draft", None, tok)
    assert st == 200, f"readback: {st}"
    bad = [k for k, v in metadata().items() if not dep.agrees(v, d["metadata"].get(k))]
    st, f = dep.req("GET", f"/records/{rid}/draft/files", None, tok)
    remote = {e["key"]: e.get("checksum") for e in f.get("entries", [])}
    bad += [f"file:{n}" for n in FILES if remote.get(n) != f"md5:{dep.md5(HERE / n)}"]
    print(f"doi: {d.get('pids', {}).get('doi', {}).get('identifier')}")
    print(f"files: {sorted(remote)}")
    print(f"divergent: {bad or 'none'}")
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:] or ["--plan"]
    fn = {"--plan": plan, "--create-draft": create_draft, "--build": build,
          "--fill": fill, "--readback": readback}.get(a[0])
    if not fn:
        sys.exit(__doc__)
    sys.exit(fn())
