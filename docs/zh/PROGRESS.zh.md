# PROGRESS.md

格式：
```
## [YYYY-MM-DD] Step X.Y — <标题>
- 做了什么：
- 结果 / 数字：
- 问题 / 偏差：
- 下一步：
- run_id：
```

---

## [2026-10-11] Step 0.0 — 仓库骨架
- 做了什么：clone 空 repo 为 capstone/；复制 CLAUDE.md；建立 docs/ harness/ patches/ notes/ results/ configs/；写 .gitignore（pneuma-seeker/、.env 已忽略；results/ 含 raw.jsonl 全部入库）、configs/baseline.env 模板、README.md
- 结果 / 数字：无
- 问题 / 偏差：无。尚未 commit / push
- 下一步：Step 0.1 clone 上游到 pneuma-seeker/ 并 checkout de2ef5c4，建 conda 环境
- run_id：无

## [2026-10-11] Step 0.1–0.3 — 上游、环境、Postgres、pytest
- 做了什么：clone 上游并 checkout de2ef5c4（2026-09-19）；新建干净 conda 环境 pneuma_seeker_v2（py3.12.12，pip install -r requirements.txt）；旧环境 pneuma_seeker 未动；额外 pip install pytest（requirements 不含）；configs/baseline.env 补上 ADMIN_EMAIL/ADMIN_PASSWORD/POSTGRES_*（取自 .env.example）；复制为 pneuma-seeker/.env（OPENAI_API_KEY 待人类填写）；docker compose up postgres -d（healthy，5432）；跑 pytest
- 结果 / 数字：pytest 565 passed / 13 failed（60s，测试用 mock 模型，无 API 费用）。日志：notes/pytest_step0.log
- 问题 / 偏差：13 个失败全在 tests/routers/test_chat.py，均为 `relation "groups" does not exist`（测试库未建 groups 表，疑似上游测试隔离问题 (unverified)），不阻塞后续步骤。直接调用 `conda` 在 Claude Code 里会 permission denied，改用 /opt/anaconda3/bin/conda
- 下一步：人类填 OPENAI_API_KEY；启动后端（Step 0.4），archeology 建索引并跑 1 题（Step 0.5）
- run_id：无

## [2026-10-11] Step 0.4–0.5 — 后端启动 + archeology 冒烟测试
- 做了什么：在 src/pneuma_seeker 启动后端（fastapi dev，/docs=200，启动时自动创建 admin 用户和 memory schema）；直接使用仓库预建索引（未重建）；登录；`/api/chat/dataset_tables/archeology` 返回 5 张表；用 archeology-easy-8（标准答案 52，numeric_exact）发一次 /api/chat/（use_memory=false, plan_mode=false）；保存 NDJSON、/state、e2e 脚本到 notes/smoke_test/
- 结果 / 数字：端到端跑通。耗时 83s，25 行流（log 22 / heartbeat 1 / assistant 1 / done 1）。Conductor 的 10 步合计约 43k 输入 + 9.9k 输出 token（来自后端日志 `[STEP PROFILING]`，只含 Conductor，不含其他组件 (unverified)），按 o4-mini 估约 $0.1。答案 758，**错误**（标准答案 52），单题仅作冒烟，不代表 baseline 准确率。/state 的 T 召回包含 roman_cities，retrieved_tables 含全部 5 张表，used_memory_entries 为空；日志确认 `Memory context: skipped (use_memory=False)`
- 问题 / 偏差：(1) `/api/index/archeology/latest` 返回“无索引元数据”，但预建索引检索正常，说明预建索引可用（元数据未登记）。(2) 后端日志会打印登录 token，main.out 已被 .gitignore，但不要外传。(3) state 里的表名是小写（如 roman_cities），而 data_sources 是 `roman_cities.csv`，计算 T 召回时需要映射（去 .csv、转小写）(unverified 对所有领域是否成立)。(4) token 用量可从日志 STEP PROFILING 汇总，harness 里可据此记录
- 下一步：Step 1（wildfire CSV 下载、legal/environment/wildfire 检查表数量）
- run_id：无（冒烟测试，非正式 run）

## [2026-10-11] Step 1.1 — legal / environment 表检查
- 做了什么：用 `/api/chat/dataset_tables/{name}` 检查表数量，并把各题 `data_sources` 与库内表名逐一匹配
- 结果 / 数字：legal 144 张表（与 data_src CSV 数一致），environment 36 张（一致）。两个领域所有题目引用的源表全部能匹配上（legal 有 7 处通配符引用）。预建索引对这两个领域可用的完整验证要等 Step 3 实际检索 (unverified)
- 问题 / 偏差：**表名映射规则（算 T 召回时必须用）：** 小写，非字母数字字符（含 `-`、空格、逗号）替换为 `_` 并合并连续下划线，去掉 `.csv`；`data_sources` 中的 `*`（如 `state_msa_fraud_and_other_data_*`）表示前缀匹配一组表。wildfire：`/api/chat/dataset_tables/wildfire` 返回 "Access to dataset 'wildfire' is not permitted"，且 services/db/datasets/wildfire 下只有 metadata.csv，说明尚未导入 CSV
- 下一步：人类下载 wildfire CSV；确认放置路径与导入方式（读 ingest_csv.py）
- run_id：无

## [2026-10-11] Step 1.2 — wildfire 数据导入
- 做了什么：人类从 Google Drive 下载 wildfire zip（98MB，22 文件）；解压到 scratchpad，核对 metadata.csv / wildfire_tabular.json 与仓库一致；20 个 CSV 复制到 pneuma-seeker/data_src/wildfire/dataset/；harness/ingest_dataset.py（上游 ingest_csv.py 的副本，仅把 DATASET_NAME 改成命令行参数，上游未改）生成 wildfire.db（184MB），放到 services/db/datasets/wildfire/
- 结果 / 数字：20 张表，行数与 CSV 逐表一致（含 weatherevents_jan2016_dec2022 8,627,181 行）。建库约 10 秒。无需重启后端，`/api/chat/dataset_tables/wildfire` 即可返回 20 张表。题目 data_sources 全部可匹配
- 问题 / 偏差：表名规范化规则以 ingest_csv.py 的 clean_column_table_name 为准（含括号、$、%、# 的处理），比 Step 1.1 记的更完整，T 召回计算统一复用该函数。预建 wildfire 索引能否检索到正确表仍 (unverified)，需 Step 3 验证
- 下一步：Step 1.3 验证三个领域的检索（预建索引是否可用）
- run_id：无

## [2026-10-11] Step 1.3 — 检索验证（预建索引）
- 做了什么：写 harness/check_retrieval.py，用原始问题调 /api/chat/retrieve_tables（top_k=10），legal / environment / wildfire 各 5 题
- 结果 / 数字：legal 5/5，wildfire 9/9，environment 20/34（3/5 题全中）。environment 的未命中源于单题需要 22 张表而 top_k=10（结构限制），非索引失效。结论：预建索引可用，不重建。详见 notes/retrieval_check.md
- 问题 / 偏差：每次检索含 1 次实体抽取 LLM 调用（TABLE_RETRIEVE_ENABLE_ENTITIES_RELEVANCE_BOOSTER 默认 true），约 4s/题，总费用很小（未对账 OpenAI 面板）。该检查用原始问题，不等于真实运行中 Conductor 改写后的检索
- 下一步：Step 1 完成。进入 Step 2（harness：client.py、score.py）。先查 KramaBench 是否有官方打分脚本
- run_id：无

## [2026-10-11] Step 2 — harness 基础设施（client.py / score.py）
- 做了什么：查到 KramaBench 官方打分代码并复用（commit b2e0d77，浅 clone 到 scratchpad，只读）；写 harness/score.py（官方 Success/F1/Precision/Recall/RAE/MAE/MSE 原样复制 + 官方 paraphrase 判官 prompt；我们加答案抽取和 numeric_approximate 的 1% 阈值）、harness/test_score.py（10 项）、harness/client.py（登录缓存、发 chat 并解析 NDJSON、get_state、get_e2e_script、dataset_tables、从日志按组件汇总 token）、notes/scoring.md
- 结果 / 数字：pytest 10 passed（mock，无 API 费用）。真实调用验证：gpt-5-mini 与 gpt-4.1-mini 均可用；抽取器把冒烟回复抽成 758（与标准答案 52 不符，判错，符合预期）；判官、列表、百分比抽取正常。client 对已有冒烟 chat 取 state / e2e / 表列表成功
- 问题 / 偏差：(1) 更正：日志里 Conductor 与 Materializer 各有一行 OVERALL，合计 43,082 / 9,857（我之前说“43k 是重复计”是错的）。OpenAI 面板当时只显示 37,912 输入（=Conductor），Materializer 是否计入、其他调用（如 Context Extraction）是否在日志里 (unverified)，需再对账。(2) e2e_script 接口返回纯文本脚本而非 JSON（已处理）；冒烟脚本里有一句 `pd.read_csv(r"archeology."roman_cities"")` 看起来不是合法路径，说明脚本是展示用而非可直接运行 (unverified)。(3) client.chat() 的 NDJSON 实时解析只在 Step 3 真实运行时验证，目前仅用已保存的流确认格式。(4) 官方仓库无 LICENSE 文件，复制了指标逻辑并注明来源
- 下一步：Step 3 单轮 baseline（run_single_turn.py）。先 legal 试跑 3 题，🔶 报告成本后再跑全部 63 题
- run_id：无

## [2026-10-11] Step 3.1 — 单轮 baseline 脚本 + legal 试跑 3 题
- 做了什么：写 harness/run_single_turn.py（每题新 chat_id；use_memory=false, plan_mode=false；raw.jsonl 断点续跑；config.json；scores.csv；summary.md；verified_states.jsonl；--rescore 只重新打分）。在 legal 前 3 题试跑
- 结果 / 数字：3/3 正确（legal-easy-3/4/5，均为简单题）；T 召回 1.0、检索召回 1.0。平均耗时 132.8s/题（104–163s）。日志 token：输入 197,782 / 输出 51,804（3 题合计，平均约 66k/17k 每题）。按 o4-mini 价格（$1.1/$4.4 每百万，(unverified) 以官方价目为准）约 $0.45，约 $0.15/题。run_id：trial_legal3_20261011
- 问题 / 偏差：**T 召回口径修正**——第一次算出 0.0 是因为 state.T 的 key 是 agent 自命名的目标表（如 identity_theft_reports_by_year），不是源表。改为从 prov_steps 的 ID 行取血缘源表再与 data_sources 比较（已用 --rescore 重新打分）。要点：legal 的 3 题只是简单题，不能外推到全量。串行跑 63 题约 2.3 小时（按 133s/题）
- 下一步：🔶 报告全量 63 题的成本和时长，等人类确认后再跑
- run_id：trial_legal3_20261011

## [2026-10-11] Step 3.2 — environment 单轮 baseline（17 题）
- 做了什么：串行跑 environment 全部 17 题（use_memory=false, plan_mode=false, o4-mini）。过程中发现并修正 T 召回口径两次：(1) state.T 是 agent 自命名目标表，不能直接比；(2) prov_steps 有四类步骤（投影/并集/SQL/连接），并集的来源是正则，SQL 标题里的 from 列表不可靠（含 CTE 别名和数据集名），产出表常与源表同名。新写 harness/lineage.py 解析血缘，并加入 T 精确率；用 --rescore 重新打分（未再调用 agent）
- 结果 / 数字：正确率 11/17 = 64.7%（numeric_exact 6/10，string_exact 4/5，list_exact 1/1，string_approximate 0/1）；T 召回 0.880，T 精确率 0.877，检索召回 0.945；平均耗时 207.6s/题（82–518s）；agent token 合计 输入 2,361,851 / 输出 496,275（平均 139k / 29k 每题）。按 $1.1/$4.4 每百万估约 $4.8，约 $0.28/题（比 legal 的 3 道 easy 题高，hard 题更贵）。run_id：baseline_single_turn_environment_20261011
- 问题 / 偏差：(1) 6 道错题抽查：答案抽取均正确，是系统本身答错（如 easy-1 4.801 vs 4.796；hard-16 75 vs 60）。(2) environment-hard-19：题目措辞有歧义（“different or the same … 回答 True/False”），系统判断年份不一致后答 True，标准答案 False，需人工复核，可能是基准问题。(3) environment-hard-17 血缘源表 23 张而标准只需 2 张，系统存在过度检索，T 精确率能反映。(4) hard-7 没有产出 (T,S)（T 为空），答案 4.45 vs 10.87。(5) 面板对账仍未做（总计应约 24 万输入之外再加本 run 的 236 万）
- 下一步：🔶 向人类汇报，等确认后跑 wildfire（18 题），最后跑 legal 剩余 25 题
- run_id：baseline_single_turn_environment_20261011

## [2026-10-11] 推送前 — 英文主版本 + 中文副本
- 做了什么：为方便队友，把 repo 的主语言改为英文。`CLAUDE.md`、`PROGRESS.md`、`README.md`、`notes/*.md` 为英文版；中文原文保留在 `docs/zh/`（`*.zh.md`）。`harness/*.py`、`configs/baseline.env`、`.gitignore` 里的注释、docstring、提示和报告文字全部改为英文。给 `harness/run_single_turn.py` 新增 `--resummary`，仅用 `scores.csv` 加 `config.json` 重新生成 `summary.md`，不调用 LLM 和后端；用它重新生成了两个已有 run 的英文摘要，并把它们 `config.json` 里的 `note` 译成英文。
- 结果 / 数字：`docs/zh/` 之外 grep 不到中文。`harness/test_score.py` 10 项通过。每个 harness 文件在忽略 docstring/注释后，代码与翻译前一致；所有不含中文的字符串字面量（正则、JSON 键、CSV 列名、prompt）都没变（用 AST 核对）。重新生成的摘要数字与之前一致（environment 11/17 = 64.7%）。
- 问题 / 偏差：翻译由子任务完成，再由我按上述方式独立验证。`docs/zh/` 里的副本是快照，今后 `PROGRESS.md` 的两个版本同步更新。尚未推送。
- 下一步：你审阅文件清单后提交并推送；然后跑 wildfire（18 题，预估 $3–5），最后跑 legal 剩余 25 题。
- run_id：无
