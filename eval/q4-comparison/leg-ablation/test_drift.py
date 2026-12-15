import base64
import sqlite3

import numpy as np

import drift


def make_store(root, key, n):
    d = root / key
    d.mkdir(parents=True)
    con = sqlite3.connect(d / "snapshot.db")
    con.execute("CREATE TABLE chunks(id INTEGER PRIMARY KEY, chunk_text TEXT)")
    con.executemany("INSERT INTO chunks VALUES(?,?)", [(i, f"t{i}") for i in range(1, n + 1)])
    con.commit()
    con.close()


def test_pool_order_and_draw(tmp_path):
    for k, n in (("b", 150), ("a", 100)):
        make_store(tmp_path, k, n)
    pool = drift.build_pool(drift.store_dbs(tmp_path))
    assert pool[0] == ("a", 1) and pool[100] == ("b", 1) and len(pool) == 250
    idx = drift.draw(len(pool))
    assert idx == sorted(idx) and len(set(idx)) == 200
    assert idx == drift.draw(len(pool))
    assert idx == sorted(int(i) for i in np.random.default_rng(42).choice(250, 200, replace=False))


def enc(v):
    return base64.b64encode(v.astype(np.float32).tobytes()).decode()


def test_cosine_and_summary():
    rng = np.random.default_rng(0)
    base = {i: rng.standard_normal(drift.DIM).astype(np.float32) for i in range(4)}
    items = [{"i": i, "store_key": "s", "chunk_id": i} for i in range(6)]
    new = [
        {"i": 0, "dim": drift.DIM, "b64": enc(base[0])},                 # identical -> 1
        {"i": 1, "dim": drift.DIM, "b64": enc(-base[1])},                # opposite -> -1
        {"i": 2, "dim": drift.DIM, "b64": enc(base[2] * 3)},             # scaled -> 1
        {"i": 3, "dim": 5, "b64": enc(np.zeros(5))},                     # wrong dim
        {"i": 4, "error": "boom"},                                       # error
    ]                                                                    # i=5 missing
    r = drift.compare(items, base, new)
    assert r["valid"] == 3 and r["requested"] == 6
    assert r["failure_states"] == {"wrong_dim": 1, "embed_error": 1, "no_result": 1}
    c = r["cosine"]
    assert abs(c["max"] - 1) < 1e-9 and abs(c["min"] + 1) < 1e-9
    assert c["below_0.999"] == 1 and c["below_0.99"] == 1
    assert abs(c["median"] - 1) < 1e-9


def test_empty_summary():
    assert drift.summarize([]) == {"n": 0}
