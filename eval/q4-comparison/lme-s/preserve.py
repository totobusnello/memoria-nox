#!/usr/bin/env python3
"""LME_S §6 preservation: per-file sha256 of the source tree, one tar.zst per piece, archive sha256, zstd -t."""
import hashlib, json, os, shutil, subprocess, sys, datetime
from concurrent.futures import ThreadPoolExecutor
ROOT = "/root/lme-s"
DEST = "/var/backups/nox-mem/lme-s-full-2026-12-08"
PIECES = {  # archive name -> paths relative to ROOT
  "w-full-stores": ["w-full/stores"],
  "w-full-attempts": ["w-full/attempts"],
  "w-full-rest": ["w-full/arms","w-full/gates","w-full/input","w-full/invocations.jsonl","w-full/logs",
                  "w-full/report.json","w-full/run-meta.json","w-full/smoke-gates.json","w-full/state"],
  "w-smoke": ["w-smoke"],
  "inputs-and-scripts": ["longmemeval_s_cleaned.json","npm-3.11.2","npm-3.11.3","pkg-3.11.2","pkg-3.11.3",
                         "full.log","smoke.log","full.sh","full-loop.sh","smoke.sh","smoke-gates.sh","env-freeze"],
}
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def sha(p, bs=1<<22):
    h = hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda: f.read(bs), b""): h.update(b)
    return h.hexdigest()
def free_gb(): return shutil.disk_usage(DEST).free/1e9
os.makedirs(DEST, exist_ok=True); os.chmod(DEST, 0o700)
# environment freeze instead of the venvs
os.makedirs(f"{ROOT}/env-freeze", exist_ok=True)
for v in ["venv-m0","venv-ncore","venv-run"]:
    out = subprocess.run([f"{ROOT}/{v}/bin/python","-m","pip","freeze"],capture_output=True,text=True).stdout
    open(f"{ROOT}/env-freeze/{v}.txt","w").write(out)
out = subprocess.run([f"{ROOT}/{v}/bin/python","--version"],capture_output=True,text=True)
open(f"{ROOT}/env-freeze/python-version.txt","w").write(out.stdout+out.stderr)
files = {}
manifest = {"created": now(), "source_root": ROOT, "repo_commit": json.load(open(f"{ROOT}/w-full/run-meta.json"))["repo_commit"],
            "pieces": {}, "files_manifest": "FILES-SHA256.tsv"}
print(now(), "hashing source files", flush=True)
for name, paths in PIECES.items():
    lst = []
    for p in paths:
        ap = f"{ROOT}/{p}"
        if os.path.isfile(ap): lst.append(p)
        else:
            for dp, _, fs in os.walk(ap):
                for f in fs: lst.append(os.path.relpath(os.path.join(dp,f), ROOT))
    with ThreadPoolExecutor(6) as ex:
        hs = list(ex.map(lambda r: (r, os.path.getsize(f"{ROOT}/{r}"), sha(f"{ROOT}/{r}")), sorted(lst)))
    for r, s, h in hs: files[r] = (s, h)
    manifest["pieces"][name] = {"paths": paths, "n_files": len(hs), "bytes": sum(s for _, s, _ in hs)}
    print(now(), name, len(hs), "files", flush=True)
with open(f"{DEST}/FILES-SHA256.tsv","w") as f:
    for r in sorted(files): f.write(f"{files[r][1]}\t{files[r][0]}\t{r}\n")
manifest["files_manifest_sha256"] = sha(f"{DEST}/FILES-SHA256.tsv")
for name, paths in PIECES.items():
    need = manifest["pieces"][name]["bytes"]/1e9
    if free_gb() < need + 8:
        print(now(), f"ABORT: {free_gb():.1f} GB free, piece {name} is {need:.1f} GB raw", flush=True); sys.exit(3)
    arc = f"{DEST}/{name}.tar.zst"
    print(now(), "archiving", name, flush=True)
    subprocess.run(f"tar -C {ROOT} -cf - {' '.join(paths)} | zstd -T6 -9 -q -o {arc}", shell=True, check=True, executable="/bin/bash")
    subprocess.run(["zstd","-t","-q",arc], check=True)
    manifest["pieces"][name].update({"archive": os.path.basename(arc), "archive_bytes": os.path.getsize(arc), "archive_sha256": sha(arc)})
    json.dump(manifest, open(f"{DEST}/MANIFESTO-LASTRO.json","w"), indent=1)
    print(now(), name, "ok", manifest["pieces"][name]["archive_bytes"]/1e9, "GB", flush=True)
manifest["finished"] = now()
json.dump(manifest, open(f"{DEST}/MANIFESTO-LASTRO.json","w"), indent=1)
print(now(), "PRESERVE DONE", flush=True)
