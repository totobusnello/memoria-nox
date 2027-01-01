# References

Checked on 2026-12-30 (local) against the Crossref API (DOI entries), the arXiv API (arXiv entries), the Zenodo API
(own records) and PyPI. "Checked" means title, authors and venue or identifier exist as written. The claims made about a
paper's content were checked in full text only where noted.

Järvelin and Lakens were checked on the article itself on 2027-01-01. Schuirmann and Cameron were not: the publisher
pages answered with an anti-bot challenge and no article PDF was obtained. Their records rest on Crossref (which was
wrong for one entry of this list, Robertson) and on a second index or the author's own list. Check both before submission.

| Key | Reference | Link | Checked by |
|---|---|---|---|
| Tan 2025 | Tan, H., Zhang, Z., Ma, C., Chen, X., Dai, Q., & Dong, Z. (2025). MemBench: Towards more comprehensive evaluation on the memory of LLM-based agents. *Findings of ACL 2025*, 19336–19352. | https://doi.org/10.18653/v1/2025.findings-acl.989 (arXiv 2506.21605) | ACL Anthology BibTeX, Crossref, arXiv, full text (scenarios, levels, metrics) |
| Chhikara 2025 | Chhikara, P., Khant, D., Aryan, S., Singh, T., & Yadav, D. (2025). Mem0: Building production-ready AI agents with scalable long-term memory. *ECAI 2025*, 2993–3000. | https://doi.org/10.3233/FAIA251160 (arXiv 2504.19413) | IOS Press article page, Crossref, arXiv, abstract |
| Packer 2023 | Packer, C., Wooders, S., Lin, K., Fang, V., Patil, S. G., Stoica, I., & Gonzalez, J. E. (2023). MemGPT: Towards LLMs as operating systems. | https://arxiv.org/abs/2310.08560 | arXiv (title, authors) |
| Rasmussen 2025 | Rasmussen, P., Paliychuk, P., Beauvais, T., Ryan, J., & Chalef, D. (2025). Zep: A temporal knowledge graph architecture for agent memory. | https://arxiv.org/abs/2501.13956 | arXiv (title, authors) |
| Maharana 2024 | Maharana, A., Lee, D.-H., Tulyakov, S., Bansal, M., Barbieri, F., & Fang, Y. (2024). Evaluating very long-term conversational memory of LLM agents. *ACL 2024 (Long Papers)*, 13851–13870. | https://aclanthology.org/2024.acl-long.747 (arXiv 2402.17753) | ACL Anthology BibTeX, arXiv |
| Wu 2025 | Wu, D., Wang, H., Yu, W., Zhang, Y., Chang, K.-W., & Yu, D. (2025). LongMemEval: Benchmarking chat assistants on long-term interactive memory. ICLR 2025. | https://arxiv.org/abs/2410.10813 | arXiv (title, authors, and the ICLR 2025 venue in the arXiv record) |
| Shen 2026 | Shen, J., Yang, Y., Li, X., Li, H., Li, W., Yang, L., Deng, W., Ma, C., & Tu, S. (2026). QMemBench: Benchmarking query-conditioned agent memory for personalized e-commerce. | https://arxiv.org/abs/2612.33267 | arXiv, full text (task, results table, RAG baseline setup) |
| Robertson 2009 | Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389. | https://doi.org/10.1561/1500000019 | first page of the article PDF (authors' copy, https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf); the Crossref record of this DOI gives a different volume and pages and is wrong |
| Cormack 2009 | Cormack, G. V., Clarke, C. L. A., & Buettcher, S. (2009). Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. *SIGIR '09*, 758–759. | https://doi.org/10.1145/1571941.1572114 | author's PDF (title, authors); pages from Crossref |
| Järvelin 2002 | Järvelin, K., & Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. *ACM TOIS*, 20(4), 422–446. | https://doi.org/10.1145/582415.582418 | article PDF (course-hosted copy, https://faculty.cc.gatech.edu/~zha/CS8803WST/dcg.pdf), Crossref |
| Schuirmann 1987 | Schuirmann, D. J. (1987). A comparison of the two one-sided tests procedure and the power approach for assessing the equivalence of average bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics*, 15(6), 657–680. | https://doi.org/10.1007/BF01068419 | Crossref, PubMed 3450848; article NOT read at the publisher |
| Lakens 2017 | Lakens, D. (2017). Equivalence tests: A practical primer for *t* tests, correlations, and meta-analyses. *Social Psychological and Personality Science*, 8(4), 355–362. | https://doi.org/10.1177/1948550617697177 | published full text in PubMed Central (PMC5502906), Crossref |
| Cameron 2008 | Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2008). Bootstrap-based improvements for inference with clustered errors. *Review of Economics and Statistics*, 90(3), 414–427. | https://doi.org/10.1162/rest.90.3.414 | Crossref, first author's publication list (volume and pages); article NOT read at the publisher |

## Software and own records

| Item | Link | Checked by |
|---|---|---|
| Study protocol v3 (Busnello, 2026) | https://doi.org/10.5281/zenodo.25814838 | Zenodo API |
| Evidence package of the protocol v2 comparison (Busnello, 2026) | https://doi.org/10.5281/zenodo.25685603 | Zenodo API |
| BEAM confirmation report (Busnello, 2026), repository file `eval/q4-comparison/confirm-beam/RESULTS.md` | https://github.com/totobusnello/memoria-nox/blob/main/eval/q4-comparison/confirm-beam/RESULTS.md | read in the repository (commit 70bbb47a) |
| `rank-bm25` 0.2.2 (D. Brown) | https://pypi.org/project/rank-bm25/0.2.2/ | PyPI API |
