# F4-v3, frozen

Byte-for-byte copies of the three files registered at the package path in PROTOCOL v2.2 §9.2 (the F4-v3 table).
F4-v3 never wrote a record: its classifier ran only in memory, in the stage-0 viewer, until the item-6 re-check
(round 1) failed on 2026-12-14 (2 of 20). Amendment 2 (PROTOCOL §4, §12) then made the owner's narrower criterion
the primary index decision; F4-v4, at the package path, emits it as `index_kind` and keeps this version's predicate,
unchanged, as the secondary broad index decision (`index_kind_broad`). These files are never edited and never run on
real data; the tests run them on synthetic fixtures only, beside F4-v2 and F4-v4, and `tests/test_f0_extract.py`
pins these hashes.
