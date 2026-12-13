"""Directory vocabulary of the snapshot, to define kinds. Prints directory prefixes only (never a file name).
Usage: python3 -I vocab.py <db>"""
import collections, os, sqlite3, sys

db = sys.argv[1]
if not os.path.isfile(db):
    sys.exit(f"no such file: {db}")  # sqlite3 on a missing path would create an empty DB
con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
cols = [r[1] for r in con.execute("PRAGMA table_info(chunks)")]
print("chunks columns:", cols)
print("user_version:", con.execute("PRAGMA user_version").fetchone()[0])
print("chunks:", con.execute("SELECT COUNT(*) FROM chunks").fetchone()[0])
print("section:", con.execute("SELECT section, COUNT(*) FROM chunks GROUP BY 1 ORDER BY 2 DESC").fetchall())
if "chunk_type" in cols:
    print("chunk_type:", con.execute("SELECT chunk_type, COUNT(*) FROM chunks GROUP BY 1 ORDER BY 2 DESC").fetchall())
if "source_type" in cols:
    print("source_type:", con.execute("SELECT source_type, COUNT(*) FROM chunks GROUP BY 1 ORDER BY 2 DESC").fetchall()[:30])
d1 = collections.Counter(); d2 = collections.Counter(); d3 = collections.Counter()
for (sf,) in con.execute("SELECT source_file FROM chunks"):
    parts = (sf or "").split("/")
    dirs = parts[:-1]  # drop the file name
    d1["/".join(dirs[:1]) or "<root>"] += 1
    d2["/".join(dirs[:2]) or "<root>"] += 1
    d3["/".join(dirs[:3]) or "<root>"] += 1
for name, c in (("depth1", d1), ("depth2", d2), ("depth3", d3)):
    print(f"--- {name} ({len(c)} dirs)")
    for k, v in c.most_common(60):
        print(f"{v:7d}  {k}")
