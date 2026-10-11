# CLAUDE.md — Pneuma-Seeker Baseline 复现

> 这份文件给 Claude Code 和项目成员共同使用。Claude Code 每次开始工作前先读本文件和 `PROGRESS.md`，然后从 `PROGRESS.md` 里第一个未完成的步骤继续。

---

## 1. 项目背景（一段话）

我们是一个研究生 capstone 团队，研究课题是：**用户的长期记忆能否帮助 Pneuma-Seeker 更快推断用户的潜在数据需求**。在加入我们自己的记忆方法之前，必须先完成两件事：

1. 复现 Pneuma-Seeker 的 **baseline**（关闭所有记忆）
2. 复现它自带的 **Knowledge Store**（代码里叫 Memory Layer）

**当前阶段的唯一目标：** 得到可信、可重复运行的 baseline 数字和 Knowledge Store 行为。**这个阶段不实现我们自己的记忆方法。**

参考文献：
- [1] Pneuma Project, CIDR 2026, arXiv:2601.03618（模拟用户和收敛实验的来源）
- [2] Pneuma-Seeker, arXiv:2603.10747（系统架构）
- 上游代码：https://github.com/TheDataStation/pneuma-seeker
- 数据集：KramaBench，https://github.com/mitdbg/Kramabench

---

## 2. 工作规则（Claude Code 必须遵守）

0. **先解释，再执行。** 开始每一个步骤（包括每个 Step 下的每个子任务）之前，必须先向人类说明：
   - 这一步要做什么、为什么要做
   - 会执行哪些命令，或修改、新建哪些文件
   - 预计耗时和 API 费用（如果有的话）
   - 可能有什么风险，或需要人类配合的地方

   说明完后**停下来等人类明确回复“可以”或“继续”**，然后才能开始执行。执行完后简要汇报结果，再进入下一步的说明。不允许连续执行多个步骤。
1. **不改上游代码，除非本文件明确允许。** 允许修改的地方只有 §7.3 的 agent_learning 开关。任何对上游的修改都要保存为 `patches/*.patch`，并记录在 `PROGRESS.md` 里。
2. **固定上游版本。** 使用 commit `de2ef5c4eefba2658cb7960574c595b1a67db2d2`（2026-09-19）。如果需要升级版本，先问人类。
3. **控制成本。** 超过 10 道题的批量运行，开始前必须先告诉人类“预计调用次数和费用”，得到确认后再跑。先用 archeology 或 2 到 3 题试跑。
4. **不提交任何密钥。** `.env` 必须写进 `.gitignore`，日志里也不要打印 API key。
5. **所有运行都必须可追溯。** 每次运行生成 `results/<run_id>/`，里面包含 `config.json`（git commit、.env 中不敏感的开关、模型、时间）、`raw.jsonl`（每题一行，保存完整的流式返回）、`scores.csv`、`summary.md`。
6. **可断点续跑。** 批量脚本跳过 `raw.jsonl` 里已经完成的题目。
7. **每完成一个步骤，就更新 `PROGRESS.md`**，写明做了什么、结果是什么、遇到什么问题、下一步是什么。
8. **遇到下面的 🔶 检查点时，停下来等人类确认。**
9. **区分“已验证”和“推测”。** 写笔记时，凡是没有通过运行或读代码确认的结论，都要标注 `(unverified)`。

---

## 3. 目录结构

```
capstone/                      # 我们自己的仓库
├── CLAUDE.md
├── PROGRESS.md                # 进度日志（Claude Code 维护）
├── pneuma-seeker/             # 上游 clone，固定在上面的 commit，不要直接改
├── patches/                   # 对上游的最小修改
├── harness/
│   ├── client.py              # 登录、发送 chat、解析 NDJSON、获取 state
│   ├── score.py               # 按 answer_type 打分
│   ├── run_single_turn.py     # 单轮 baseline
│   ├── simulated_user.py      # 模拟用户
│   ├── run_multi_turn.py      # 多轮收敛实验
│   └── memory_tools.py        # 清空、导出、写入 memory_entries
├── configs/                   # .env 模板（不含密钥）：baseline.env、ks_auto.env ...
├── results/<run_id>/
└── notes/
    └── knowledge_store_analysis.md
```

---

## 4. 已从上游代码确认的关键事实

（来源：读 commit `de2ef5c` 的代码。还没有实际运行验证。）

### 4.1 配置
- 配置类：`src/pneuma_seeker/shared/config.py`。后端从 `src/pneuma_seeker/` 目录启动，会读取 `../../.env`。
- ⚠️ `USE_AZURE_LLM` 和 `USE_AZURE_EMBED_MODEL` 在**代码里默认是 `true`**，必须在 `.env` 里显式设成 `false`。
- 代码默认 `LLM_PATH=o3-2025-04-16`，`.env.example` 里写的是 `o4-mini`。**我们使用 `o4-mini`。**
- `EMBED_MODEL_PATH` 默认是 `text-embedding-3-small`。建索引和查询必须使用同一个 embedding 模型。
- 其他相关开关：`MAX_CONDUCTOR_STEPS=10`、`MAX_MATERIALIZER_STEPS=10`、`ENABLE_PLAN_MODE=true`、`ENABLE_CONTEXT_EXTRACTION=true`。

### 4.2 API（全部路由都有 `/api` 前缀）
- ⚠️ quick_start.ipynb 里写的 `/index` 已经过时，**正确地址是 `/api/index`**。
- `POST /api/auth/login`，请求体 `{"email","password"}`，返回 `access_token`。使用 `.env` 里的 `ADMIN_EMAIL` 和 `ADMIN_PASSWORD`。
- `POST /api/index/`，请求体 `{"dataset_name", "connector_config": {"type":"csv","directory_path","metadata_path"}, "overwrite", "schema_summaries"}`。建索引在后台异步执行，用 `GET /api/index/{dataset_name}/latest` 查看进度。
- `POST /api/chat/`，请求体 `{"chat_id","dataset_name","message","use_memory":bool,"plan_mode":bool}`，带 `Authorization: Bearer <token>`。
  - 返回 **NDJSON 流**（`application/x-ndjson`），每行格式是 `{"sender","text","time_stamp"}`。
  - `sender` 的取值有 `log`、`assistant`（最终回复）、`plan`、`done`、`heartbeat`。
- `GET /api/chat/state/{chat_id}` 返回当前的 (T, S)：`T`（table_id → 数据预览）、`S`（脚本）、`is_S_executed` 等字段。
- `GET /api/chat/e2e_script/{chat_id}` 返回 Materializer 生成的完整 Python 脚本。
- `GET/POST/PATCH/DELETE /api/memory/entries` 用于记忆条目的增删改查。

### 4.3 题目
- 位置：`data_src/{legal,wildfire,environment,archeology}/{name}_tabular.json`
- 数量：legal 28、wildfire 18、environment 17、archeology 12。**正式实验只用前三个领域，共 63 题；archeology 只用于冒烟测试。**
- 每题包含字段：`id`、`query`、`answer`、`answer_type`、`data_sources`（标准答案用到的源表，可作为 T\* 的参考）。
- `answer_type` 的分布：numeric_exact 38、string_exact 19、string_approximate 7、numeric_approximate 6、list_exact 5。

### 4.4 数据
- legal 和 environment 的 `.db` 文件已经在 `src/pneuma_seeker/services/db/datasets/` 下。
- **wildfire 的 CSV 不在仓库里**，需要从 `data_src/README.md` 里的 Google Drive 链接下载（**由人类完成**）。
- `retriever/impl/indices/pneuma/` 下有各个领域的预建索引。能不能直接使用还没有验证。

### 4.5 Memory Layer（也就是 Knowledge Store）
- 代码位置：`services/db/memory/manager.py`、`services/db/pneuma_db.py`（Memory Layer 部分）、`routers/chat.py`（`_MEMORY_EXTRACTION_SYS_PROMPT`）、`conductor/main.py`、`conductor/prompt_factory.py::get_memory_context_prompt`
- 存储：Postgres 的 `memory_entries` 表。类型包括 `user_preference`、`tribal_knowledge`、`agent_learning`、`table_metadata`、`column_metadata`。
- 写入：每轮对话结束后，如果 `ENABLE_MEMORY_AUTO_EXTRACTION=true`，会在**后台 daemon 线程**里用 LLM 抽取最多 3 条笔记。`local` 存为 `user_preference`，`global` 存为 `tribal_knowledge`（需要用户有 group_id）。
- 检索：每轮开始时，用用户这句话做 BM25 检索，偏好和部落知识各取 `MEMORY_RETRIEVAL_TOP_K` 条（默认 20），然后作为 “Remembered Context” 系统消息注入给 Conductor。
- ⚠️ **混杂因素：** `ENABLE_MEMORY_LAYER=true` 会**同时**打开 `agent_learning` 缓存（`action_set/impl/context_extraction.py`）。这个缓存按数据集存“问题 → 答案”，不区分用户，BM25 相似度 ≥ 0.6 就直接复用。处理方法见 §7.3。

---

## 5. 步骤清单

### Step 0：环境搭建 + 冒烟测试
- [x] 在 `capstone/` 下 clone 上游，并 `git checkout de2ef5c4`
- [x] 创建 conda 环境 `pneuma_seeker_v2`（python 3.12.12），然后 `pip install -r requirements.txt`
- [x] 执行 `docker compose up postgres -d`
- [x] 写 `configs/baseline.env`，复制成 `pneuma-seeker/.env`。内容如下：
  ```
  OPENAI_API_KEY=<人类填写>
  LLM_PATH=o4-mini
  USE_AZURE_LLM=false
  USE_AZURE_EMBED_MODEL=false
  POSTGRES_HOST=localhost
  ENABLE_WEB_SEARCH=false
  ENABLE_WEB_CRAWL=false
  ENABLE_MEMORY_LAYER=false
  ENABLE_MEMORY_AUTO_EXTRACTION=false
  ```
- [x] 运行 `python -m pytest tests/`，记录失败的测试。有失败不一定会阻塞后续步骤，先记录下来。
- [x] 在 `src/pneuma_seeker` 目录下启动后端：`fastapi dev main.py > main.out 2>&1`，确认 `http://localhost:8000/docs` 能打开。
- [x] 对 archeology 建索引（或使用预建索引），用 1 道题手动调用 `/api/chat/`，确认能拿到 `assistant` 回复和 `/state`。
- **完成标准：** archeology 的 1 道题端到端跑通，记录耗时和 token 用量。

### Step 1：数据和索引
- [x] 🔶 请人类下载 wildfire 的 CSV，并放到正确位置。正确位置参考 `ingest_csv.py` 和 `docker-compose` 的挂载路径来确定。
- [x] 为 legal、environment、wildfire 建索引（如果预建索引可用，就记录“使用预建索引”并说明理由）。
- [x] 用 `GET /api/chat/dataset_tables/{name}` 检查表数量是否正确。
- **完成标准：** 三个领域都能检索到表。

### Step 2：harness 基础设施
- [x] `harness/client.py`：负责登录（缓存 token）、发送 chat（解析 NDJSON，保存所有行，处理 heartbeat 和超时）、调用 `get_state`、调用 `get_e2e_script`。
- [x] Token 和成本记录：优先从后端日志里获取；拿不到的话，在 harness 里记录每题的总耗时，然后到 OpenAI 用量面板对账。记录方式要写进笔记。
- [x] `harness/score.py`：已复用 KramaBench 官方打分（commit b2e0d77），规则见 `notes/scoring.md`。官方 numeric_exact 容差为万分之一；numeric_approximate 官方只有连续分数，我们取相对误差 ≤ 1%（人类已确认）；string_approximate 用官方判官 gpt-5-mini；回复里的答案用 gpt-4.1-mini 抽取，每题保存抽取前的原始回复。
- [x] 为 `score.py` 写单元测试。
- **完成标准：** 用 5 个手写的 (回复, 标准答案) 例子测试 `score.py`，全部正确。

### Step 3：单轮 baseline
- [x] `run_single_turn.py`：每题新建一个 `chat_id`，直接发送完整的 `query`，设置 `use_memory=false` 和 `plan_mode=false`，等待 `done`。然后保存 `assistant` 文本、`/state`（T 和 S）、e2e 脚本、耗时。
- [x] 先在 legal 上试跑 3 题。
- [ ] 🔶 报告预计成本，得到确认后再跑完全部 63 题。
- [ ] 输出：
  - 每个领域的正确率
  - 每题的 **T 召回率**：`data_sources` 中有多少张表出现在最终的 T 里（已确认：`state.T` 的 key 是 agent 自己命名的目标表，不能直接比；要沿 `prov_steps` 还原血缘源表，实现见 `harness/lineage.py`：处理投影/并集（正则需展开）/SQL（源表在 SQL 代码的带数据集前缀标识符里）/连接四类步骤，以及“产出表与源表同名”的情况；再与 `data_sources` 比较，同时报告 T 召回和 T 精确率）
  - 平均耗时和成本
- [ ] **保存“已验证状态”：** 答对的题目，把它的 (T, S) 存到 `results/<run_id>/verified_states.jsonl`。后续实验会把它当作 (T\*, S\*) 和历史记忆使用。
- **完成标准：** `summary.md` 里有完整的结果表，并且与论文 [2] 报告的数字做了对比（如果论文里有对应数字的话）。

### Step 4：多轮 baseline（收敛实验）
- [ ] 🔶 先确认人类是否已经拿到 CIDR 论文 [1] 的模拟用户 prompt（可能需要向作者索要）。如果还没有，就先用下面的临时版本，在 `config.json` 里标注 `sim_user_prompt_version=provisional`，以后替换。
- [ ] 临时模拟用户：用一个 LLM 扮演领域专家，它知道隐藏的完整问题 `query`。第一轮只给出模糊的请求（不透露具体数值、年份、筛选条件），之后根据系统的回复每次只补充一部分信息。需求被满足时，输出固定的标记 `[SATISFIED]`。
- [ ] 建议模拟用户使用和 agent **不同的模型**，避免两者“自我配合”。这一点需要人类确认。
- [ ] 收敛判定（来自 proposal）：系统执行出的答案与标准答案一致（用 `score.py` 判断），**并且**模拟用户输出了 `[SATISFIED]`。上限 15 轮。
- [ ] 每轮记录：用户的发言、系统的回复、当时的 (T, S) 快照。这些快照之后用来计算第一轮 schema F1。
- [ ] 先在 5 道题上试跑，人工阅读对话，检查模拟用户是否“泄题太快”或“永远不满意”。
- [ ] 🔶 确认后再全量运行。
- **完成标准：** 有收敛率、平均收敛轮数，以及每轮的 T 召回率曲线。可以和论文 [1] 报告的约 4 轮做对比。

### Step 5：复现 Knowledge Store（Memory Layer）
- [ ] 写 `notes/knowledge_store_analysis.md`，说明：它存什么、什么时候写入、怎么检索、怎么注入 prompt、有哪些配置项、和 §4.5 描述是否一致，并附上相关代码行号。
- [ ] 应用 §7.3 的补丁，让 agent_learning 缓存可以单独关闭。
- [ ] `memory_tools.py`：实现三个功能——清空 `memory_entries` 表（每次实验运行前调用）、导出当前所有条目为 jsonl、通过 `POST /api/memory/entries` 批量写入。
- [ ] 🔶 检查 admin 用户有没有 `group_id`。如果没有，`tribal_knowledge` 不会被写入。可能需要通过 `/api/auth/groups` 创建一个组，并把用户分配进去。
- [ ] **自动填充（条件 B-auto）：** 设置 `ENABLE_MEMORY_LAYER=true`、`ENABLE_MEMORY_AUTO_EXTRACTION=true`、`ENABLE_AGENT_LEARNING_CACHE=false`。把历史题目（具体的历史/测试切分方案由人类决定，先取每个领域的一半）回放一遍。**每轮结束后等待后台抽取完成**：轮询 `memory_entries` 的条目数，直到不再变化，或者等待固定的 N 秒。然后导出所有条目，人工检查质量。
- [ ] **手动填充（条件 B-manual，可选）：** 用 `POST /api/memory/entries` 写入人工编写的笔记，这种方式完全可控、可重复。
- [ ] 在后端日志 `main.out` 里搜索 `Memory context: found N relevant entries`，确认检索确实发生，并统计每题注入了多少条。
- [ ] 在测试题上分别用 `use_memory=true` 和 `false` 跑一遍（先跑单轮），比较正确率和 T 召回率。
- **完成标准：** Knowledge Store 能被稳定填充并被检索到，并且有一张小规模的 A vs B 对比表。如果做不到稳定填充，就记录原因。按 proposal 的约定，这种情况下 B 条件可以降级为可选。

---

## 6. PROGRESS.md 格式

```
## [YYYY-MM-DD] Step X.Y — <标题>
- 做了什么：
- 结果 / 数字：
- 问题 / 偏差：
- 下一步：
- run_id：
```

---

## 7. 已知坑和处理方法

### 7.1 环境
- 如果本机已经有 Postgres 在运行，`docker compose` 会和它的 5432 端口冲突。可以停掉本机的 Postgres，或者修改端口，并同步更新 `.env`。
- 建索引受 OpenAI 速率限制，速度很慢（官方说明约 4 分钟/数据集，用的是 o3），这是正常现象。

### 7.2 实验污染
- 每次运行都要使用新的 `chat_id`。服务端有会话缓存（`SESSION_MANAGER_MAX_SESSIONS`）。
- **两次运行之间必须清空 `memory_entries`**（除非这次运行就是要测试记忆）。
- baseline 运行时，`ENABLE_MEMORY_LAYER` 必须是 `false`。这样 agent_learning 缓存也是关闭的。

### 7.3 agent_learning 隔离补丁（唯一允许的上游修改）
- 在 `config.py` 里新增 `ENABLE_AGENT_LEARNING_CACHE`（默认 `true`，保持上游原有行为）。
- 在 `context_extraction.py` 第 99 行附近，把条件改成：`if dataset_name and self.config.ENABLE_MEMORY_LAYER and self.config.ENABLE_AGENT_LEARNING_CACHE:`
- 保存为 `patches/001-agent-learning-flag.patch`。所有条件 B 的运行都要设置 `ENABLE_AGENT_LEARNING_CACHE=false`，并在报告里说明。

### 7.4 记忆自动抽取是异步的
- 抽取在 daemon 线程里执行，不会阻塞回复返回。回放历史时，必须等抽取完成后再继续，否则记忆会不完整。

---

## 8. 本阶段的最终交付物

- [ ] `results/` 中有单轮 baseline 结果（三个领域，含正确率、T 召回率、耗时、成本）
- [ ] `verified_states.jsonl`（已验证的 (T\*, S\*)）
- [ ] 多轮 baseline 结果（收敛率、收敛轮数）
- [ ] `notes/knowledge_store_analysis.md` 和 A vs B 对比表
- [ ] 可重复运行的 harness（README 里写明一条命令就能复跑）
- [ ] `PROGRESS.md` 完整记录了所有步骤
