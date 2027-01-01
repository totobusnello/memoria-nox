# Files of the protocol v3 results deposit

The record holds the files below and this list. Zenodo has no directories, so each file is uploaded under its base name;
the first column is its place in the tree the scripts expect. `deposit-draft.py` checks every sha256 before uploading.

| Path | Uploaded as | sha256 | Licence | Role |
|---|---|---|---|---|
| `full-analysis/analysis.json` | `analysis.json` | `f32517bc889fc47d9b384f1c6b2d9615da8c4f721874fbd132a077d9f597299c` | CC BY 4.0 | result of the frozen analysis |
| `full-analysis/analysis.md` | `analysis.md` | `65c99ef8b38d13747140b3314f9b34b39a704b94336b58d9fde6fd95a13fef1b` | CC BY 4.0 | the same result as tables |
| `full-deposit/SHA256SUMS` | `SHA256SUMS` | `e9404eb1c5021b095f0333823780fcd8a627f1a3f361ddc06e49bc45d6fb3e49` | CC BY 4.0 | hashes written by the scorer |
| `full-deposit/calls.jsonl` | `calls.jsonl` | `7532e32c7ec4adec84f5e45b60567b35038f4eae9fb5cccbeab81935674342ce` | CC BY 4.0 | every metered provider request |
| `full-deposit/chars-per-token.json` | `chars-per-token.json` | `d7b90ebb51a190b79856bbad9f333ce89cbead9c0d61eb2424c6e81e2cd03d85` | CC BY 4.0 | characters per token of each history |
| `full-deposit/code/PROTOCOL.md` | `PROTOCOL.md` | `6346571db7932dbf9d1a14ca61266b44372e2bf2ea1d25b0a82a11d5a2b1990c` | CC BY 4.0 | the protocol the run used |
| `full-deposit/code/analyse.py` | `analyse.py` | `34ae31b817a4dd38bd41dccb67c7dd3f0004630ba62943d00877fdcfa8e3e8bd` | MIT | analyser |
| `full-deposit/code/bm25_arm.py` | `bm25_arm.py` | `c473186f65687fc68635ebd235cdd24aba5ecb647decc490aacd6cdc12b81625` | MIT | run: adapter |
| `full-deposit/code/build_manifest.py` | `build_manifest.py` | `0589aff73900a171e70ea79cdabcac079871b094047a4af5f81fc5136060fcdb` | MIT | run: manifest builder |
| `full-deposit/code/common.py` | `common.py` | `aceac43aeeb210fede51e92688a2df9b1b56d3ca77714136220f6c26fae31184` | MIT | run: adapter |
| `full-deposit/code/gate_gold.py` | `gate_gold.py` | `9e0fa7aab715e724dde5aadbb0499b839a04f6faaaf55dd637dd9ab3329779bb` | MIT | run: gold gate |
| `full-deposit/code/journal.py` | `journal.py` | `5b654477afc27341f36f8ff03c60c9622c9da458162280cae4979885052709ed` | MIT | run: adapter |
| `full-deposit/code/manifest.json` | `manifest.json` | `668ebde7b2f10df13dd70f8d25f584a73ec4175b1a987d6e4c271d502a13a044` | CC BY 4.0 | test manifest |
| `full-deposit/code/mem0_arm.py` | `mem0_arm.py` | `676c91b9b92366ad3fe6acc3bd1514807796e0bf24c2a4ae5e212064cc46db62` | MIT | run: adapter |
| `full-deposit/code/meter.py` | `meter.py` | `bac7fdd425ea743609c27ce99bc0665f6be310fa93e30afc2ee402459bf26ef9` | MIT | run: adapter |
| `full-deposit/code/nox_arm.mjs` | `nox_arm.mjs` | `809bf96f4b9f03670efe63b4dbd650f2a5af260f737c078c5f05b5ba7e9546b1` | MIT | run: adapter |
| `full-deposit/code/pilot/pilot.json` | `pilot.json` | `6d2d940d8b3f75135010dc7f4e503ab95fef173e373f3e81bf2088c67dff9ba3` | CC BY 4.0 | pilot record |
| `full-deposit/code/requirements-v3.txt` | `requirements-v3.txt` | `3bfef723bde8156f739f2b2bbce0fd304bb37758255f24f04e7baf7039005241` | MIT | Python requirements |
| `full-deposit/code/run_full.py` | `run_full.py` | `12f06ca13f7676eeceafb91929b80bbaefc907b2dc446e309c8d3c1498eb67b9` | MIT | run: driver |
| `full-deposit/code/run_pilot.py` | `run_pilot.py` | `d25cc3803a4b8e0df6a4a7132c17ac12c2458601cc19084f1ab1dda0e06feb16` | MIT | run: pilot |
| `full-deposit/code/score.py` | `score.py` | `e58a19e9e91d3383aeb50c1733a8842ecd19b4c7132a218723b529648daaf549` | MIT | scorer |
| `full-deposit/code/test_score.py` | `test_score.py` | `0e704664363f341ccc6ac53efc74e7722925e89d7041b9e79c35193507645a25` | MIT | synthetic fixtures |
| `full-deposit/config.json` | `config.json` | `48dc06f35466a03c4cc104a3bd1285e8ac881754c74321d8c047a71dbcb01da9` | CC BY 4.0 | run pins, deposit used, exit state, prices |
| `full-deposit/costs.json` | `costs.json` | `84503e945259dbeb1ee9e7ed7e68f5a9be46e34ad85bcd1ea13514d64f11594f` | CC BY 4.0 | cost and time by arm |
| `full-deposit/driver.log` | `driver.log` | `864cd8395081efbaa16d9ff255272dfaa717a573030141bbd4a52f2e92a7189f` | CC BY 4.0 | driver log: ids, counts, spend |
| `full-deposit/per_question.jsonl` | `per_question.jsonl` | `2ba8d1bcd4b536616432aa93e27b64cf5898777d1afbc7e2e42cb88ef4d87bf5` | CC BY 4.0 | per question and arm: ranked turns, gold turns, scores, flags, raw results |
| `full-deposit/provenance-mn.json` | `provenance-mn.json` | `d0b3491d9772494d707bdf9900d12309f7bcd4e36dace7e290469e01035a37da` | CC BY 4.0 | MN memory id to turns |
| `full-deposit/runs.json` | `runs.json` | `5e8efebe109a919e2bd29dbfee7b3488ad56ad17179e727efa5675b4504245c0` | CC BY 4.0 | job start and end, every attempt |
| `full-deposit/stores.sha256` | `stores.sha256` | `4aab478bfb9aac21704ab04621991f0b862fb050e668ff28102a13c47748d1d1` | CC BY 4.0 | hashes of the stores, which are not deposited |
| `full-deposit/units.jsonl` | `units.jsonl` | `9744903157cb212ae29a9902615cac9af7b0bece8ccc649d441d458bd501cbe0` | CC BY 4.0 | per history and arm: effective configuration, store counts, times, cost |
| `LICENSE` | `LICENSE` | `1cb739d4bc84dba4a879dc274e9cbc0162843646d0dad14164d7270d6a8bf414` | - | MIT notice of the code |

Licences. Records, results and text: CC BY 4.0. Code and requirements: MIT, Copyright (c) 2026 Luiz Antonio Busnello,
with the notice in `LICENSE`. This list: CC BY 4.0. Fields taken from MemBench (user ids, categories, turn counts, turn
indices, hashes of question texts) are facts about that dataset: no licence over MemBench is granted here.

## Recomputing the analysis

Download every file into one empty directory and run the block below there. It restores the tree, checks the scorer's
hashes and runs the analyser; the two `cmp` commands print nothing when the recomputed files equal the deposited ones.

```sh
mkdir -p full-deposit/code/pilot full-analysis
mv analysis.json analysis.md full-analysis/
mv per_question.jsonl units.jsonl calls.jsonl provenance-mn.json chars-per-token.json costs.json config.json \
   runs.json driver.log stores.sha256 SHA256SUMS full-deposit/
mv pilot.json full-deposit/code/pilot/
mv PROTOCOL.md manifest.json requirements-v3.txt analyse.py bm25_arm.py build_manifest.py common.py gate_gold.py \
   journal.py mem0_arm.py meter.py nox_arm.mjs run_full.py run_pilot.py score.py test_score.py full-deposit/code/
(cd full-deposit && shasum -a 256 -c --quiet SHA256SUMS)
PYTHONDONTWRITEBYTECODE=1 python3 full-deposit/code/analyse.py --scores full-deposit/per_question.jsonl --out recomputed
cmp recomputed/analysis.json full-analysis/analysis.json
cmp recomputed/analysis.md full-analysis/analysis.md
```

The analyser needs only the Python standard library.
