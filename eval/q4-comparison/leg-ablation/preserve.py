#!/usr/bin/env python3
"""leg-ablation §8 preservation (adapted from the LME_S one): per-file sha256 of the source tree, one tar.zst per piece, archive sha256, zstd -t."""
import hashlib, json, os, shutil, subprocess, sys, datetime
from concurrent.futures import ThreadPoolExecutor
ROOT = "/root/leg-ablation"
DEST = "/var/backups/nox-mem/leg-ablation-2026-12-09"
PIECES = {  # archive name -> paths relative to ROOT (restore/ is an extraction of the LME_S preservation, not preserved again)
  "stageD-u1-full": ["stageD/u1-full"],
  "stageD-rest": sorted("stageD/" + e for e in os.listdir(f"{ROOT}/stageD") if e != "u1-full"),
  "stage0-and-logs": ["stage0", "stage0.log", "restore.sh", "restore.log", "report-committed-801.json", "drift-run"],
}
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def sha(p, bs=1<<22):
    h = hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda: f.read(bs), b""): h.update(b)
    return h.hexdigest()
def free_gb(): return shutil.disk_usage(DEST).free/1e9
os.makedirs(DEST, exist_ok=True); os.chmod(DEST, 0o700)
files = {}
manifest = {"created": now(), "source_root": ROOT, "lme_s_preservation": "/var/backups/nox-mem/lme-s-full-2026-12-08",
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
