#!/usr/bin/env python3
"""BEAM confirmation §8 preservation: per-file sha256 of the source tree, one tar.zst per piece,
archive sha256, zstd -t. Runs on the research host. Paths come from the environment (never written here):
  BEAM_PRESERVE_ROOT  (default /root/confirm-beam)   BEAM_PRESERVE_DEST (default /var/backups/nox-mem/confirm-beam-full-2026-12-11)
"""
import datetime, hashlib, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = os.environ.get("BEAM_PRESERVE_ROOT", "/root/confirm-beam")
DEST = os.environ.get("BEAM_PRESERVE_DEST", "/var/backups/nox-mem/confirm-beam-full-2026-12-11")
F = "full-0fe5ac4e"
PIECES = {  # archive name -> paths relative to ROOT
  "out-attempts": [f"{F}/out/attempts"],
  "out-rest": [f"{F}/out/{x}" for x in ["embed.jsonl","full-report.json","ingest.jsonl","maps","progress.json","queries","search-states.jsonl","vectors"]],
  "root-stores": [f"{F}/root/stores"],
  "root-rest": [f"{F}/root/{x}" for x in ["index.json","queries","redaction-gate.json","scorer"]],
  "ledger": [f"{F}/ledger", "ledger"],
  "scored-logs-inputs": [f"{F}/scored", f"{F}/full.log", f"{F}/launch.sh", f"{F}/parse.json", f"{F}/pack-integrity.txt",
                         f"{F}/repo", "pkg/nox-mem-3.11.6.tgz", "raw"],
}
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def sha(p, bs=1 << 22):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(bs), b""): h.update(b)
    return h.hexdigest()
os.makedirs(DEST, exist_ok=True); os.chmod(DEST, 0o700)
manifest = {"created": now(), "source_root": ROOT, "repo_commit": "0fe5ac4e", "pieces": {}, "files_manifest": "FILES-SHA256.tsv"}
files = {}
print(now(), "hashing source files", flush=True)
for name, paths in PIECES.items():
    lst = []
    for p in paths:
        ap = f"{ROOT}/{p}"
        if os.path.isfile(ap): lst.append(p)
        else:
            for dp, _, fs in os.walk(ap):
                for f in fs: lst.append(os.path.relpath(os.path.join(dp, f), ROOT))
    with ThreadPoolExecutor(6) as ex:
        hs = list(ex.map(lambda r: (r, os.path.getsize(f"{ROOT}/{r}"), sha(f"{ROOT}/{r}")), sorted(lst)))
    for r, s, h in hs: files[r] = (s, h)
    manifest["pieces"][name] = {"paths": paths, "n_files": len(hs), "bytes": sum(s for _, s, _ in hs)}
    print(now(), name, len(hs), "files", flush=True)
with open(f"{DEST}/FILES-SHA256.tsv", "w") as f:
    for r in sorted(files): f.write(f"{files[r][1]}\t{files[r][0]}\t{r}\n")
manifest["files_manifest_sha256"] = sha(f"{DEST}/FILES-SHA256.tsv")
for name, paths in PIECES.items():
    need = manifest["pieces"][name]["bytes"] / 1e9
    free = shutil.disk_usage(DEST).free / 1e9
    if free < need + 8:
        print(now(), f"ABORT: {free:.1f} GB free, piece {name} is {need:.1f} GB raw", flush=True); sys.exit(3)
    arc = f"{DEST}/{name}.tar.zst"
    print(now(), "archiving", name, flush=True)
    subprocess.run(f"tar -C {ROOT} -cf - {' '.join(paths)} | zstd -T6 -9 -q -f -o {arc}", shell=True, check=True, executable="/bin/bash")
    subprocess.run(["zstd", "-t", "-q", arc], check=True)
    manifest["pieces"][name].update({"archive": os.path.basename(arc), "archive_bytes": os.path.getsize(arc), "archive_sha256": sha(arc)})
    json.dump(manifest, open(f"{DEST}/MANIFESTO-LASTRO.json", "w"), indent=1)
    print(now(), name, "ok", manifest["pieces"][name]["archive_bytes"] / 1e9, "GB", flush=True)
manifest["finished"] = now()
json.dump(manifest, open(f"{DEST}/MANIFESTO-LASTRO.json", "w"), indent=1)
print(now(), "PRESERVE DONE", flush=True)
