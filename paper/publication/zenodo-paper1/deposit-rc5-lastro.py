#!/usr/bin/env python3
"""Creates two Zenodo DRAFTS for the RC5 (protocol v2) lastro: a public evidence package and a
restricted-files package. NEVER publishes: any /actions/publish URL is refused; Publish is the owner's.
Token: ZENODO_TOKEN in the environment (never printed). Usage: deposit-rc5-lastro.py public|restricted
Resumes the same draft through .draft-id-rc5-<which>. The restricted draft points at the public
record's reserved DOI, so run `public` first."""
import hashlib, json, os, pathlib, subprocess, sys, tarfile, urllib.request, urllib.error

HERE = pathlib.Path(__file__).resolve().parent
HOME = pathlib.Path.home()
PUB = HOME / "Backups/rc5-deposito-2026-12-27/publico"
LASTRO = HOME / "Backups/rc5-lastro-2026-12-27"
API = "https://zenodo.org/api"
TOK = os.environ["ZENODO_TOKEN"]
RDM = "application/vnd.inveniordm.v1+json"
which = sys.argv[1] if len(sys.argv) > 1 else sys.exit("public|restricted")
IDF = HERE / f".draft-id-rc5-{which}"
CREATOR = [{"person_or_org": {"type": "personal", "name": "Busnello, Luiz Antonio", "given_name": "Luiz Antonio",
            "family_name": "Busnello"}, "affiliations": [{"name": "Independent Researcher"}]}]


def call(method, path, body=None, ctype="application/json", raw=None, size=None):
    if "/actions/publish" in path:
        sys.exit("refusing to publish: the Publish button is the owner's")
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + TOK)
    req.add_header("Accept", RDM)
    if data is not None:
        req.add_header("Content-Type", ctype)
    if size is not None:
        req.add_header("Content-Length", str(size))
    try:
        with urllib.request.urlopen(req, timeout=3600) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} on {method} {path}: {e.read()[:800]!r}")


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def build_public_files(tmp):
    """The folder made by prep-rc5-public.py (deterministic bundle + proof files)."""
    d = HOME / "Backups/rc5-deposito-2026-12-27/upload-public"
    if not d.is_dir():
        sys.exit("run prep-rc5-public.py first")
    return sorted(d.iterdir())


PUBLIC_DESC = """<p>Evidence package for the protocol-v2 ("RC5") runs of a comparison between Mem0 and nox-mem on retrieval over
LoCoMo (turns) and LongMemEval (sessions). The author develops nox-mem, one of the two systems. The manuscript that used these runs was
rejected by <em>Information Processing &amp; Management</em> on 2026-12-27. The decision letter is not part of this record; the objections as the author summarises them were: results called "pre-specified" without external
verification, pooled effects of opposite sign, a measured system that differs from the described one, and evidence that was lost or not delivered.
This record is the evidence as it stands. It does not claim that those objections are resolved. A revised study with a new protocol is planned.</p>
<p><strong>No pre-registration.</strong> There is no external registry entry or independent timestamp for the protocol or the analysis script. The bundled
protocol and results note say "pre-registered" and "pre-specified"; those are the author's words. What can be shown is only the ordering below, from
git metadata the author controls. That metadata puts the analysis script (commit 242ee88) at 2026-11-29T14:14:17Z and the earliest recorded start of a scored search (N-core) at
2026-11-29T14:45:11Z, 30 minutes 54 seconds later. Eight of the nine output files record a start time (<code>arm-start-times.tsv</code>); N-prod-s has none. These records
cannot date the whole protocol or show that it came before every scored call. The protocol text, not a log, says ingestion began in the same minute as the commit.</p>
<p><strong>Read the results per dataset.</strong> The results note has a dated correction at its top; sentences below it that the correction supersedes were left as written.
Overall figures are averaged over queries (1,982 LoCoMo, 500 LongMemEval). Of the six contrasts listed in the protocol, the point estimate changes sign between datasets in four: M1 minus M0, M1 minus N-core, M1 minus N-prod (the LoCoMo
interval includes zero) and M-default minus N-prod (-0.070 on LoCoMo, +0.187 on LongMemEval, pooled interval includes zero). M0 minus M0-off and N-prod minus N-core keep their sign. The post-hoc M0 minus N-core contrast also changes sign.</p>
<p><strong>What was measured.</strong> N-core is the evaluation harness, not the npm package. N-prod is package 3.11.2 with its knowledge-graph path off.
M-default is Mem0 as documented plus two protocol amendments (fastembed installed; reasoning-model flag set; A1 and A2 in the protocol). The Mem0 search code
of the earlier run (rc4) was never committed. M-default and N-prod also differ in embedder and vector store, so their contrast does not isolate one cause.
The scored runs are RC5 only: not rc4, BEAM, LME-S or the leg-ablation study, although the code archive also holds some files of earlier work.
An OpenAI credit outage interrupted an ingest on 2026-11-30. The zero ingest-error counts in the results note describe the ingest logs kept after the resume;
the rows cut before the resume are in the restricted record (<code>ingest.jsonl.pre-429-cut-*</code> in the M1, M1s and M-default store archives, launcher logs in <code>runs-rest</code>).</p>
<p><strong>Correction to the protocol text.</strong> Section 2 of the protocol says that every script was committed before the first scored call and that each output records the effective configuration, package list and model identifiers.
Git shows the N-prod search script was added at 2026-11-29T15:55:33Z, after the N-core scored search had started (14:45:11Z) and before the N-prod one (16:44:43Z); the ablation and latency scripts came later still. What each output records differs by arm.</p>
<p><strong>Contents.</strong> <code>rc5-public-bundle.tar.gz</code> holds the nine per-query output files, the frozen analysis report, the audit labels
(ids and verdicts, no source text), the post-hoc analysis, diagnostics, latency and spend files, the divergence ledger, <code>TRANSFORMS.tsv</code>, and a
preservation export of the repository code taken at commit 4a3d2399 (2026-12-02), a descendant of 242ee88; <code>analyze.py</code> is the same git blob in both. The export is not a
per-arm environment map, and 4a3d2399 is not an ancestor of the main branch after the squash merge, so use the archive rather than the hash. The per-query files are transformed copies: question text was removed, local paths were removed where present (<code>TRANSFORMS.tsv</code> counts them per file, with the sha256 before and after),
and relative path fields such as the queries file name remain. Each result is only an id and a score; the error field is null in all 20,838 rows. Each row also holds the question id (a string), dataset, category, gold ids and latency, and each file holds run metadata.
The code archive and some paths in it keep <code>/root/...</code> execution directories (30 matches, in files already public in the repository). The protocol, the results note, the manifest,
<code>reproduction-check.txt</code>, <code>leak-scan-2026-12-27.txt</code> and <code>reproduction-report.json</code>, <code>RIGHTS-INVENTORY.md</code>, <code>NOTICES.md</code>, <code>rescore-from-public.py</code>, <code>corpus-overlap-2026-12-27.txt</code>,
<code>arm-start-times.tsv</code> and <code>PUBLIC-SHA256SUMS.txt</code> (sha256 of the other twelve files in this record, the bundle among them, and of each of the 24 bundle members; the nested code archive is one entry) are also uploaded as separate files.</p>
<p><strong>Re-scoring.</strong> <code>rescore-from-public.py</code> repeats the scoring from this record alone: it compares 359 values of the frozen report (input paths left out) and none differs.
The nine <code>source_sha256</code> fields of the frozen report are not written by the archived <code>analyze.py</code>. The check was run by the author's assistant, not by an independent party, and no retrieval was repeated.</p>
<p><strong>Rights.</strong> CC BY-NC 4.0 applies to the material the depositor can license; the code stays under the MIT licence of its repository, and the corpora keep their own terms. See <code>NOTICES.md</code> and
<code>RIGHTS-INVENTORY.md</code>. The outputs carry question ids, gold ids, retrieved ids and scores, which can be matched with the upstream datasets. A comparison with the corpora and questions found no shared run of eight words
(<code>corpus-overlap-2026-12-27.txt</code>); shorter excerpts and paraphrases would not be detected. The pattern scan (<code>leak-scan-2026-12-27.txt</code>) looks for secret formats, e-mail and IPv4 addresses, some host names and Unix user paths, nothing else.</p>
<p><strong>Restricted companion.</strong> The stores, the query file and the audited records with their source text are in a separate record with restricted
files (DOI 10.5281/zenodo.25685802).</p>"""

RESTRICTED_DESC = """<p>Restricted-file companion of the public record 10.5281/zenodo.25685603, an evidence package for the protocol-v2 ("RC5") runs of a
Mem0 and nox-mem comparison. The manuscript was rejected by <em>Information Processing &amp; Management</em> on 2026-12-27, and the author develops nox-mem. Read the public
description first for scope and caveats. Access is by request and the author decides each one; the author asks requesters to use the access for non-commercial research. That is an access policy. It does not add to or take away from the licences of the material: the files contain text derived
from LoCoMo (CC BY-NC 4.0) and LongMemEval (MIT), whose terms stay with those corpora.</p>
<p><strong>Archives.</strong> <code>stores-M0</code> (shared by arms M0 and M0-off), <code>stores-M1</code>, <code>stores-M1s</code>, <code>stores-Mdefault</code>, <code>stores-Nprod</code>,
<code>stores-Nprod-s</code>; <code>runs-rest</code>, delivered as five parts <code>runs-rest.tar.zst.part-aa</code> to <code>-ae</code> (2.19 GB together) (logs, the audit sample with source text, diagnostics, and the RC5 ablation and latency runs); <code>data</code> (the LoCoMo and LongMemEval files as the runs read them, and the queries file);
<code>code-config</code> (run scripts and requirements); <code>mac-origin-ncore</code> (N-core and N-prod outputs, latency runs and smoke: an allow-listed subset of a larger preserved archive, with the local account path and a host name replaced in text files; <code>MAC-ORIGIN-NCORE-FILES.tsv</code> gives each file before and after). The N-core arms have no store archive of their own.
The logs of the ingest that an OpenAI credit outage interrupted on 2026-11-30 are in <code>runs-rest</code>. Rebuild it with <code>cat runs-rest.tar.zst.part-* &gt; runs-rest.tar.zst</code>; the sha256 of each part and of the whole file are in <code>RUNS-REST-PARTS-SHA256.tsv</code>, and the whole-file hash is also in <code>ARCHIVES-SHA256.tsv</code>.</p>
<p><strong>Integrity.</strong> <code>ARCHIVES-SHA256.tsv</code> (the nine server archives, <code>environment.txt</code> and <code>SOURCE-FILES-SHA256.tsv</code>; <code>mac-origin-ncore.sha256</code> holds the digest of <code>mac-origin-ncore</code>), <code>SOURCE-FILES-SHA256.tsv</code> (sha256 of the 13,889 regular files of <code>runs/</code> and <code>data/</code>; it does not list the members of <code>code-config</code> or <code>mac-origin-ncore</code>, and no symlink is hashed), <code>MANIFESTO-LASTRO-RC5.json</code>
(what was verified, and what was not: no store was opened or searched after copying). Extract with <code>zstd -dc FILE | tar -xf -</code> on a case-sensitive filesystem. The paths in <code>SOURCE-FILES-SHA256.tsv</code> start with <code>runs/</code> or <code>data/</code>: extract the six store archives and <code>runs-rest</code> into a folder named <code>runs</code>, extract <code>data</code> beside it (it creates <code>data/</code>), and verify from the parent folder. Note that <code>runs/Nprod.log</code> and <code>runs/nprod.log</code> differ only in case.</p>
<p><strong>Notices.</strong> <code>NOTICES.md</code> gives attribution and licences. Some archives contain installed third-party packages, which keep their own licences.</p>
<p><strong>Not here.</strong> The BEAM, LME-S and leg-ablation stores (separate studies, kept only on the research machine) and the rc4 Mem0 search code, which was never committed.
All archives were scanned on 2026-12-28 for host names, server paths, the author's project names and key patterns. What remains: a research host name in one latency log inside <code>runs-rest</code>, package code that
mentions server paths, example keys in that code, and e-mail-shaped strings and place names that come from the dataset text. Pattern scans are not a full review.</p>"""

tmp = pathlib.Path(os.environ.get("TMPDIR", "/tmp")) / "rc5-zenodo"
tmp.mkdir(exist_ok=True)
if which == "public":
    files, title, desc, lic = build_public_files(tmp), \
        "Evidence package for the protocol-v2 comparison of Mem0 and nox-mem (per-query outputs, analysis code, reports)", \
        PUBLIC_DESC, "cc-by-nc-4.0"
    access = {"record": "public", "files": "public"}
    related = [{"identifier": "https://github.com/totobusnello/memoria-nox", "scheme": "url",
                "relation_type": {"id": "issupplementedby"}, "resource_type": {"id": "software"}}]
else:
    files = sorted(f for f in LASTRO.glob("*.tar.zst") if f.name not in ("runs-rest.tar.zst", "mac-origin.tar.zst")) + sorted((LASTRO / "runs-rest-parts").glob("runs-rest.tar.zst.part-*")) + [LASTRO / "RUNS-REST-PARTS-SHA256.tsv", LASTRO / "ARCHIVES-SHA256.tsv", LASTRO / "SOURCE-FILES-SHA256.tsv", LASTRO / "environment.txt", HOME / "Backups/rc5-deposito-2026-12-27/proof/NOTICES.md", HOME / "Backups/rc5-deposito-2026-12-27/restricted-dist/mac-origin-ncore.tar.zst", HOME / "Backups/rc5-deposito-2026-12-27/restricted-dist/mac-origin-ncore.sha256", HOME / "Backups/rc5-deposito-2026-12-27/restricted-dist/MAC-ORIGIN-NCORE-FILES.tsv", LASTRO / "MANIFESTO-LASTRO-RC5.json"]
    title, desc, lic = "Restricted files of the protocol-v2 comparison of Mem0 and nox-mem (stores, logs, queries)", \
        RESTRICTED_DESC, "cc-by-nc-4.0"
    access = {"record": "public", "files": "restricted"}
    related = [{"identifier": "https://github.com/totobusnello/memoria-nox", "scheme": "url",
                "relation_type": {"id": "issupplementedby"}, "resource_type": {"id": "software"}}]
    pub_id = (HERE / ".draft-id-rc5-public").read_text().strip()
    pub = call("GET", f"/records/{pub_id}/draft")
    pdoi = (pub.get("pids") or {}).get("doi", {}).get("identifier")
    if pdoi:
        related.append({"identifier": pdoi, "scheme": "doi", "relation_type": {"id": "issupplementto"},
                        "resource_type": {"id": "dataset"}})
meta = {"resource_type": {"id": "dataset"}, "title": title, "publication_date": "2026-12-27", "version": "1.0.0",
        "creators": CREATOR, "rights": [{"id": lic}], "description": desc, "publisher": "Zenodo",
        "subjects": [{"subject": s} for s in ("agent memory", "retrieval evaluation", "LoCoMo", "LongMemEval", "Mem0", "nox-mem")],
        "related_identifiers": related}
if IDF.exists():
    rid = IDF.read_text().strip()
    print("resuming draft", rid)
else:
    rid = call("POST", "/records", {"access": access, "files": {"enabled": True}, "metadata": meta})["id"]
    IDF.write_text(rid)
    print("new draft", rid)
call("PUT", f"/records/{rid}/draft", {"access": access, "files": {"enabled": True}, "metadata": meta})
d = call("GET", f"/records/{rid}/draft")
doi = (d.get("pids") or {}).get("doi", {}).get("identifier") or call("POST", f"/records/{rid}/draft/pids/doi")["pids"]["doi"]["identifier"]
print("DOI reserved:", doi)
have = {e["key"]: e for e in call("GET", f"/records/{rid}/draft/files").get("entries", [])}
for f in files:
    f = pathlib.Path(f)
    want = "md5:" + md5(f)
    if f.name in have and have[f.name].get("checksum") == want and have[f.name].get("status") == "completed":
        print("  already there:", f.name)
        continue
    if f.name in have:
        call("DELETE", f"/records/{rid}/draft/files/{f.name}")
    call("POST", f"/records/{rid}/draft/files", [{"key": f.name}])
    with open(f, "rb") as fh:
        call("PUT", f"/records/{rid}/draft/files/{f.name}/content", ctype="application/octet-stream", raw=fh, size=f.stat().st_size)
    call("POST", f"/records/{rid}/draft/files/{f.name}/commit")
    print("  uploaded:", f.name, f.stat().st_size)
ents = {e["key"]: e for e in call("GET", f"/records/{rid}/draft/files").get("entries", [])}
probs = []
for f in files:
    f = pathlib.Path(f)
    e = ents.get(f.name, {})
    if e.get("checksum") != "md5:" + md5(f) or e.get("status") != "completed":
        probs.append(f"{f.name}: {e.get('checksum')} {e.get('status')}")
rb = call("GET", f"/records/{rid}/draft")
print("published:", rb.get("is_published"), "| files access:", rb.get("access", {}).get("files"))
print("PROBLEMS:" if probs else "readback OK, nothing differs", *probs, sep="\n  ")
print("draft to review and publish: https://zenodo.org/uploads/" + rid)
