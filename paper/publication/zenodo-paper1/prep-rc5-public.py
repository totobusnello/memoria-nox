#!/usr/bin/env python3
"""Prepares the PUBLIC upload folder for the RC5 evidence record (deterministic, no network).
Writes ~/Backups/rc5-deposito-2026-12-27/upload-public/ with the bundle, the notes and the proof files.
Run again after any change: the bundle is byte-identical when the inputs are."""
import glob, gzip, hashlib, io, json, os, pathlib, shutil, subprocess, tarfile

HOME = pathlib.Path.home()
REPO = HOME / "Claude/Projetos/memoria-nox"
PUB = HOME / "Backups/rc5-deposito-2026-12-27/publico"
OUT = HOME / "Backups/rc5-deposito-2026-12-27/upload-public"
IPM = REPO / "paper/publication/ipm"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def git(*a):
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True).stdout.strip()


shutil.rmtree(OUT, ignore_errors=True)
OUT.mkdir(parents=True)
# keep the manifest inside the bundle in step with the repo copy
shutil.copy2(IPM / "data/rc5/LASTRO-MANIFEST-2026-12-27.json", PUB / "data/LASTRO-MANIFEST-2026-12-27.json")

# 1. arm start times (from each output's own meta) + analysis commit time
rows = []
for f in sorted(glob.glob(str(PUB / "per-query-outputs/*.json"))):
    m = json.load(open(f))["meta"]
    rows.append((m.get("started_at") or "", os.path.basename(f), m.get("arm") or "", m.get("system") or "", (m.get("commit") or "")[:8]))
rows.sort()
commit_utc = subprocess.run(["git", "-C", str(REPO), "log", "-1", "--format=%cd", "--date=format-local:%Y-%m-%dT%H:%M:%SZ", "242ee88"],
                            capture_output=True, text=True, env={**os.environ, "TZ": "UTC"}).stdout.strip()
blob_a, blob_b = git("rev-parse", "242ee88:eval/q4-comparison/rc5/analyze.py"), git("rev-parse", "4a3d2399:eval/q4-comparison/rc5/analyze.py")
with open(OUT / "arm-start-times.tsv", "w") as w:
    w.write("# Start time of the scored search of each arm, from the meta of its own output file (not an external timestamp).\n")
    w.write(f"# Analysis script commit 242ee88 committed at {commit_utc}. analyze.py blob at 242ee88 = {blob_a}; at 4a3d2399 = {blob_b}; identical: {blob_a == blob_b}.\n")
    w.write("# The arm column is the value each output file records in its own meta; Mdefault here is M-default in the manifest and TRANSFORMS.tsv.\n")
    w.write("# N-prod-s (Nprod-s-merged.json) has no started_at in its meta.\n")
    w.write("started_at_utc\tfile\tarm\tsystem\tcode_commit\n")
    for r in rows:
        w.write("\t".join(r) + "\n")

# 2. top-level notes and proof files
for src, name in ((IPM / "protocol-mem0-default-2026-11-29.md", "protocol-mem0-default-2026-11-29.md"),
                  (IPM / "rc5-results-2026-12-01.md", "rc5-results-2026-12-01.md"),
                  (IPM / "data/rc5/LASTRO-MANIFEST-2026-12-27.json", "LASTRO-MANIFEST-2026-12-27.json"),
                  (HOME / "Backups/rc5-deposito-2026-12-27/proof/reproduction-check.txt", "reproduction-check.txt"),
                  (HOME / "Backups/rc5-deposito-2026-12-27/proof/leak-scan-2026-12-27.txt", "leak-scan-2026-12-27.txt"),
                  (HOME / "Backups/rc5-deposito-2026-12-27/proof/reproduction-report.json", "reproduction-report.json"),
                  (HOME / "Backups/rc5-deposito-2026-12-27/proof/RIGHTS-INVENTORY.md", "RIGHTS-INVENTORY.md"),
                  (HOME / "Backups/rc5-deposito-2026-12-27/proof/NOTICES.md", "NOTICES.md"),
                  (HOME / "Claude/Projetos/memoria-nox/paper/publication/zenodo-paper1/rescore-from-public.py", "rescore-from-public.py"),
                  (HOME / "Backups/rc5-deposito-2026-12-27/proof/corpus-overlap-2026-12-27.txt", "corpus-overlap-2026-12-27.txt")):
    shutil.copy2(src, OUT / name)

# 3. deterministic bundle
bundle = OUT / "rc5-public-bundle.tar.gz"
members = []
for sub in ("per-query-outputs", "data", "docs"):
    for p in sorted((PUB / sub).rglob("*")):
        if p.is_file():
            members.append((p, f"{sub}/{p.relative_to(PUB / sub)}"))
members.append((PUB / "TRANSFORMS.tsv", "TRANSFORMS.tsv"))
code = next(PUB.glob("code-rc5-*.tar.gz"))
members.append((code, code.name))
buf = io.BytesIO()
with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as gz:
    with tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as t:
        for p, arc in members:
            ti = t.gettarinfo(str(p), arcname=arc)
            ti.mtime = 0; ti.uid = ti.gid = 0; ti.uname = ti.gname = ""; ti.mode = 0o644
            with open(p, "rb") as fh:
                t.addfile(ti, fh)
bundle.write_bytes(buf.getvalue())

# 4. checksums of everything else in this record, and of each bundle member
with open(OUT / "PUBLIC-SHA256SUMS.txt", "w") as w:
    w.write("# sha256 of every other file in this record, then of every member of rc5-public-bundle.tar.gz (as stored in it).\n")
    for p in sorted(OUT.iterdir()):
        if p.name != "PUBLIC-SHA256SUMS.txt":
            w.write(f"{sha(p)}  {p.name}\n")
    for p, arc in members:
        w.write(f"{sha(p)}  rc5-public-bundle.tar.gz::{arc}\n")
print("upload-public:", len(list(OUT.iterdir())), "files; bundle members:", len(members), "; sha bundle", sha(bundle)[:16])
