# Prebuilt index retrieval check (Step 1.3)

> Chinese version: [../docs/zh/retrieval_check.zh.md](../docs/zh/retrieval_check.zh.md)

Method: `harness/check_retrieval.py` calls `/api/chat/retrieve_tables` (top_k=10) with each question's **original question** and checks whether the gold tables (`data_sources`) are in the returned results. First 5 questions per domain. Raw output: `retrieval_check_<domain>.jsonl`.

| Domain | Questions | Gold tables hit | Questions fully hit |
|---|---|---|---|
| legal | 5 | 5/5 | 5/5 |
| environment | 5 | 20/34 | 3/5 |
| wildfire | 5 | 9/9 | 5/5 |
| archeology (smoke) | 1 | 2/2 | 1/1 (only 5 tables, no discriminative power) |

Conclusions:
- The prebuilt index matches the current embedding configuration and retrieval is effective; **the prebuilt index can be used directly for all three domains, no rebuild needed**.
- The environment misses are not retrieval failures: environment-easy-2 needs 22 water-body-testing tables and easy-4 needs 5, while top_k=10 structurally cannot cover them (easy-2 can hit at most 10/22). In real runs the Conductor retrieves multiple times and expands T, and T recall for such questions will be low; this is a system characteristic and must be called out separately in the report (unverified).
- This only checks that "the prebuilt index is usable". Real T recall is determined by the queries the Conductor rewrites, and can only be measured in Step 3.
- The sample is small (5 questions per domain) and does not represent retrieval quality over the full set.
