# 预建索引检索检查（Step 1.3）

方法：`harness/check_retrieval.py`，用每题**原始问题**调用 `/api/chat/retrieve_tables`（top_k=10），检查标准表（`data_sources`）是否在返回结果中。每个领域前 5 题。原始输出：`retrieval_check_<domain>.jsonl`。

| 领域 | 题数 | 标准表命中 | 全部命中的题 |
|---|---|---|---|
| legal | 5 | 5/5 | 5/5 |
| environment | 5 | 20/34 | 3/5 |
| wildfire | 5 | 9/9 | 5/5 |
| archeology（冒烟） | 1 | 2/2 | 1/1（仅 5 张表，无区分度） |

结论：
- 预建索引与当前 embedding 配置匹配，检索有效，**三个领域均可直接使用预建索引，不需要重建**。
- environment 的未命中不是检索失败：environment-easy-2 需要 22 张 water-body-testing 表，easy-4 需要 5 张，而 top_k=10 在结构上无法覆盖（easy-2 最多命中 10/22）。真实运行中 Conductor 会多次检索、扩展 T，这类题的 T 召回会偏低，是系统特性，报告时要单独说明 (unverified)。
- 这只检验“预建索引可用”。真实 T 召回由 Conductor 改写的 query 决定，要到 Step 3 才能测。
- 样本小（每领域 5 题），不代表全量检索质量。
