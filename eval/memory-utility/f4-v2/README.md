# F4-v2, frozen

Byte-for-byte copies of the three files registered at the package path in PROTOCOL v2.2 §9.2 (the F4-v2 table).
F4-v2 never wrote a record: its classifier ran only in memory, in the stage-0 viewer, until stage 0 item 6 failed
on 2026-12-14 (1 of 20). F4-v3, at the package path, corrects the index-decision predicate (PROTOCOL §4, §9.2,
§12). These files are never edited and never run on real data; the tests run them on synthetic fixtures only, beside
F4-v1 and F4-v3, and `tests/test_f0_extract.py` pins these hashes.
