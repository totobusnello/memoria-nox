#!/usr/bin/env python3
"""New VERSION (v1.0.7) of the nox-mem report record on Zenodo, from the published v1.0.6.

v1.0.7 is an erratum version: the report PDF is the v1.0.6 file, imported unchanged; the erratum
notice goes at the top of the description; the itemized erratum is attached (PDF + markdown).
Creates the version draft, reserves the DOI, imports and uploads files, reads back.
NEVER publishes: any URL with /actions/publish is refused. The Publish button is the owner's.
Token: ZENODO_TOKEN in the environment (never printed); ERRATA_DIR = folder with the two erratum files. .draft-id-v107 resumes the same draft.
"""
import hashlib, html, json, os, pathlib, re, sys, urllib.request, urllib.error

HERE = pathlib.Path(__file__).resolve().parent
# the erratum files live outside the repository (they are public on Zenodo, record 24753587)
ERR = pathlib.Path(os.environ["ERRATA_DIR"])
FILES = [ERR / "erratum-v1.0.7.pdf", ERR / "erratum-v1.0.7.md"]
PREV = "23147633"  # v1.0.6 published
PREV_PDF = ("paper-tecnico-nox-mem.pdf", "md5:6bf378c01d8e35b672f5b66e899c6f86")
API = "https://zenodo.org/api"
TOK = os.environ["ZENODO_TOKEN"]
RDM = "application/vnd.inveniordm.v1+json"
VERSION, DATE = "1.0.7", "2026-12-02"
IDF = HERE / ".draft-id-v107"


def call(method, path, body=None, ctype="application/json", raw=None):
    if "/actions/publish" in path:
        sys.exit("refusing to publish: the Publish button is the owner's")
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + TOK)
    req.add_header("Accept", RDM)
    if data is not None:
        req.add_header("Content-Type", ctype)
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} on {method} {path}: {e.read()[:800]!r}")


def ids(x):
    return {"id": x["id"]} if isinstance(x, dict) and "id" in x else x


# notice: verbatim from the vetted draft, markdown bold -> <strong>, one <p> per paragraph
_pub = FILES[1].read_text()
notice_md = _pub[_pub.index("## 1. Summary") + len("## 1. Summary"):_pub.index("## 2. Itemized erratum")].strip()
N_ITEMS = len(re.findall(r"(?m)^### E\d+ ", _pub))
words = len(notice_md.replace("*", "").split())
paras = []
for p in notice_md.split("\n\n"):
    p = html.escape(p.strip(), quote=False)
    p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
    paras.append(f"<p>{p}</p>")
BLOCK = ("<h3>Erratum (v1.0.7, 2026-12-02)</h3>\n" + "\n".join(paras) +
         f"\n<p>Version 1.0.7 adds the itemized erratum, {N_ITEMS} items, as <code>erratum-v1.0.7.pdf</code> "
         "(the same text as <code>erratum-v1.0.7.md</code>). The report PDF is the v1.0.6 file, "
         "unchanged.</p>\n\n")

ref = call("GET", f"/records/{PREV}")
if ref["metadata"].get("version") != "1.0.6" or not ref.get("is_published"):
    sys.exit("base is not the published v1.0.6")
m0 = ref["metadata"]
meta = {
    "resource_type": ids(m0["resource_type"]),
    "title": m0["title"],
    "publication_date": DATE,
    "version": VERSION,
    "creators": m0["creators"],
    "rights": [ids(r) for r in m0["rights"]],
    "subjects": m0["subjects"],
    "languages": [ids(l) for l in m0.get("languages", [])],
    "related_identifiers": [
        {**{k: v for k, v in r.items() if k not in ("relation_type", "resource_type")},
         "relation_type": ids(r["relation_type"]),
         **({"resource_type": ids(r["resource_type"])} if "resource_type" in r else {})}
        for r in m0.get("related_identifiers", [])],
    "description": BLOCK + m0["description"],
    "publisher": m0.get("publisher", "Zenodo"),
}
for c in meta["creators"]:
    for a in c.get("affiliations", []):
        if not a.get("id"):
            a.pop("id", None)

# 1. version draft
if IDF.exists():
    rid = IDF.read_text().strip()
    print("resuming draft", rid)
else:
    rid = call("POST", f"/records/{PREV}/versions")["id"]
    IDF.write_text(rid)
    print("new version draft created", rid)
call("PUT", f"/records/{rid}/draft", {"access": ref["access"], "files": {"enabled": True}, "metadata": meta})

# 2. DOI
d = call("GET", f"/records/{rid}/draft")
doi = (d.get("pids") or {}).get("doi", {}).get("identifier")
if not doi:
    doi = call("POST", f"/records/{rid}/draft/pids/doi")["pids"]["doi"]["identifier"]
print("DOI reserved:", doi)

# 3. files: v1.0.6 PDF imported unchanged, erratum files uploaded
have = {e["key"] for e in call("GET", f"/records/{rid}/draft/files").get("entries", [])}
if PREV_PDF[0] not in have:
    call("POST", f"/records/{rid}/draft/actions/files-import")
    have = {e["key"] for e in call("GET", f"/records/{rid}/draft/files").get("entries", [])}
for f in FILES:
    if f.name in have:
        call("DELETE", f"/records/{rid}/draft/files/{f.name}")
    call("POST", f"/records/{rid}/draft/files", [{"key": f.name}])
    ctype = "application/octet-stream"
    call("PUT", f"/records/{rid}/draft/files/{f.name}/content", ctype=ctype, raw=f.read_bytes())
    call("POST", f"/records/{rid}/draft/files/{f.name}/commit")

# 4. readback
rb = call("GET", f"/records/{rid}/draft")
m = rb["metadata"]
probs = []
for k in ("title", "version", "publication_date", "description", "publisher"):
    if m.get(k) != meta[k]:
        probs.append(f"{k} differs")
for k in ("creators", "rights", "subjects", "languages", "related_identifiers"):
    if len(m.get(k, [])) != len(m0.get(k, [])):
        probs.append(f"{k}: {len(m.get(k, []))} vs {len(m0.get(k, []))} in v1.0.6")
if (m.get("resource_type") or {}).get("id") != m0["resource_type"]["id"]:
    probs.append("resource_type differs")
want = {PREV_PDF[0]: PREV_PDF[1]}
want.update({f.name: "md5:" + hashlib.md5(f.read_bytes()).hexdigest() for f in FILES})
ents = {e["key"]: e for e in call("GET", f"/records/{rid}/draft/files").get("entries", [])}
if set(ents) != set(want):
    probs.append(f"file keys {sorted(ents)} vs {sorted(want)}")
for k, md5 in want.items():
    e = ents.get(k, {})
    print(f"  {k}: {e.get('checksum')} {e.get('status')} {e.get('size')}")
    if e.get("checksum") != md5 or e.get("status") != "completed":
        probs.append(f"{k}: {e.get('checksum')} {e.get('status')} (want {md5})")
print("notice words:", words, "| description chars:", len(meta["description"]))
print("published:", rb.get("is_published"), "| status:", rb.get("status"))
print("PROBLEMS:" if probs else "readback OK, nothing differs", *probs, sep="\n  ")
print("draft to review and publish: https://zenodo.org/uploads/" + rid)
