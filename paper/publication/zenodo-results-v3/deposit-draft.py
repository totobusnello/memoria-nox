#!/usr/bin/env python3
"""Creates the Zenodo DRAFT of the protocol v3 outputs (PROTOCOL.md §9). NEVER publishes: any /actions/publish URL is
refused; Publish is the owner's. The outputs are not versioned: they are read from V3_RESULTS_DIR (default
~/memory-compare-v3-evidence/deposit, holding full-deposit/ and full-analysis/) and must equal FILES.md byte for byte.
Token: ZENODO_TOKEN, or ~/.config/secrets/ZENODO_TOKEN (never printed). Usage: deposit-draft.py [--check]
(--check: local gates only, no network). Resumes the same draft through .draft-id."""
import hashlib, json, os, pathlib, re, subprocess, sys, urllib.error, urllib.parse, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
DATA = pathlib.Path(os.environ.get("V3_RESULTS_DIR") or pathlib.Path.home() / "memory-compare-v3-evidence/deposit")
LICENSE = REPO / "eval/memory-compare-v3/LICENSE"
TREES = ("full-deposit", "full-analysis")

API = "https://zenodo.org/api"
RDM = "application/vnd.inveniordm.v1+json"
IDF = HERE / ".draft-id"
TOK = ""


def same_host(url):
    u = urllib.parse.urlsplit(url)
    return u.scheme == "https" and u.netloc == urllib.parse.urlsplit(API).netloc


class SameHost(urllib.request.HTTPRedirectHandler):
    """urllib repeats the Authorization header on a redirect: never follow one that leaves the API host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not same_host(newurl):
            sys.exit(f"refusing a redirect ({code}) that leaves the API host")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(SameHost)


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
        with OPENER.open(req, timeout=600) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        try:  # the message field only: the raw body is not printed
            why = str(json.loads(e.read()).get("message", ""))[:200]
        except (ValueError, AttributeError):
            why = ""
        sys.exit(f"HTTP {e.code} on {method} {path} {why}".rstrip())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gates():
    """The outputs are exactly the files of FILES.md, byte for byte; the committed documents equal origin/main."""
    rows = re.findall(r"^\| `([^`]+)` \| `([^`]+)` \| `([0-9a-f]{64})` \|", (HERE / "FILES.md").read_text(), re.M)
    listed = {path: digest for path, _, digest in rows}
    names = [name for _, name, _ in rows]
    if not rows or len(set(names)) != len(names) or any(pathlib.PurePath(p).name != n for p, n, _ in rows):
        sys.exit("FILES.md: empty, or upload names repeated or different from the base names")
    local = {p: (LICENSE if p == "LICENSE" else DATA / p) for p in listed}
    found = {p.relative_to(DATA).as_posix() for t in TREES for p in (DATA / t).rglob("*") if p.is_file()}
    if found != set(listed) - {"LICENSE"}:
        sys.exit(f"FILES.md and {DATA} differ: {sorted(found ^ (set(listed) - {'LICENSE'}))}")
    bad = [p for p in listed if sha(local[p]) != listed[p]]
    if bad:
        sys.exit(f"sha256 differs from FILES.md: {bad}")
    if LICENSE.read_bytes() != (REPO / "LICENSE").read_bytes():
        sys.exit("eval/memory-compare-v3/LICENSE differs from the repository LICENSE")
    checked = [HERE / p for p in ("FILES.md", "description.html", "zenodo-metadata.json", "deposit-draft.py")] + [LICENSE]

    def merged(path):  # also catches a file that origin/main does not have, which `git diff` would not
        r = subprocess.run(["git", "-C", str(REPO), "show", f"origin/main:{path.relative_to(REPO)}"],
                           capture_output=True)
        return r.returncode == 0 and r.stdout == path.read_bytes()

    differ = [str(p.relative_to(REPO)) for p in checked if not merged(p)]
    if differ:
        sys.exit("files differ from origin/main: merge first (git fetch, then run from an updated main): "
                 + ", ".join(differ))
    return [local[p] for p in listed] + [HERE / "FILES.md"]


def identity(d, rid, meta):
    """The record about to be overwritten is this draft and no other."""
    m = d.get("metadata") or {}
    if d.get("is_published"):
        sys.exit("this record is already published: a change is a new version")
    if d.get("id") != rid or d.get("is_draft") is not True or (m.get("title"), m.get("version")) != (
            meta["title"], meta["version"]) or ((d.get("versions") or {}).get("index", 1)) != 1:
        sys.exit(f"record {rid} is not the draft of these outputs: nothing changed or deleted (check {IDF.name})")


def values(m):
    """The metadata fields compared on readback, reduced to the values sent."""
    person = lambda c: (c["person_or_org"].get("family_name"), c["person_or_org"].get("given_name"),
                        sorted((i["scheme"], i["identifier"]) for i in c["person_or_org"].get("identifiers", [])),
                        sorted(a.get("name", "") for a in c.get("affiliations", [])))
    return {"title": m.get("title"), "version": m.get("version"), "publication_date": m.get("publication_date"),
            "description": m.get("description"), "resource_type": (m.get("resource_type") or {}).get("id"),
            "creators": [person(c) for c in m.get("creators", [])],
            "rights": sorted(r.get("id", "") for r in m.get("rights", [])),
            "languages": sorted(x.get("id", "") for x in m.get("languages", [])),
            "subjects": sorted(s.get("subject", "") for s in m.get("subjects", [])),
            "related_identifiers": sorted((r.get("identifier"), r.get("scheme"), (r.get("relation_type") or {}).get("id"))
                                          for r in m.get("related_identifiers", []))}


def main():
    global TOK
    files = gates()
    if "--check" in sys.argv[1:]:
        print(f"local gates OK: {len(files)} files")
        return
    secret = pathlib.Path.home() / ".config/secrets/ZENODO_TOKEN"
    TOK = os.environ.get("ZENODO_TOKEN") or (secret.read_text().strip() if secret.is_file() else "")
    if not TOK:
        sys.exit("no token: ZENODO_TOKEN or ~/.config/secrets/ZENODO_TOKEN")

    meta = json.loads((HERE / "zenodo-metadata.json").read_text())["metadata"]
    meta["description"] = (HERE / "description.html").read_text().strip()
    body = {"access": {"record": "public", "files": "public"}, "files": {"enabled": True}, "metadata": meta}
    if IDF.exists():
        rid = IDF.read_text().strip()
        print("resuming draft", rid)
    else:
        rid = call("POST", "/records", body)["id"]
        IDF.write_text(rid)
        print("new draft", rid)
    identity(call("GET", f"/records/{rid}/draft"), rid, meta)
    call("PUT", f"/records/{rid}/draft", body)
    d = call("GET", f"/records/{rid}/draft")
    doi = ((d.get("pids") or {}).get("doi", {}).get("identifier")
           or call("POST", f"/records/{rid}/draft/pids/doi")["pids"]["doi"]["identifier"])
    print("DOI reserved:", doi)

    have = {e["key"] for e in call("GET", f"/records/{rid}/draft/files").get("entries", [])}
    for k in have:
        call("DELETE", f"/records/{rid}/draft/files/{k}")
    for f in files:  # Zenodo keys have no directories: base names, as listed in FILES.md
        call("POST", f"/records/{rid}/draft/files", [{"key": f.name}])
        call("PUT", f"/records/{rid}/draft/files/{f.name}/content", ctype="application/octet-stream", raw=f.read_bytes())
        call("POST", f"/records/{rid}/draft/files/{f.name}/commit")
        print("  uploaded:", f.name)

    rb = call("GET", f"/records/{rid}/draft")
    sent, got = values(meta), values(rb.get("metadata") or {})
    probs = [f"{k} differs" for k in sent if sent[k] != got[k]]
    if ((rb.get("pids") or {}).get("doi") or {}).get("identifier") != doi:
        probs.append("DOI differs")
    if {k: (rb.get("access") or {}).get(k) for k in ("record", "files")} != body["access"]:
        probs.append("access differs")
    ents = {e["key"]: e for e in call("GET", f"/records/{rid}/draft/files").get("entries", [])}
    if set(ents) != {f.name for f in files}:
        probs.append(f"file keys {sorted(ents)}")
    for f in files:
        e = ents.get(f.name, {})
        if e.get("checksum") != "md5:" + hashlib.md5(f.read_bytes()).hexdigest() or e.get("status") != "completed":
            probs.append(f"{f.name}: {e.get('checksum')} {e.get('status')}")
    print("published:", rb.get("is_published"))
    print("PROBLEMS:" if probs else "readback OK, nothing differs", *probs, sep="\n  ")
    print("draft to review and publish: https://zenodo.org/uploads/" + rid)
    if probs:
        sys.exit(1)


if __name__ == "__main__":
    main()
