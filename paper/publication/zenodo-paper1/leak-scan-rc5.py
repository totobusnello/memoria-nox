#!/usr/bin/env python3
"""Pattern scan of the public RC5 upload folder, with an inventory.

Scans every file in <folder> except the files it writes about (listed in EXCLUDED), descends into tar/tgz/zip
members (names, owner fields and content), and reports: files scanned with sha256, files skipped and why,
rule set (host-rule patterns are named, not printed), every hit with its location and a masked excerpt.
Usage: leak-scan-rc5.py <folder> <out.txt>
"""
import hashlib, io, re, sys, tarfile, zipfile
from pathlib import Path

EXCLUDED = {"leak-scan-2026-12-27.txt", "PUBLIC-SHA256SUMS.txt", "corpus-overlap-2026-12-27.txt"}  # written after / from this scan
RULES = [  # (id, regex, flags, printable description or None to print the regex)
    ("provider_key", r"(sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|ghp_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16})", 0, None),
    ("private_key_block", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", 0, None),
    ("jwt_like", r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", 0, None),
    ("bearer_token", r"Bearer\s+[A-Za-z0-9._-]{20,}", 0, None),
    ("secret_assignment", r"(api[_-]?key|secret|token|passw(or)?d)\s*[:=]\s*['\"]?[A-Za-z0-9/+_-]{16,}", re.I, None),
    ("email_address", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}", 0, None),
    ("ipv4_address", r"\b(?!127\.0\.0\.1\b)(?!0\.0\.0\.0\b)\d{1,3}(\.\d{1,3}){3}\b", 0, None),
    ("host_alias", r"\b(kvm\d+|srv\d{5,})\b|\.(hostinger|ts\.net)\b", re.I, "provider host aliases and tailnet or hosting domains used by the author's infrastructure (pattern not printed)"),
    ("user_home_path", r"/(Users|home)/[^/\s\"']+", 0, None),
    ("root_path", r"/root/\S*", 0, None),
]
COMPILED = [(i, re.compile(p, f), d) for i, p, f, d in RULES]
hits, files, skipped = [], [], []


def mask(s):
    s = s.strip()
    return s[:6] + "…" + s[-3:] if len(s) > 14 else s[:4] + "…"


def scan_text(loc, text):
    for rid, rx, _ in COMPILED:
        for m in rx.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            hits.append((rid, loc, line, mask(m.group(0))))


def scan_bytes(loc, data, depth=0):
    files.append((loc, len(data), hashlib.sha256(data).hexdigest()))
    low = loc.lower()
    try:
        if low.endswith((".tar.gz", ".tgz", ".tar")) and depth < 3:
            with tarfile.open(fileobj=io.BytesIO(data)) as t:
                for m in t.getmembers():
                    scan_text(f"{loc}::{m.name} [member name]", m.name)
                    scan_text(f"{loc}::{m.name} [owner fields]", f"{m.uname} {m.gname}")
                    if m.isfile():
                        scan_bytes(f"{loc}::{m.name}", t.extractfile(m).read(), depth + 1)
                    elif m.issym() or m.islnk():
                        scan_text(f"{loc}::{m.name} [link target]", m.linkname)
            return
        if low.endswith(".zip") and depth < 3:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for n in z.namelist():
                    scan_text(f"{loc}::{n} [member name]", n)
                    scan_bytes(f"{loc}::{n}", z.read(n), depth + 1)
            return
    except Exception as e:  # noqa: BLE001
        skipped.append((loc, f"archive not opened: {type(e).__name__}"))
        return
    try:
        scan_text(loc, data.decode("utf-8"))
    except UnicodeDecodeError:
        skipped.append((loc, "not valid UTF-8, content not scanned"))


def main():
    folder, out = Path(sys.argv[1]), Path(sys.argv[2])
    for p in sorted(folder.iterdir()):
        if p.name in EXCLUDED:
            skipped.append((p.name, "excluded: written from or after this scan"))
            continue
        if p.is_file():
            scan_bytes(p.name, p.read_bytes())
    lines = ["Pattern scan of the public record, run 2026-12-27 by the author's assistant with leak-scan-rc5.py (regex only; not independent).",
             f"Files and archive members scanned: {len(files)}. Skipped: {len(skipped)}. Hits: {len(hits)}.",
             "Scope: file contents, archive member names, archive owner fields and link targets, to a nesting depth of 3.",
             "Not covered: comparison of text against the source corpora or the question files; names of people; free-text judgement; binary content.",
             "A clean result here is the absence of these patterns, not a clearance.", "", "Rules:"]
    for rid, p, f, d in RULES:
        lines.append(f"  {rid}: {d or p}")
    lines += ["", "Skipped:"] + [f"  {n}: {why}" for n, why in skipped] if skipped else ["", "Skipped: none"]
    lines += ["", "Hits (rule, location, line, masked excerpt):"]
    lines += [f"  {r}\t{l}\t{n}\t{m}" for r, l, n, m in hits] or ["  none"]
    lines += ["", "Inventory (sha256, bytes, location):"] + [f"  {h}  {s}  {l}" for l, s, h in files]
    out.write_text("\n".join(lines) + "\n")
    print(f"scanned {len(files)} | skipped {len(skipped)} | hits {len(hits)}")


main()
