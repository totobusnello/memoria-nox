# Files of the protocol v3 deposit

Source directory: `eval/memory-compare-v3/` of github.com/totobusnello/memoria-nox. The record holds these files, this
list and `DEPOSIT.json`. `deposit-draft.py` checks the sha256 before uploading.

| File | sha256 | Licence | Role |
|---|---|---|---|
| `PROTOCOL.md` | `6346571db7932dbf9d1a14ca61266b44372e2bf2ea1d25b0a82a11d5a2b1990c` | CC BY 4.0 | the protocol |
| `common.py` | `aceac43aeeb210fede51e92688a2df9b1b56d3ca77714136220f6c26fae31184` | MIT | run: adapter |
| `journal.py` | `5b654477afc27341f36f8ff03c60c9622c9da458162280cae4979885052709ed` | MIT | run: adapter |
| `meter.py` | `bac7fdd425ea743609c27ce99bc0665f6be310fa93e30afc2ee402459bf26ef9` | MIT | run: adapter |
| `mem0_arm.py` | `676c91b9b92366ad3fe6acc3bd1514807796e0bf24c2a4ae5e212064cc46db62` | MIT | run: adapter |
| `nox_arm.mjs` | `809bf96f4b9f03670efe63b4dbd650f2a5af260f737c078c5f05b5ba7e9546b1` | MIT | run: adapter |
| `bm25_arm.py` | `c473186f65687fc68635ebd235cdd24aba5ecb647decc490aacd6cdc12b81625` | MIT | run: adapter |
| `run_full.py` | `12f06ca13f7676eeceafb91929b80bbaefc907b2dc446e309c8d3c1498eb67b9` | MIT | run: driver, gate, manifest builder, pilot |
| `gate_gold.py` | `9e0fa7aab715e724dde5aadbb0499b839a04f6faaaf55dd637dd9ab3329779bb` | MIT | run: driver, gate, manifest builder, pilot |
| `run_pilot.py` | `d25cc3803a4b8e0df6a4a7132c17ac12c2458601cc19084f1ab1dda0e06feb16` | MIT | run: driver, gate, manifest builder, pilot |
| `build_manifest.py` | `0589aff73900a171e70ea79cdabcac079871b094047a4af5f81fc5136060fcdb` | MIT | run: driver, gate, manifest builder, pilot |
| `score.py` | `e58a19e9e91d3383aeb50c1733a8842ecd19b4c7132a218723b529648daaf549` | MIT | scorer |
| `analyse.py` | `34ae31b817a4dd38bd41dccb67c7dd3f0004630ba62943d00877fdcfa8e3e8bd` | MIT | analyser |
| `test_score.py` | `0e704664363f341ccc6ac53efc74e7722925e89d7041b9e79c35193507645a25` | MIT | synthetic fixtures |
| `manifest.json` | `668ebde7b2f10df13dd70f8d25f584a73ec4175b1a987d6e4c271d502a13a044` | CC BY 4.0 | test manifest |
| `requirements-v3.txt` | `3bfef723bde8156f739f2b2bbce0fd304bb37758255f24f04e7baf7039005241` | MIT | Python requirements |
| `pilot/pilot.json` | `6d2d940d8b3f75135010dc7f4e503ab95fef173e373f3e81bf2088c67dff9ba3` | CC BY 4.0 | pilot record (uploaded as `pilot.json`) |
| `dev-inspected.json` | `7dbee3ac85e0ea09bc46f906966dfbfc7bfed5eb2d3e4c59129852623c802050` | CC BY 4.0 | items opened during dataset selection (input of the manifest) |
| `PILOT.md` | `897f9a376ea873a12075f97d4482094bb31b063035d18158fd7db99ff7b26291` | CC BY 4.0 | pilot report |
| `pilot/package-lock.json` | `962ec69d45cdb8a47096b65d901d0446ad05669cd7cc72c7b908ba319d0bad8e` | CC BY 4.0 | npm lockfile of the pilot install (uploaded as `package-lock.json`) |
| `LICENSE` | `1cb739d4bc84dba4a879dc274e9cbc0162843646d0dad14164d7270d6a8bf414` | - | MIT notice of the code |

Licences. Text and records: CC BY 4.0. Code and requirements: MIT, Copyright (c) 2026 Luiz Antonio Busnello, with the
notice in `LICENSE`. This list and `DEPOSIT.json`: CC BY 4.0. Fields taken from MemBench (user ids, categories, groups,
turn counts, turn indices, hashes of question texts) are facts about that dataset: no licence over MemBench is granted
here. The lockfile lists third-party npm packages, each under its own licence.

`DEPOSIT.json` has no sha256 here: the script writes it after the DOI is reserved, because it holds that DOI.

Basis. PROTOCOL.md §8.5 asks for the protocol file and for `DEPOSIT.json` with the sha256 of the protocol, the manifest,
the requirements, the pilot record and every file of run, scoring, analysis and scoring fixtures (`run_full.FROZEN`).
The files are uploaded as well, so that the external timestamp covers them and not only their hashes. §9 lists what is
deposited after the run; none of it belongs to this record.
